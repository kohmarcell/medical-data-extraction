"""
Enhanced Abstract Parser for Medical Documents

This module provides an enhanced abstract base class for medical document parsers
with improved error handling, validation, and extensibility features.
"""

import logging
import re
import json
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass
from enum import Enum

from exceptions import ParsingError, ValidationError

logger = logging.getLogger(__name__)


class ParserStatus(Enum):
    """Enumeration for parser status"""
    SUCCESS = "success"
    PARTIAL_SUCCESS = "partial_success"
    FAILED = "failed"
    NOT_PROCESSED = "not_processed"


@dataclass
class ParseResult:
    """Data class for parsing results"""
    status: ParserStatus
    data: Dict[str, Any]
    confidence: float
    errors: List[str]
    warnings: List[str]
    metadata: Dict[str, Any]


@dataclass
class FieldPattern:
    """Data class for field extraction patterns"""
    name: str
    pattern: str
    flags: int = 0
    required: bool = True
    validator: Optional[str] = None
    formatter: Optional[str] = None
    fallback_patterns: List[str] = None
    
    def __post_init__(self):
        if self.fallback_patterns is None:
            self.fallback_patterns = []


class MedicalDocParser(ABC):
    """
    Enhanced abstract base class for medical document parsers
    
    Provides common functionality for parsing medical documents with
    improved error handling, validation, and extensibility.
    """
    
    def __init__(self, text: str, strict_mode: bool = False):
        """
        Initialize parser with document text
        
        Args:
            text: Extracted text from document
            strict_mode: If True, raises exceptions for missing required fields
        """
        self.text = text
        self.strict_mode = strict_mode
        self.fields = {}
        self.errors = []
        self.warnings = []
        self.metadata = {}
        
        # Preprocess text
        self.processed_text = self._preprocess_text(text)
        
        logger.debug(f"Initialized {self.__class__.__name__} parser")
    
    def _preprocess_text(self, text: str) -> str:
        """
        Preprocess text before parsing
        
        Args:
            text: Raw text from OCR
            
        Returns:
            Preprocessed text
        """
        try:
            # Remove excessive whitespace
            text = re.sub(r'\s+', ' ', text)
            
            # Remove common OCR artifacts
            text = re.sub(r'[^\w\s\-\.\,\:\;\(\)\[\]\/\&\@\#\%]', '', text)
            
            # Normalize line endings
            text = re.sub(r'\r\n|\r', '\n', text)
            
            return text.strip()
            
        except Exception as e:
            logger.warning(f"Text preprocessing failed: {str(e)}")
            return text
    
    @abstractmethod
    def get_field_patterns(self) -> List[FieldPattern]:
        """
        Get field patterns for this parser
        
        Returns:
            List of field patterns
        """
        pass
    
    @abstractmethod
    def parse(self) -> Dict[str, Any]:
        """
        Parse the document and extract fields
        
        Returns:
            Dictionary containing extracted data
        """
        pass
    
    def extract_field(self, pattern: FieldPattern) -> Optional[str]:
        """
        Extract a single field using pattern with fallbacks
        
        Args:
            pattern: Field pattern to extract
            
        Returns:
            Extracted field value or None
        """
        try:
            # Try primary pattern first
            match = self._extract_with_pattern(pattern.pattern, pattern.flags)
            
            # Try fallback patterns if primary failed
            if not match and pattern.fallback_patterns:
                for fallback_pattern in pattern.fallback_patterns:
                    match = self._extract_with_pattern(fallback_pattern, pattern.flags)
                    if match:
                        self.warnings.append(f"Used fallback pattern for {pattern.name}")
                        break
            
            if match:
                # Validate extracted value
                if pattern.validator:
                    if not self._validate_field(match, pattern.validator):
                        error_msg = f"Validation failed for {pattern.name}: {match}"
                        self.errors.append(error_msg)
                        if pattern.required and self.strict_mode:
                            raise ValidationError(error_msg)
                        return None
                
                # Format extracted value
                if pattern.formatter:
                    match = self._format_field(match, pattern.formatter)
                
                return match
            else:
                if pattern.required:
                    error_msg = f"Required field {pattern.name} not found"
                    self.errors.append(error_msg)
                    if self.strict_mode:
                        raise ValidationError(error_msg)
                else:
                    self.warnings.append(f"Optional field {pattern.name} not found")
                
                return None
                
        except Exception as e:
            error_msg = f"Error extracting field {pattern.name}: {str(e)}"
            self.errors.append(error_msg)
            if pattern.required and self.strict_mode:
                raise ParsingError(error_msg, document_type=self.__class__.__name__)
            return None
    
    def _extract_with_pattern(self, pattern: str, flags: int) -> Optional[str]:
        """
        Extract text using regex pattern
        
        Args:
            pattern: Regex pattern
            flags: Regex flags
            
        Returns:
            Extracted text or None
        """
        try:
            matches = re.findall(pattern, self.processed_text, flags=flags)
            if matches:
                return matches[0].strip()
            return None
        except Exception as e:
            logger.error(f"Pattern extraction failed: {str(e)}")
            return None
    
    def _validate_field(self, value: str, validator: str) -> bool:
        """
        Validate field value
        
        Args:
            value: Field value to validate
            validator: Validator type
            
        Returns:
            True if valid, False otherwise
        """
        try:
            if validator == "phone":
                # Basic phone validation
                return bool(re.match(r'^[\d\-\(\)\s\+]+$', value))
            elif validator == "email":
                # Basic email validation
                return bool(re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', value))
            elif validator == "date":
                # Basic date validation
                return bool(re.match(r'^\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4}$', value))
            elif validator == "name":
                # Basic name validation
                return len(value.strip()) >= 2 and bool(re.match(r'^[a-zA-Z\s\-\.\']+$', value))
            elif validator == "address":
                # Basic address validation
                return len(value.strip()) >= 5
            else:
                return True
                
        except Exception as e:
            logger.error(f"Field validation failed: {str(e)}")
            return False
    
    def _format_field(self, value: str, formatter: str) -> str:
        """
        Format field value
        
        Args:
            value: Field value to format
            formatter: Formatter type
            
        Returns:
            Formatted value
        """
        try:
            if formatter == "phone":
                # Format phone number
                digits = re.sub(r'\D', '', value)
                if len(digits) == 10:
                    return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
                elif len(digits) == 11 and digits[0] == '1':
                    return f"+1 ({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
                return value
            elif formatter == "date":
                # Standardize date format
                return re.sub(r'(\d{1,2})[\/\-\.](\d{1,2})[\/\-\.](\d{2,4})', r'\1/\2/\3', value)
            elif formatter == "uppercase":
                return value.upper()
            elif formatter == "lowercase":
                return value.lower()
            elif formatter == "title":
                return value.title()
            else:
                return value
                
        except Exception as e:
            logger.error(f"Field formatting failed: {str(e)}")
            return value
    
    def get_parse_result(self) -> ParseResult:
        """
        Get comprehensive parse result
        
        Returns:
            ParseResult object with status, data, and metadata
        """
        # Calculate confidence based on successful extractions
        total_fields = len(self.get_field_patterns())
        extracted_fields = len([v for v in self.fields.values() if v is not None])
        confidence = extracted_fields / total_fields if total_fields > 0 else 0.0
        
        # Determine status
        if confidence >= 0.9:
            status = ParserStatus.SUCCESS
        elif confidence >= 0.5:
            status = ParserStatus.PARTIAL_SUCCESS
        else:
            status = ParserStatus.FAILED
        
        # Add metadata
        self.metadata.update({
            'parser_type': self.__class__.__name__,
            'text_length': len(self.text),
            'processed_text_length': len(self.processed_text),
            'total_fields': total_fields,
            'extracted_fields': extracted_fields,
            'confidence': confidence,
            'strict_mode': self.strict_mode
        })
        
        return ParseResult(
            status=status,
            data=self.fields,
            confidence=confidence,
            errors=self.errors,
            warnings=self.warnings,
            metadata=self.metadata
        )
    
    def export_to_json(self) -> str:
        """
        Export parse result to JSON
        
        Returns:
            JSON string representation of parse result
        """
        result = self.get_parse_result()
        return json.dumps({
            'status': result.status.value,
            'data': result.data,
            'confidence': result.confidence,
            'errors': result.errors,
            'warnings': result.warnings,
            'metadata': result.metadata
        }, indent=2)
    
    def validate_required_fields(self) -> bool:
        """
        Validate that all required fields are present
        
        Returns:
            True if all required fields are present
        """
        patterns = self.get_field_patterns()
        required_patterns = [p for p in patterns if p.required]
        
        for pattern in required_patterns:
            if pattern.name not in self.fields or self.fields[pattern.name] is None:
                return False
        
        return True
    
    def get_missing_fields(self) -> List[str]:
        """
        Get list of missing required fields
        
        Returns:
            List of missing field names
        """
        patterns = self.get_field_patterns()
        required_patterns = [p for p in patterns if p.required]
        
        missing = []
        for pattern in required_patterns:
            if pattern.name not in self.fields or self.fields[pattern.name] is None:
                missing.append(pattern.name)
        
        return missing
    
    def add_custom_pattern(self, pattern: FieldPattern) -> None:
        """
        Add custom field pattern
        
        Args:
            pattern: Custom field pattern
        """
        # This method can be overridden by subclasses to add custom patterns
        pass
    
    def set_text(self, text: str) -> None:
        """
        Update text and reprocess
        
        Args:
            text: New text to process
        """
        self.text = text
        self.processed_text = self._preprocess_text(text)
        self.fields = {}
        self.errors = []
        self.warnings = []
        self.metadata = {}