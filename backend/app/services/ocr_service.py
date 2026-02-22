"""
OCR service for extracting text from images.
Supports Turkish and English using Tesseract.
"""
import logging
from pathlib import Path
from typing import Optional
import re

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class OCRService:
    """Extract text from images using Tesseract OCR."""
    
    def __init__(self):
        self.enabled = settings.enable_ocr
        self.langs = "tur+eng"  # Turkish + English
        
        if self.enabled:
            try:
                import pytesseract
                from PIL import Image
                self.pytesseract = pytesseract
                self.Image = Image
                logger.info("✅ OCR Service initialized (Tesseract)")
            except ImportError as e:
                logger.error(f"❌ OCR initialization failed: {e}")
                self.enabled = False
                raise
        else:
            logger.info("⏭️ OCR Service disabled")
    
    def extract_text(self, image_path: str) -> Optional[str]:
        """
        Extract text from image using OCR.
        
        Args:
            image_path: Path to image file
            
        Returns:
            Extracted text or None if OCR fails
        """
        if not self.enabled:
            logger.debug("OCR is disabled")
            return None
        
        try:
            # Load image
            image = self.Image.open(image_path)
            
            # Perform OCR
            logger.info(f"🔍 Extracting text from image: {Path(image_path).name}")
            text = self.pytesseract.image_to_string(
                image,
                lang=self.langs,
                config='--psm 6'  # Assume single uniform block of text
            )
            
            # Clean extracted text
            cleaned_text = self._clean_text(text)
            
            if cleaned_text:
                logger.info(f"✅ OCR extracted {len(cleaned_text)} characters")
                return cleaned_text
            else:
                logger.warning("⚠️ No text extracted from image")
                return None
                
        except Exception as e:
            logger.error(f"❌ OCR extraction failed: {e}")
            return None
    
    def _clean_text(self, text: str) -> str:
        """Clean OCR output text."""
        if not text:
            return ""
        
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove common OCR artifacts
        text = re.sub(r'[\x00-\x08\x0b-\x0c\x0e-\x1f]', '', text)
        
        # Remove isolated single characters (common OCR noise)
        text = re.sub(r'\b[a-zA-Z]\b', '', text)
        
        return text.strip()
    
    def is_available(self) -> bool:
        """Check if OCR service is available."""
        return self.enabled


# Global OCR service instance
_ocr_service = None

def get_ocr_service() -> OCRService:
    """Get OCR service singleton."""
    global _ocr_service
    if _ocr_service is None:
        _ocr_service = OCRService()
    return _ocr_service
