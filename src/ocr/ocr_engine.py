"""
OCR (Optical Character Recognition) Engine
Extracts text from scanned documents and images using Tesseract.
"""

import logging
from pathlib import Path
from typing import Optional, Union, Tuple
from dataclasses import dataclass

from ..config import OCRConfig

logger = logging.getLogger(__name__)


@dataclass
class OCRResult:
    """Result of OCR processing."""
    text: str
    confidence: float
    num_pages: int = 1
    method: str = "pytesseract"
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            "text": self.text,
            "confidence": round(self.confidence, 4),
            "num_pages": self.num_pages,
            "method": self.method
        }


class OCREngine:
    """
    OCR Engine for extracting text from images and scanned documents.
    Supports both Tesseract and EasyOCR.
    """
    
    def __init__(self, config: OCRConfig = None):
        """
        Initialize OCR Engine.
        
        Args:
            config: OCRConfig instance with settings
        """
        self.config = config or OCRConfig()
        self.tesseract_installed = self._check_tesseract()
        
        if self.config.use_tesseract and not self.tesseract_installed:
            logger.warning(
                "Tesseract not installed. Install with: apt-get install tesseract-ocr"
            )
    
    def _check_tesseract(self) -> bool:
        """Check if Tesseract is installed."""
        try:
            import pytesseract
            from PIL import Image
            
            # Try to get version
            pytesseract.get_tesseract_version()
            return True
        except Exception as e:
            logger.warning(f"Tesseract check failed: {e}")
            return False
    
    def extract_text_tesseract(self, image_path: Union[str, Path]) -> OCRResult:
        """
        Extract text from image using Tesseract.
        
        Args:
            image_path: Path to image file
            
        Returns:
            OCRResult with extracted text
        """
        try:
            import pytesseract
            from PIL import Image
            
            image_path = Path(image_path)
            if not image_path.exists():
                raise FileNotFoundError(f"Image not found: {image_path}")
            
            # Open image
            image = Image.open(image_path)
            
            # Extract text
            text = pytesseract.image_to_string(
                image,
                lang=self.config.language
            )
            
            # Get detailed data for confidence
            data = pytesseract.image_to_data(image, lang=self.config.language)
            
            confidence = self._calculate_confidence_tesseract(data)
            
            logger.info(f"Extracted text from {image_path} with confidence {confidence:.2f}")
            
            return OCRResult(
                text=text.strip(),
                confidence=confidence,
                num_pages=1,
                method="pytesseract"
            )
        
        except ImportError:
            raise ImportError(
                "pytesseract is required. Install with: pip install pytesseract"
            )
        except Exception as e:
            logger.error(f"Error in Tesseract OCR: {e}")
            raise
    
    def _calculate_confidence_tesseract(self, data: str) -> float:
        """Calculate average confidence from Tesseract data."""
        try:
            lines = data.split('\n')
            confidences = []
            
            for line in lines[1:]:  # Skip header
                parts = line.split('\t')
                if len(parts) >= 11:
                    try:
                        conf = float(parts[10])
                        if conf > 0:  # Ignore non-recognized characters (conf = -1)
                            confidences.append(conf / 100.0)
                    except ValueError:
                        pass
            
            return sum(confidences) / len(confidences) if confidences else 0.5
        except Exception as e:
            logger.warning(f"Could not calculate confidence: {e}")
            return 0.5
    
    def extract_text_easyocr(self, image_path: Union[str, Path]) -> OCRResult:
        """
        Extract text from image using EasyOCR.
        Fallback option with GPU support.
        
        Args:
            image_path: Path to image file
            
        Returns:
            OCRResult with extracted text
        """
        try:
            import easyocr
            
            image_path = Path(image_path)
            if not image_path.exists():
                raise FileNotFoundError(f"Image not found: {image_path}")
            
            # Initialize reader (GPU will be used if available)
            reader = easyocr.Reader([self.config.language])
            
            # Extract text
            results = reader.readtext(str(image_path))
            
            text = "\n".join([result[1] for result in results])
            confidence = sum(result[2] for result in results) / len(results) if results else 0.5
            
            logger.info(f"Extracted text from {image_path} with EasyOCR (confidence: {confidence:.2f})")
            
            return OCRResult(
                text=text.strip(),
                confidence=confidence,
                num_pages=1,
                method="easyocr"
            )
        
        except ImportError:
            raise ImportError(
                "easyocr is required. Install with: pip install easyocr"
            )
        except Exception as e:
            logger.error(f"Error in EasyOCR: {e}")
            raise
    
    def extract_text(self, image_path: Union[str, Path]) -> OCRResult:
        """
        Extract text from image using best available method.
        
        Args:
            image_path: Path to image file
            
        Returns:
            OCRResult with extracted text
        """
        try:
            if self.config.use_tesseract and self.tesseract_installed:
                return self.extract_text_tesseract(image_path)
            else:
                return self.extract_text_easyocr(image_path)
        except Exception as e:
            logger.error(f"OCR extraction failed: {e}")
            raise
    
    def extract_text_from_pdf_image(
        self,
        pdf_path: Union[str, Path]
    ) -> OCRResult:
        """
        Extract text from scanned PDF (image-based).
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            OCRResult with extracted text
        """
        try:
            from pdf2image import convert_from_path
            
            pdf_path = Path(pdf_path)
            if not pdf_path.exists():
                raise FileNotFoundError(f"PDF not found: {pdf_path}")
            
            # Convert PDF pages to images
            logger.info(f"Converting PDF to images: {pdf_path}")
            images = convert_from_path(
                str(pdf_path),
                dpi=self.config.dpi,
                timeout=self.config.timeout
            )
            
            # Extract text from each page
            all_text = []
            total_confidence = 0
            
            for i, image in enumerate(images):
                logger.info(f"Processing page {i+1}/{len(images)}")
                
                # Save image temporarily
                temp_image_path = Path.home() / f".tmp_page_{i}.jpg"
                image.save(temp_image_path)
                
                try:
                    # OCR each page
                    result = self._ocr_image_pil(image)
                    all_text.append(result[0])
                    total_confidence += result[1]
                finally:
                    if temp_image_path.exists():
                        temp_image_path.unlink()
            
            combined_text = "\n---PAGE BREAK---\n".join(all_text)
            avg_confidence = total_confidence / len(images) if images else 0.5
            
            logger.info(f"Extracted text from PDF with {len(images)} pages")
            
            return OCRResult(
                text=combined_text.strip(),
                confidence=avg_confidence,
                num_pages=len(images),
                method="pytesseract"
            )
        
        except ImportError:
            raise ImportError(
                "pdf2image is required. Install with: pip install pdf2image"
            )
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}")
            raise
    
    def _ocr_image_pil(self, image) -> Tuple[str, float]:
        """OCR a PIL Image object."""
        try:
            import pytesseract
            
            text = pytesseract.image_to_string(
                image,
                lang=self.config.language
            )
            
            # Get confidence data
            data = pytesseract.image_to_data(image, lang=self.config.language)
            confidence = self._calculate_confidence_tesseract(data)
            
            return text.strip(), confidence
        except Exception as e:
            logger.warning(f"Could not OCR image: {e}")
            return "", 0.5


def create_ocr_engine(config: Optional[OCRConfig] = None) -> OCREngine:
    """Factory function to create OCR engine."""
    return OCREngine(config or OCRConfig())
