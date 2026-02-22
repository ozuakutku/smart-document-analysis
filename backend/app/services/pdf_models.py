"""
Data models for PDF ingestion pipeline.
Defines structures for blocks, chunks, and processing results.
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class BlockType(str, Enum):
    """Types of content blocks in a PDF."""
    TEXT = "text"
    TABLE = "table"
    IMAGE = "image"
    TITLE = "title"
    SECTION_HEADER = "section_header"
    LIST = "list"
    FORMULA = "formula"
    UNKNOWN = "unknown"


@dataclass
class BoundingBox:
    """Bounding box coordinates for a block."""
    x0: float  # Left
    y0: float  # Top
    x1: float  # Right
    y1: float  # Bottom
    page_width: float = 1.0
    page_height: float = 1.0
    
    @property
    def normalized_y(self) -> float:
        """Normalized Y position (0-1) for sorting."""
        if self.page_height == 0:
            return 0.0
        return self.y0 / self.page_height
    
    @property
    def height(self) -> float:
        return self.y1 - self.y0
    
    @property
    def width(self) -> float:
        return self.x1 - self.x0


@dataclass
class PageElement:
    """A single element extracted from PDF layout parsing."""
    id: str
    type: BlockType
    page: int
    bbox: BoundingBox
    raw_content: Any
    confidence: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Block:
    """A structured block of content from the PDF."""
    id: str
    type: BlockType
    page: int
    bbox: BoundingBox
    raw_content: Any
    y_position: float  # Normalized 0-1
    confidence: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def type_priority(self) -> int:
        """Priority for sorting blocks of same page and y-position."""
        priority_map = {
            BlockType.TITLE: 0,
            BlockType.SECTION_HEADER: 1,
            BlockType.TEXT: 2,
            BlockType.LIST: 3,
            BlockType.TABLE: 4,
            BlockType.IMAGE: 5,
            BlockType.FORMULA: 6,
            BlockType.UNKNOWN: 7,
        }
        return priority_map.get(self.type, 99)


@dataclass
class SemanticChunk:
    """A semantic chunk ready for embedding."""
    id: str
    type: BlockType
    page: int
    y_position: float
    content: str  # The actual text to embed
    raw_data: Optional[Any] = None  # Original table/image data
    reference_id: Optional[str] = None  # table_id or figure_id
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_vector_metadata(self, document_id: int, owner_id: int, is_admin: bool = False, session_id: Optional[int] = None) -> Dict[str, Any]:
        """Convert to metadata dict for vector storage."""
        return {
            "document_id": document_id,
            "owner_id": owner_id,
            "is_admin": is_admin,
            "session_id": session_id,
            "page": self.page,
            "block_id": self.id,
            "block_type": self.type.value,
            "y_position": self.y_position,
            "reference_id": self.reference_id,
            "has_multimodal": self.type in [BlockType.TABLE, BlockType.IMAGE],
            **self.metadata
        }


@dataclass
class ProcessingResult:
    """Result of processing a PDF document."""
    document_id: str
    total_pages: int
    total_blocks: int
    blocks_by_type: Dict[str, int]
    chunks: List[SemanticChunk]
    processing_time: float
    errors: List[str] = field(default_factory=list)
    
    @property
    def has_tables(self) -> bool:
        return self.blocks_by_type.get("table", 0) > 0
    
    @property
    def has_images(self) -> bool:
        return self.blocks_by_type.get("image", 0) > 0
