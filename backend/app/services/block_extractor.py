"""
Block extraction and sorting service.
Converts page elements into sorted blocks ready for processing.
"""
import logging
from collections import Counter
from typing import List

from app.services.pdf_models import Block, BlockType, PageElement

logger = logging.getLogger(__name__)


class BlockExtractor:
    """Extracts and sorts blocks from page elements."""
    
    def extract_blocks(self, elements: List[PageElement]) -> List[Block]:
        """Convert page elements to blocks."""
        blocks = []
        
        for elem in elements:
            block = Block(
                id=elem.id,
                type=elem.type,
                page=elem.page,
                bbox=elem.bbox,
                raw_content=elem.raw_content,
                y_position=elem.bbox.normalized_y,
                confidence=elem.confidence,
                metadata=elem.metadata
            )
            blocks.append(block)
        
        logger.info(f"📦 Extracted {len(blocks)} blocks from {len(elements)} elements")
        return blocks
    
    def sort_blocks(self, blocks: List[Block]) -> List[Block]:
        """
        Sort blocks globally across all pages.
        
        Sorting criteria (in order):
        1. Page number (ascending)
        2. Y position (ascending, top to bottom)
        3. Type priority (title > text > table > image)
        """
        sorted_blocks = sorted(
            blocks,
            key=lambda b: (b.page, b.y_position, b.type_priority)
        )
        
        logger.info(f"🔄 Sorted {len(sorted_blocks)} blocks")
        return sorted_blocks
    
    def assign_reference_ids(self, blocks: List[Block]) -> List[Block]:
        """Assign table_id / figure_id to blocks that need them."""
        table_counter = 0
        figure_counter = 0
        
        for block in blocks:
            if block.type == BlockType.TABLE:
                table_counter += 1
                block.metadata["table_id"] = f"Table_{block.page}_{table_counter}"
            elif block.type == BlockType.IMAGE:
                figure_counter += 1
                block.metadata["figure_id"] = f"Figure_{block.page}_{figure_counter}"
        
        logger.info(f"🏷️ Assigned {table_counter} table IDs and {figure_counter} figure IDs")
        return blocks
    
    def get_statistics(self, blocks: List[Block]) -> dict:
        """Get statistics about the blocks."""
        type_counts = Counter(b.type.value for b in blocks)
        pages = set(b.page for b in blocks)
        
        return {
            "total_blocks": len(blocks),
            "total_pages": len(pages),
            "blocks_by_type": dict(type_counts),
            "avg_blocks_per_page": len(blocks) / len(pages) if pages else 0
        }
