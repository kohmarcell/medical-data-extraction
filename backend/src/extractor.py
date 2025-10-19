"""
Enhanced OCR Extraction Module

This module provides enhanced PDF processing and OCR capabilities with improved
error handling, logging, and configuration management.
"""

import logging
import os
import tempfile
from typing import Dict, Any, Optional, List
from pathlib import Path

import pytesseract
from pdf2image import convert_from_path
from PIL import Image

from config import settings, setup_logging
from utils import preprocess_image
from parser_patient_details import PatientDetailsParser
from parser_prescription import PrescriptionParser
from exceptions import OCRError, ValidationError, FileProcessingError

# Setup logging
logger = logging.getLogger(__name__)

# Configure Tesseract path from settings
pytesseract.pytesseract.tesseract_cmd = settings.ocr.tesseract_path


class PDFProcessor:
    """Enhanced PDF processing with validation and error handling"""
    
    def __init__(self):
        self.poppler_path = settings.ocr.poppler_path
        self.max_file_size = settings.file_upload.max_file_size
        self.allowed_extensions = settings.file_upload.allowed_extensions
        
    def validate_file(self, file_path: str) -> bool:
        """Validate PDF file before processing"""
        try:
            path = Path(file_path)
            
            # Check if file exists
            if not path.exists():
                raise FileProcessingError(f"File not found: {file_path}")
            
            # Check file extension
            if path.suffix.lower() not in self.allowed_extensions:
                raise ValidationError(f"Invalid file extension. Allowed: {self.allowed_extensions}")
            
            # Check file size
            file_size = path.stat().st_size
            if file_size > self.max_file_size:
                raise ValidationError(f"File too large. Max size: {self.max_file_size} bytes")
            
            # Check if file is a valid PDF
            if not self._is_valid_pdf(file_path):
                raise ValidationError("Invalid PDF file format")
                
            return True
            
        except Exception as e:
            logger.error(f"File validation failed: {str(e)}")
            raise
    
    def _is_valid_pdf(self, file_path: str) -> bool:
        """Check if file is a valid PDF"""
        try:
            with open(file_path, 'rb') as file:
                header = file.read(4)
                return header == b'%PDF'
        except Exception:
            return False
    
    def convert_to_images(self, file_path: str) -> List[Image.Image]:
        """Convert PDF to images with enhanced error handling"""
        try:
            logger.info(f"Converting PDF to images: {file_path}")
            
            # Convert PDF to list of images
            pages = convert_from_path(
                file_path,
                poppler_path=self.poppler_path,
                dpi=300,  # Higher DPI for better OCR
                fmt='jpeg'
            )
            
            logger.info(f"Successfully converted {len(pages)} pages")
            return pages
            
        except Exception as e:
            logger.error(f"PDF conversion failed: {str(e)}")
            raise OCRError(f"Failed to convert PDF to images: {str(e)}")


class OCREngine:
    """Enhanced OCR engine with confidence scoring and multiple language support"""
    
    def __init__(self):
        self.language = settings.ocr.language
        self.config = self._get_tesseract_config()
    
    def _get_tesseract_config(self) -> str:
        """Get Tesseract configuration for optimal results"""
        return '--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz()[]{}.,;:!?-/\\@#$%^&*+=<>"\' '
    
    def extract_text_from_images(self, images: List[Image.Image]) -> Dict[str, Any]:
        """Extract text from images with confidence scoring"""
        try:
            logger.info(f"Extracting text from {len(images)} images")
            
            all_text = ""
            confidence_scores = []
            page_results = []
            
            for i, image in enumerate(images):
                try:
                    # Preprocess image
                    processed_image = preprocess_image(image)
                    
                    # Extract text with confidence
                    data = pytesseract.image_to_data(
                        processed_image,
                        lang=self.language,
                        config=self.config,
                        output_type=pytesseract.Output.DICT
                    )
                    
                    # Calculate confidence for this page
                    page_text = " ".join([word for word, conf in zip(data['text'], data['conf']) if int(conf) > 0])
                    page_confidence = sum([int(conf) for conf in data['conf'] if int(conf) > 0]) / len([conf for conf in data['conf'] if int(conf) > 0]) if data['conf'] else 0
                    
                    all_text += page_text + "\n"
                    confidence_scores.append(page_confidence)
                    
                    page_results.append({
                        'page_number': i + 1,
                        'text': page_text,
                        'confidence': page_confidence,
                        'word_count': len([word for word in data['text'] if word.strip()])
                    })
                    
                    logger.info(f"Page {i+1} processed with confidence: {page_confidence:.2f}%")
                    
                except Exception as e:
                    logger.error(f"Failed to process page {i+1}: {str(e)}")
                    page_results.append({
                        'page_number': i + 1,
                        'text': "",
                        'confidence': 0,
                        'error': str(e)
                    })
            
            # Calculate overall confidence
            overall_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
            
            result = {
                'text': all_text.strip(),
                'overall_confidence': overall_confidence,
                'page_count': len(images),
                'pages': page_results,
                'total_words': sum(page.get('word_count', 0) for page in page_results)
            }
            
            logger.info(f"OCR completed with overall confidence: {overall_confidence:.2f}%")
            return result
            
        except Exception as e:
            logger.error(f"OCR extraction failed: {str(e)}")
            raise OCRError(f"Failed to extract text from images: {str(e)}")


def extract(file_path: str, file_format: str) -> Dict[str, Any]:
    """
    Enhanced extraction function with comprehensive error handling and logging
    
    Args:
        file_path: Path to the PDF file
        file_format: Type of document ('prescription' or 'patient_details')
    
    Returns:
        Dictionary containing extracted data and metadata
    """
    try:
        logger.info(f"Starting extraction for file: {file_path}, format: {file_format}")
        
        # Initialize processors
        pdf_processor = PDFProcessor()
        ocr_engine = OCREngine()
        
        # Validate file
        pdf_processor.validate_file(file_path)
        
        # Convert PDF to images
        images = pdf_processor.convert_to_images(file_path)
        
        # Extract text using OCR
        ocr_result = ocr_engine.extract_text_from_images(images)
        
        # Parse extracted text based on document type
        if file_format == "prescription":
            parser = PrescriptionParser(ocr_result['text'])
            extracted_data = parser.parse()
        elif file_format == "patient_details":
            parser = PatientDetailsParser(ocr_result['text'])
            extracted_data = parser.parse()
        else:
            raise ValidationError(f"Invalid file format: {file_format}")
        
        # Add OCR metadata to result
        result = {
            'extracted_data': extracted_data,
            'ocr_metadata': {
                'confidence': ocr_result['overall_confidence'],
                'page_count': ocr_result['page_count'],
                'total_words': ocr_result['total_words'],
                'processing_time': None  # TODO: Add timing
            },
            'file_info': {
                'file_name': os.path.basename(file_path),
                'file_size': os.path.getsize(file_path),
                'document_type': file_format
            }
        }
        
        logger.info(f"Extraction completed successfully for {file_path}")
        return result
        
    except Exception as e:
        logger.error(f"Extraction failed for {file_path}: {str(e)}")
        raise


def extract_with_temp_file(file_content: bytes, file_format: str) -> Dict[str, Any]:
    """
    Extract data from file content using temporary file
    
    Args:
        file_content: File content as bytes
        file_format: Type of document
    
    Returns:
        Dictionary containing extracted data and metadata
    """
    temp_file = None
    try:
        # Create temporary file
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_file:
            temp_file.write(file_content)
            temp_file_path = temp_file.name
        
        # Extract data
        result = extract(temp_file_path, file_format)
        
        return result
        
    except Exception as e:
        logger.error(f"Temporary file extraction failed: {str(e)}")
        raise
    finally:
        # Clean up temporary file
        if temp_file and os.path.exists(temp_file.name):
            try:
                os.unlink(temp_file.name)
            except Exception as e:
                logger.warning(f"Failed to clean up temporary file: {str(e)}")


if __name__ == "__main__":
    # Setup logging for standalone execution
    setup_logging(settings)
    
    # Test extraction
    try:
        # Test with patient details
        result = extract("backend/resources/patient_details/pd_1.pdf", "patient_details")
        print("Patient Details Extraction Result:")
        print(result)
        
        # Test with prescription
        result = extract("backend/resources/prescription/pre_1.pdf", "prescription")
        print("\nPrescription Extraction Result:")
        print(result)
        
    except Exception as e:
        logger.error(f"Test extraction failed: {str(e)}")
        print(f"Error: {str(e)}")

if __name__ == "__main__":
    # data = extract("backend/resources/prescription/pre_1.pdf", "prescription")
    data = extract("backend/resources/patient_details/pd_1.pdf", "patient_details")
    print(data)

    # path = backend\resources\prescription\pre_1.pdf