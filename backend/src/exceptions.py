"""
Custom Exception Classes

This module defines custom exception classes for the Medical Data Extraction application.
These exceptions provide better error handling and debugging capabilities.
"""

import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class BaseMedicalExtractionError(Exception):
    """Base exception class for all medical extraction errors"""
    
    def __init__(self, message: str, error_code: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code or self.__class__.__name__
        self.details = details or {}
        logger.error(f"{self.error_code}: {message} - Details: {self.details}")


class OCRError(BaseMedicalExtractionError):
    """Exception raised for OCR-related errors"""
    
    def __init__(self, message: str, confidence_score: Optional[float] = None, **kwargs):
        super().__init__(message, "OCR_ERROR", **kwargs)
        self.confidence_score = confidence_score


class FileProcessingError(BaseMedicalExtractionError):
    """Exception raised for file processing errors"""
    
    def __init__(self, message: str, file_path: Optional[str] = None, file_size: Optional[int] = None, **kwargs):
        super().__init__(message, "FILE_PROCESSING_ERROR", **kwargs)
        self.file_path = file_path
        self.file_size = file_size


class ValidationError(BaseMedicalExtractionError):
    """Exception raised for data validation errors"""
    
    def __init__(self, message: str, field_name: Optional[str] = None, field_value: Optional[Any] = None, **kwargs):
        super().__init__(message, "VALIDATION_ERROR", **kwargs)
        self.field_name = field_name
        self.field_value = field_value


class DatabaseError(BaseMedicalExtractionError):
    """Exception raised for database-related errors"""
    
    def __init__(self, message: str, query: Optional[str] = None, table: Optional[str] = None, **kwargs):
        super().__init__(message, "DATABASE_ERROR", **kwargs)
        self.query = query
        self.table = table


class APIError(BaseMedicalExtractionError):
    """Exception raised for API-related errors"""
    
    def __init__(self, message: str, status_code: Optional[int] = None, endpoint: Optional[str] = None, **kwargs):
        super().__init__(message, "API_ERROR", **kwargs)
        self.status_code = status_code
        self.endpoint = endpoint


class ConfigurationError(BaseMedicalExtractionError):
    """Exception raised for configuration-related errors"""
    
    def __init__(self, message: str, config_key: Optional[str] = None, config_value: Optional[Any] = None, **kwargs):
        super().__init__(message, "CONFIG_ERROR", **kwargs)
        self.config_key = config_key
        self.config_value = config_value


class ParsingError(BaseMedicalExtractionError):
    """Exception raised for document parsing errors"""
    
    def __init__(self, message: str, document_type: Optional[str] = None, pattern: Optional[str] = None, **kwargs):
        super().__init__(message, "PARSING_ERROR", **kwargs)
        self.document_type = document_type
        self.pattern = pattern


class AuthenticationError(BaseMedicalExtractionError):
    """Exception raised for authentication errors"""
    
    def __init__(self, message: str, user_id: Optional[str] = None, **kwargs):
        super().__init__(message, "AUTH_ERROR", **kwargs)
        self.user_id = user_id


class RateLimitError(BaseMedicalExtractionError):
    """Exception raised when rate limit is exceeded"""
    
    def __init__(self, message: str, retry_after: Optional[int] = None, **kwargs):
        super().__init__(message, "RATE_LIMIT_ERROR", **kwargs)
        self.retry_after = retry_after


class SecurityError(BaseMedicalExtractionError):
    """Exception raised for security-related errors"""
    
    def __init__(self, message: str, security_violation: Optional[str] = None, **kwargs):
        super().__init__(message, "SECURITY_ERROR", **kwargs)
        self.security_violation = security_violation


# Exception handler decorator
def handle_exceptions(exception_map: Optional[Dict[type, BaseMedicalExtractionError]] = None):
    """
    Decorator for handling exceptions and converting them to custom exceptions
    
    Args:
        exception_map: Mapping of exception types to custom exceptions
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                # Check if exception should be mapped to custom exception
                if exception_map and type(e) in exception_map:
                    custom_exception = exception_map[type(e)]
                    raise custom_exception(str(e))
                
                # Check if it's already a custom exception
                if isinstance(e, BaseMedicalExtractionError):
                    raise
                
                # Convert to generic error
                raise BaseMedicalExtractionError(f"Unexpected error in {func.__name__}: {str(e)}")
        
        return wrapper
    return decorator


# Exception mapping for common errors
COMMON_EXCEPTION_MAP = {
    FileNotFoundError: FileProcessingError,
    PermissionError: FileProcessingError,
    ValueError: ValidationError,
    ConnectionError: DatabaseError,
    TimeoutError: DatabaseError,
}