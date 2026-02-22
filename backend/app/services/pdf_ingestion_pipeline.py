"""
Main PDF ingestion pipeline orchestrator.
Coordinates layout parsing, block extraction, processing, and embedding.
"""
import logging
import time
from pathlib import Path
from typing import List

from app.core.config import get_settings
from app.services.pdf_models import Block, ProcessingResult, SemanticChunk
from app.services.pdf_layout_parser import create_parser
from app.services.block_extractor import BlockExtractor
from app.services.multimodal_llm_service import MultimodalLLMService
from app.services.block_processors import (
    TextBlockProcessor,
    TableBlockProcessor,
    ImageBlockProcessor
)

logger = logging.getLogger(__name__)
settings = get_settings()


class PDFIngestionPipeline:
    """
    Main orchestrator for advanced PDF ingestion.
    
    Pipeline stages:
    0. Initialize services
    1. Parse layout (Docling)
    2. Extract blocks
    3. Sort blocks globally
    4. Process blocks by type (text, table, image)
    5. Generate semantic chunks
    """
    
    def __init__(self):
        # Initialize parser
        self.parser = create_parser(settings.pdf_parser)
        
        # Initialize block extractor
        self.extractor = BlockExtractor()
        
        # Initialize LLM service
        self.llm_service = MultimodalLLMService()
        
        # Initialize processors
        self.text_processor = TextBlockProcessor()
        self.table_processor = TableBlockProcessor(self.llm_service)
        self.image_processor = ImageBlockProcessor(self.llm_service)
        
        logger.info("✅ PDF Ingestion Pipeline initialized")
    
    def ingest(self, pdf_path: str, document_id: str) -> ProcessingResult:
        """
        Main ingestion entry point.
        
        Args:
            pdf_path: Path to PDF file
            document_id: Unique document identifier
        
        Returns:
            ProcessingResult with chunks and metadata
        """
        start_time = time.time()
        errors = []
        
        try:
            logger.info(f"🚀 Starting PDF ingestion: {pdf_path}")
            
            # Stage 1: Parse layout
            logger.info("📄 Stage 1: Parsing PDF layout...")
            elements = self.parser.parse(pdf_path)
            
            if not elements:
                raise ValueError("No elements extracted from PDF")
            
            # Stage 2: Extract blocks
            logger.info("📦 Stage 2: Extracting blocks...")
            blocks = self.extractor.extract_blocks(elements)
            
            # Stage 3: Sort blocks globally
            logger.info("🔄 Stage 3: Sorting blocks...")
            sorted_blocks = self.extractor.sort_blocks(blocks)
            
            # Assign reference IDs (table_id, figure_id)
            sorted_blocks = self.extractor.assign_reference_ids(sorted_blocks)
            
            # Stage 4-5: Process blocks and create chunks
            logger.info("⚙️ Stage 4-5: Processing blocks...")
            chunks = self._process_blocks(sorted_blocks, pdf_path, errors)
            
            # Get statistics
            stats = self.extractor.get_statistics(sorted_blocks)
            
            processing_time = time.time() - start_time
            
            result = ProcessingResult(
                document_id=document_id,
                total_pages=stats["total_pages"],
                total_blocks=stats["total_blocks"],
                blocks_by_type=stats["blocks_by_type"],
                chunks=chunks,
                processing_time=processing_time,
                errors=errors
            )
            
            logger.info(f"✅ Ingestion complete: {len(chunks)} chunks in {processing_time:.2f}s")
            return result
            
        except Exception as e:
            logger.error(f"❌ PDF ingestion failed: {e}", exc_info=True)
            raise
    
    def _process_blocks(
        self,
        blocks: List[Block],
        pdf_path: str,
        errors: List[str]
    ) -> List[SemanticChunk]:
        """Process all blocks and create semantic chunks."""
        chunks = []
        
        for i, block in enumerate(blocks, 1):
            try:
                logger.debug(f"Processing block {i}/{len(blocks)}: {block.type.value}")
                
                chunk = None
                
                # Route to appropriate processor
                if block.type.value in ["text", "title", "section_header", "list"]:
                    chunk = self.text_processor.process(block)
                
                elif block.type.value == "table":
                    chunk = self.table_processor.process(block, pdf_path)
                
                elif block.type.value == "image":
                    chunk = self.image_processor.process(block, pdf_path)
                
                if chunk:
                    chunks.append(chunk)
                    logger.debug(f"✅ Created chunk: {chunk.id}")
                
            except Exception as e:
                error_msg = f"Failed to process block {block.id}: {e}"
                logger.error(f"❌ {error_msg}")
                errors.append(error_msg)
                continue
        
        logger.info(f"✅ Processed {len(blocks)} blocks → {len(chunks)} chunks")
        return chunks


def ingest_pdf(pdf_path: str, document_id: str) -> ProcessingResult:
    """
    Convenience function for PDF ingestion.
    
    Args:
        pdf_path: Path to PDF file
        document_id: Unique document identifier
    
    Returns:
        ProcessingResult with chunks and metadata
    """
    pipeline = PDFIngestionPipeline()
    return pipeline.ingest(pdf_path, document_id)
