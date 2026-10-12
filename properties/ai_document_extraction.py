"""
AI Document Extraction Service
Enhanced text extraction from PDF, Word, images with OCR support
"""

import logging
from typing import Dict, Optional
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class ExtractionMethod(Enum):
    """Methods for text extraction"""
    PDF_PARSER = "pdf_parser"
    WORD_DOCX = "word_docx"
    OCR = "ocr"
    TEXT_PLAIN = "text_plain"
    FALLBACK = "fallback"


@dataclass
class ExtractionResult:
    """Result from document text extraction"""
    success: bool
    text: str
    page_count: int
    confidence: float
    method: ExtractionMethod
    metadata: Dict
    error: Optional[str] = None


class DocumentExtractionService:
    """Enhanced document text extraction service"""
    
    def __init__(self):
        self.pdf_available = self._check_pdf()
        self.word_available = self._check_word()
        self.ocr_available = self._check_ocr()
    
    def _check_pdf(self) -> Dict:
        """Check PDF libraries"""
        libs = {}
        try:
            import PyPDF2
            libs['pypdf2'] = True
        except:
            libs['pypdf2'] = False
        try:
            import pdfplumber
            libs['pdfplumber'] = True
        except:
            libs['pdfplumber'] = False
        return libs
    
    def _check_word(self) -> bool:
        """Check python-docx"""
        try:
            import docx
            return True
        except:
            return False
    
    def _check_ocr(self) -> Dict:
        """Check OCR libraries"""
        libs = {}
        try:
            import pytesseract
            libs['tesseract'] = True
        except:
            libs['tesseract'] = False
        try:
            import easyocr
            libs['easyocr'] = True
        except:
            libs['easyocr'] = False
        return libs
    
    def extract_text(self, data: bytes, mime_type: str, filename: str = None) -> ExtractionResult:
        """Extract text from document"""
        if mime_type == 'application/pdf':
            return self._extract_pdf(data)
        elif mime_type in ['application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document']:
            return self._extract_word(data)
        elif mime_type.startswith('image/'):
            return self._extract_image(data)
        elif mime_type.startswith('text/'):
            return self._extract_text(data)
        return ExtractionResult(False, "", 0, 0.0, ExtractionMethod.FALLBACK, {}, f"Unsupported: {mime_type}")
    
    def _extract_pdf(self, data: bytes) -> ExtractionResult:
        """Extract from PDF"""
        # Try pdfplumber
        if self.pdf_available.get('pdfplumber'):
            try:
                import pdfplumber
                import io
                text_parts = []
                with pdfplumber.open(io.BytesIO(data)) as pdf:
                    for page in pdf.pages:
                        txt = page.extract_text()
                        if txt:
                            text_parts.append(txt)
                return ExtractionResult(True, '\n'.join(text_parts), len(pdf.pages), 0.9, 
                                      ExtractionMethod.PDF_PARSER, {'lib': 'pdfplumber'})
            except Exception as e:
                logger.error(f"pdfplumber error: {e}")
        
        # Try PyPDF2
        if self.pdf_available.get('pypdf2'):
            try:
                import PyPDF2
                import io
                reader = PyPDF2.PdfReader(io.BytesIO(data))
                text = '\n'.join(page.extract_text() for page in reader.pages)
                return ExtractionResult(True, text, len(reader.pages), 0.8, 
                                      ExtractionMethod.PDF_PARSER, {'lib': 'pypdf2'})
            except Exception as e:
                logger.error(f"PyPDF2 error: {e}")
        
        return ExtractionResult(False, "", 0, 0.0, ExtractionMethod.PDF_PARSER, {}, "No PDF library")
    
    def _extract_word(self, data: bytes) -> ExtractionResult:
        """Extract from Word"""
        if not self.word_available:
            return ExtractionResult(False, "", 0, 0.0, ExtractionMethod.WORD_DOCX, {}, "python-docx not available")
        try:
            import docx
            import io
            doc = docx.Document(io.BytesIO(data))
            text = '\n'.join(p.text for p in doc.paragraphs if p.text.strip())
            return ExtractionResult(True, text, 1, 0.9, ExtractionMethod.WORD_DOCX, {})
        except Exception as e:
            return ExtractionResult(False, "", 0, 0.0, ExtractionMethod.WORD_DOCX, {}, str(e))
    
    def _extract_image(self, data: bytes) -> ExtractionResult:
        """Extract from image with OCR"""
        # Try EasyOCR (better for Arabic)
        if self.ocr_available.get('easyocr'):
            try:
                import easyocr
                import numpy as np
                from PIL import Image
                import io
                
                reader = easyocr.Reader(['ar', 'en'])
                img = Image.open(io.BytesIO(data))
                img_array = np.array(img)
                results = reader.readtext(img_array)
                text = '\n'.join(r[1] for r in results)
                confidence = sum(r[2] for r in results) / len(results) if results else 0
                return ExtractionResult(True, text, 1, confidence, ExtractionMethod.OCR, {'lib': 'easyocr'})
            except Exception as e:
                logger.error(f"EasyOCR error: {e}")
        
        # Try Tesseract
        if self.ocr_available.get('tesseract'):
            try:
                import pytesseract
                from PIL import Image
                import io
                
                img = Image.open(io.BytesIO(data))
                text = pytesseract.image_to_string(img, lang='ara+eng')
                return ExtractionResult(True, text, 1, 0.7, ExtractionMethod.OCR, {'lib': 'tesseract'})
            except Exception as e:
                logger.error(f"Tesseract error: {e}")
        
        return ExtractionResult(False, "", 0, 0.0, ExtractionMethod.OCR, {}, "No OCR library")
    
    def _extract_text(self, data: bytes) -> ExtractionResult:
        """Extract from plain text"""
        try:
            text = data.decode('utf-8', errors='ignore')
            return ExtractionResult(True, text, 1, 1.0, ExtractionMethod.TEXT_PLAIN, {})
        except Exception as e:
            return ExtractionResult(False, "", 0, 0.0, ExtractionMethod.TEXT_PLAIN, {}, str(e))


# Global instance
document_extraction_service = DocumentExtractionService()
