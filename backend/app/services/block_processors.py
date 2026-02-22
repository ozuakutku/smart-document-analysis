"""
Block processors for different content types.
Processes text, tables, and images into semantic chunks.
"""
import json
import logging
import re
from pathlib import Path
from typing import List, Optional
import tempfile

from app.core.config import get_settings
from app.services.pdf_models import Block, BlockType, SemanticChunk
from app.services.multimodal_llm_service import MultimodalLLMService
from app.services.ocr_service import get_ocr_service

logger = logging.getLogger(__name__)
settings = get_settings()


class TextBlockProcessor:
    """Processes text blocks into semantic chunks."""
    
    def __init__(self):
        self.min_length = settings.min_text_length
    
    def process(self, block: Block) -> Optional[SemanticChunk]:
        """Process a text block."""
        if block.type not in [BlockType.TEXT, BlockType.TITLE, BlockType.SECTION_HEADER, BlockType.LIST]:
            return None
        
        # Clean the text
        text = self._clean_text(str(block.raw_content))
        
        # Skip if too short
        if len(text) < self.min_length:
            logger.debug(f"⏭️ Skipping short text block: {len(text)} chars")
            return None
        
        chunk = SemanticChunk(
            id=block.id,
            type=block.type,
            page=block.page,
            y_position=block.y_position,
            content=text,
            raw_data=None,
            reference_id=None,
            metadata={
                "section": self._detect_section(text),
                **block.metadata
            }
        )
        
        return chunk
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove common PDF artifacts
        text = re.sub(r'[\x00-\x08\x0b-\x0c\x0e-\x1f]', '', text)
        return text.strip()
    
    def _detect_section(self, text: str) -> Optional[str]:
        """Try to detect section name from text."""
        # Simple heuristic: if text starts with number or is short and capitalized
        if len(text) < 100:
            # Check if it looks like a section header
            if re.match(r'^[\d\.]+ [A-Z]', text) or text.isupper():
                return text[:50]
        return None


class TableBlockProcessor:
    """Processes table blocks using Camelot and LLM summarization."""
    
    def __init__(self, llm_service: MultimodalLLMService):
        self.llm_service = llm_service
        self.use_summarization = settings.use_table_summarization
        self.max_cells = settings.max_table_cells
    
    def process(self, block: Block, pdf_path: str) -> Optional[SemanticChunk]:
        """Process a table block."""
        if block.type != BlockType.TABLE:
            return None
        
        # Get table_id from metadata
        table_id = block.metadata.get("table_id", f"table_{block.id}")
        
        # Extract table structure
        table_data = self._extract_table(pdf_path, block)
        
        if not table_data:
            logger.warning(f"⚠️ Could not extract table data for {table_id}")
            return None
        
        # Generate summary using LLM
        if self.use_summarization:
            try:
                summary = self.llm_service.summarize_table(table_data, table_id)
            except Exception as e:
                logger.error(f"❌ Table summarization failed: {e}")
                summary = self._fallback_table_description(table_data, table_id)
        else:
            summary = self._fallback_table_description(table_data, table_id)
        
        chunk = SemanticChunk(
            id=block.id,
            type=BlockType.TABLE,
            page=block.page,
            y_position=block.y_position,
            content=summary,
            raw_data=table_data,
            reference_id=table_id,
            metadata={
                "table_id": table_id,
                "num_rows": len(table_data.get("rows", [])),
                "num_cols": len(table_data.get("headers", [])),
                **block.metadata
            }
        )
        
        return chunk
    
    def _extract_table(self, pdf_path: str, block: Block) -> Optional[dict]:
        """Extract table structure using Camelot."""
        try:
            import camelot
            
            page_num = block.page
            
            # Extract tables from the specific page
            tables = camelot.read_pdf(
                pdf_path,
                pages=str(page_num),
                flavor='lattice',  # Works better for tables with lines
                strip_text='\n'
            )
            
            if len(tables) == 0:
                # Try with stream flavor
                tables = camelot.read_pdf(
                    pdf_path,
                    pages=str(page_num),
                    flavor='stream',  # Works for tables without lines
                    strip_text='\n'
                )
            
            if len(tables) == 0:
                logger.warning(f"⚠️ No tables found on page {page_num}")
                return None
            
            # Get the first table (or find the one closest to the block bbox)
            table = tables[0]
            
            # Convert to our format
            df = table.df
            
            # Extract headers and rows
            headers = df.iloc[0].tolist() if len(df) > 0 else []
            rows = df.iloc[1:].values.tolist() if len(df) > 1 else []
            
            table_data = {
                "headers": headers,
                "rows": rows,
                "accuracy": table.accuracy if hasattr(table, 'accuracy') else 100.0
            }
            
            logger.info(f"✅ Extracted table: {len(rows)} rows x {len(headers)} cols")
            return table_data
            
        except Exception as e:
            logger.error(f"❌ Table extraction failed: {e}")
            return None
    
    def _fallback_table_description(self, table_data: dict, table_id: str) -> str:
        """Fallback description when LLM summarization is disabled."""
        num_rows = len(table_data.get("rows", []))
        num_cols = len(table_data.get("headers", []))
        headers = ", ".join(str(h) for h in table_data.get("headers", [])[:5])
        
        return f"{table_id}: Table with {num_rows} rows and {num_cols} columns. Headers: {headers}"


class ImageBlockProcessor:
    """Processes image blocks using Vision LLM."""
    
    def __init__(self, llm_service: MultimodalLLMService):
        self.llm_service = llm_service
        self.ocr_service = get_ocr_service()
        self.use_vision = settings.use_vision_llm
    
    def process(self, block: Block, pdf_path: str) -> Optional[SemanticChunk]:
        """Process an image block."""
        if block.type != BlockType.IMAGE:
            return None
            
        figure_id = block.metadata.get("figure_id", f"figure_{block.id}")
        
        # Determine if input is a PDF or an image
        is_pdf = pdf_path.lower().endswith('.pdf')
        
        image_path = None
        is_temp_image = False
        
        if is_pdf:
            # Extract image from PDF
            image_path = self._extract_image(pdf_path, block)
            is_temp_image = True
        else:
            # Standalone image: use it directly
            image_path = pdf_path
            is_temp_image = False
        
        if not image_path:
            logger.warning(f"⚠️ Could not extract image for {figure_id}")
            return None
        
        # 1. OCR: Extract text from image (critical for scanned docs)
        ocr_text = self.ocr_service.extract_text(image_path)
        
        # 2. Vision: Describe image using Vision LLM
        vision_description = ""
        if self.use_vision:
            try:
                vision_description = self.llm_service.describe_image(image_path, figure_id)
            except Exception as e:
                logger.error(f"❌ Image description failed: {e}")
                vision_description = f"Image in document ({figure_id})"
        else:
            vision_description = f"Image on page {block.page}"
            
        # 3. Combine OCR text and Vision description
        content_parts = []
        if vision_description:
            content_parts.append(f"Visual Description: {vision_description}")
        if ocr_text:
            content_parts.append(f"Extracted Text (OCR): {ocr_text}")
            
        final_content = "\n\n".join(content_parts) if content_parts else f"Image {figure_id}"
        
        chunk = SemanticChunk(
            id=block.id,
            type=BlockType.IMAGE,
            page=block.page,
            y_position=block.y_position,
            content=final_content,
            raw_data={"image_path": image_path, "ocr_text": ocr_text},
            reference_id=figure_id,
            metadata={
                "figure_id": figure_id,
                **block.metadata
            }
        )
        
        # Clean up temp image file ONLY if it was extracted from PDF
        if is_temp_image and image_path:
            try:
                Path(image_path).unlink()
            except:
                pass
        
        return chunk
    
    def _extract_image(self, pdf_path: str, block: Block) -> Optional[str]:
        """Extract image from PDF and save to temp file."""
        try:
            from pdf2image import convert_from_path
            from PIL import Image
            
            page_num = block.page
            
            # Convert PDF page to image
            images = convert_from_path(
                pdf_path,
                first_page=page_num,
                last_page=page_num,
                dpi=150
            )
            
            if not images:
                return None
            
            page_image = images[0]
            
            # Crop to bounding box if available
            if block.bbox and block.bbox.width > 0:
                # Convert normalized coords to pixels
                width, height = page_image.size
                x0 = int(block.bbox.x0 * width / block.bbox.page_width)
                y0 = int(block.bbox.y0 * height / block.bbox.page_height)
                x1 = int(block.bbox.x1 * width / block.bbox.page_width)
                y1 = int(block.bbox.y1 * height / block.bbox.page_height)
                
                # Ensure correct ordering (x0 < x1, y0 < y1)
                x0, x1 = min(x0, x1), max(x0, x1)
                y0, y1 = min(y0, y1), max(y0, y1)
                
                cropped = page_image.crop((x0, y0, x1, y1))
            else:
                cropped = page_image
            
            # Save to temp file
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.jpg')
            cropped.save(temp_file.name, 'JPEG')
            
            logger.info(f"✅ Extracted image to {temp_file.name}")
            return temp_file.name
            
        except Exception as e:
            logger.error(f"❌ Image extraction failed: {e}")
            return None
