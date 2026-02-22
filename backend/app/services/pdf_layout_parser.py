"""
Layout-aware PDF parser using Docling.
Extracts structured elements (text, tables, images) with bounding boxes.
"""
import logging
from pathlib import Path
from typing import List

from app.services.pdf_models import BlockType, BoundingBox, PageElement

logger = logging.getLogger(__name__)


class PDFLayoutParser:
    """Abstract base class for PDF layout parsers."""
    
    def parse(self, pdf_path: str) -> List[PageElement]:
        """Parse PDF and return list of page elements."""
        raise NotImplementedError


class DoclingLayoutParser(PDFLayoutParser):
    """Docling-based PDF layout parser."""
    
    def __init__(self):
        try:
            from docling.document_converter import DocumentConverter
            self.converter = DocumentConverter()
            logger.info("✅ Docling parser initialized")
        except ImportError as e:
            logger.error(f"❌ Docling import failed: {e}")
            raise RuntimeError(
                "Docling not installed. Run: pip install docling"
            ) from e
    
    def parse(self, pdf_path: str) -> List[PageElement]:
        """Parse PDF using Docling."""
        try:
            logger.info(f"📄 Parsing PDF with Docling: {pdf_path}")
            
            # Convert the document
            result = self.converter.convert(pdf_path)
            doc = result.document
            
            elements = []
            element_counter = 0
            
            # Export to dict - this has tables, pictures, etc.
            doc_dict = doc.export_to_dict()
            
            # Extract markdown for text content
            markdown_text = doc.export_to_markdown()
            
            logger.info(f"📊 Docling structure - Tables: {len(doc_dict.get('tables', []))}, Pictures: {len(doc_dict.get('pictures', []))}")
            
            # 1. Extract Tables
            tables = doc_dict.get('tables', [])
            for table_idx, table in enumerate(tables):
                element_counter += 1
                
                # Extract table data
                table_data = table.get('data', {})
                grid = table_data.get('grid', [])
                
                # Convert table to text representation
                table_text = self._table_to_text(grid)
                
                # Get page number (if available)
                prov = table.get('prov', [])
                page_num = prov[0].get('page', 1) if prov else 1
                
                # Get bounding box (if available)
                bbox_data = prov[0].get('bbox', {}) if prov else {}
                bbox = BoundingBox(
                    x0=bbox_data.get('l', 0),
                    y0=bbox_data.get('t', 0),
                    x1=bbox_data.get('r', 612),
                    y1=bbox_data.get('b', 792),
                    page_width=612,
                    page_height=792
                )
                
                element = PageElement(
                    id=f"table_{page_num}_{table_idx+1}",
                    type=BlockType.TABLE,
                    page=page_num,
                    bbox=bbox,
                    raw_content=table_text,
                    confidence=1.0,
                    metadata={
                        "table_index": table_idx,
                        "num_rows": len(grid),
                        "num_cols": len(grid[0]) if grid else 0,
                    }
                )
                elements.append(element)
            
            # 2. Extract Pictures/Figures
            pictures = doc_dict.get('pictures', [])
            for pic_idx, picture in enumerate(pictures):
                element_counter += 1
                
                # Get caption or description
                caption = picture.get('text', picture.get('caption', f"Figure {pic_idx+1}"))
                
                # Get page and bbox from prov
                prov = picture.get('prov', [])
                page_num = prov[0].get('page', 1) if prov else 1
                bbox_data = prov[0].get('bbox', {}) if prov else {}
                
                bbox = BoundingBox(
                    x0=bbox_data.get('l', 0),
                    y0=bbox_data.get('t', 0),
                    x1=bbox_data.get('r', 612),
                    y1=bbox_data.get('b', 792),
                    page_width=612,
                    page_height=792
                )
                
                element = PageElement(
                    id=f"figure_{page_num}_{pic_idx+1}",
                    type=BlockType.IMAGE,
                    page=page_num,
                    bbox=bbox,
                    raw_content=caption,
                    confidence=1.0,
                    metadata={
                        "image_index": pic_idx,
                    }
                )
                elements.append(element)
            
            # 3. Extract Text from Markdown
            # Split markdown into paragraphs and create text blocks
            paragraphs = [p.strip() for p in markdown_text.split('\n\n') if p.strip()]
            
            # Get total pages from Docling
            total_pages = len(list(doc.pages)) if hasattr(doc, 'pages') else 1
            
            # Distribute paragraphs across pages
            paras_per_page = max(1, len(paragraphs) // total_pages) if total_pages > 0 else len(paragraphs)
            
            for para_idx, para_text in enumerate(paragraphs):
                element_counter += 1
                
                # Detect block type from markdown syntax
                block_type = BlockType.TEXT
                if para_text.startswith('#'):
                    block_type = BlockType.TITLE
                elif para_text.startswith('-') or para_text.startswith('*'):
                    block_type = BlockType.LIST
                
                # Estimate page number based on paragraph index
                estimated_page = min(total_pages, (para_idx // paras_per_page) + 1)
                
                element = PageElement(
                    id=f"text_{estimated_page}_{para_idx+1}",
                    type=block_type,
                    page=estimated_page,
                    bbox=BoundingBox(0, 0, 612, 792, 612, 792),
                    raw_content=para_text,
                    confidence=1.0,
                    metadata={}
                )
                elements.append(element)
            
            logger.info(f"✅ Extracted {len(elements)} elements ({len(tables)} tables, {len(pictures)} pictures, {len(paragraphs)} text blocks)")
            return elements
            
        except Exception as e:
            logger.error(f"❌ Docling parsing failed: {e}", exc_info=True)
            raise RuntimeError(f"Failed to parse PDF with Docling: {e}") from e
    
    def _table_to_text(self, grid: list) -> str:
        """Convert table grid to text representation."""
        if not grid:
            return ""
        
        lines = []
        for row in grid:
            row_text = " | ".join(str(cell.get('text', '')) for cell in row)
            lines.append(row_text)
        
        return "\n".join(lines)
    
    def _map_item_type(self, label: str) -> BlockType:
        """Map Docling item type to our BlockType."""
        label_lower = label.lower()
        
        if "title" in label_lower or "heading" in label_lower or "header" in label_lower:
            return BlockType.TITLE
        elif "table" in label_lower:
            return BlockType.TABLE
        elif "figure" in label_lower or "image" in label_lower or "picture" in label_lower:
            return BlockType.IMAGE
        elif "list" in label_lower:
            return BlockType.LIST
        elif "section" in label_lower:
            return BlockType.SECTION_HEADER
        else:
            return BlockType.TEXT


class SimplePDFParser(PDFLayoutParser):
    """Fallback simple PDF parser using PyPDF."""
    
    def __init__(self):
        from langchain_community.document_loaders import PyPDFLoader
        self.loader_class = PyPDFLoader
        logger.info("✅ Simple PDF parser initialized")
    
    def parse(self, pdf_path: str) -> List[PageElement]:
        """Parse PDF using simple text extraction."""
        logger.info(f"📄 Parsing PDF with simple parser: {pdf_path}")
        
        try:
            loader = self.loader_class(pdf_path)
            pages = loader.load()
            
            elements = []
            for idx, page in enumerate(pages):
                page_num = idx + 1
                
                # Create a single text block per page
                element = PageElement(
                    id=f"page_{page_num}_text",
                    type=BlockType.TEXT,
                    page=page_num,
                    bbox=BoundingBox(0, 0, 612, 792, 612, 792),  # Full page
                    raw_content=page.page_content,
                    confidence=1.0,
                    metadata={}
                )
                elements.append(element)
            
            logger.info(f"✅ Extracted {len(elements)} pages from {pdf_path}")
            return elements
            
        except Exception as e:
            logger.error(f"❌ Simple PDF parsing failed: {e}")
            raise


def create_parser(parser_type: str = "docling") -> PDFLayoutParser:
    """Factory function to create PDF parser."""
    if parser_type == "docling":
        return DoclingLayoutParser()
    elif parser_type == "simple":
        return SimplePDFParser()
    else:
        logger.warning(f"Unknown parser type: {parser_type}, using simple parser")
        return SimplePDFParser()
