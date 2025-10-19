"""
Configuration Management Module

This module handles all configuration settings for the Medical Data Extraction application.
It supports environment-specific configurations and provides a centralized way to manage settings.
"""

import os
import logging
from typing import List, Optional
from pydantic import validator
from pydantic_settings import BaseSettings
from functools import lru_cache


class DatabaseSettings(BaseSettings):
    """Database configuration settings"""
    host: str = "localhost"
    port: int = 3306
    name: str = "medextract"
    user: str = "root"
    password: str = "root"
    charset: str = "utf8mb4"
    
    class Config:
        env_prefix = "DB_"
    
    @property
    def connection_string(self) -> str:
        """Generate MySQL connection string"""
        return f"mysql://{self.user}:{self.password}@{self.host}:{self.port}/{self.name}?charset={self.charset}"


class OCRSettings(BaseSettings):
    """OCR configuration settings"""
    tesseract_path: str = "C:/Program Files/Tesseract-OCR/tesseract.exe"
    poppler_path: str = "C:/poppler-24.02.0/Library/bin"
    language: str = "eng"
    
    class Config:
        env_prefix = "TESSERACT_"
    
    # @validator('tesseract_path', 'poppler_path')
    # def validate_paths(cls, v):
    #     """Validate that paths exist"""
    #     if not os.path.exists(v):
    #         raise ValueError(f"Path does not exist: {v}")
    #     return v


class APISettings(BaseSettings):
    """API configuration settings"""
    host: str = "127.0.0.1"
    port: int = 8000
    secret_key: str = "your_secret_key_here"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    class Config:
        env_prefix = "API_"


class FileUploadSettings(BaseSettings):
    """File upload configuration settings"""
    max_file_size: int = 10485760  # 10MB in bytes
    upload_dir: str = "backend/uploads"
    allowed_extensions: List[str] = ["pdf"]
    
    class Config:
        env_prefix = "UPLOAD_"
    
    @validator('upload_dir')
    def create_upload_dir(cls, v):
        """Create upload directory if it doesn't exist"""
        os.makedirs(v, exist_ok=True)
        return v


class LoggingSettings(BaseSettings):
    """Logging configuration settings"""
    level: str = "INFO"
    file: str = "logs/app.log"
    max_size: int = 10485760  # 10MB
    backup_count: int = 5
    
    class Config:
        env_prefix = "LOG_"
    
    @validator('level')
    def validate_log_level(cls, v):
        """Validate log level"""
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid log level: {v}. Must be one of {valid_levels}")
        return v.upper()


class SecuritySettings(BaseSettings):
    """Security configuration settings"""
    cors_origins: List[str] = ["http://localhost:8501", "http://127.0.0.1:8501"]
    rate_limit_per_minute: int = 60
    enable_auth: bool = False
    
    class Config:
        env_prefix = "SECURITY_"


class PerformanceSettings(BaseSettings):
    """Performance configuration settings"""
    workers: int = 1
    connection_pool_size: int = 5
    connection_timeout: int = 30
    
    class Config:
        env_prefix = "PERF_"


class Settings(BaseSettings):
    """Main settings class that combines all configuration sections"""
    environment: str = "development"
    debug: bool = True
    
    # Sub-settings
    database: DatabaseSettings = DatabaseSettings()
    ocr: OCRSettings = OCRSettings()
    api: APISettings = APISettings()
    file_upload: FileUploadSettings = FileUploadSettings()
    logging: LoggingSettings = LoggingSettings()
    security: SecuritySettings = SecuritySettings()
    performance: PerformanceSettings = PerformanceSettings()
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
    
    @validator('environment')
    def validate_environment(cls, v):
        """Validate environment setting"""
        valid_envs = ['development', 'staging', 'production']
        if v.lower() not in valid_envs:
            raise ValueError(f"Invalid environment: {v}. Must be one of {valid_envs}")
        return v.lower()
    
    @property
    def is_development(self) -> bool:
        """Check if running in development mode"""
        return self.environment == "development"
    
    @property
    def is_production(self) -> bool:
        """Check if running in production mode"""
        return self.environment == "production"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


def setup_logging(settings: Settings) -> None:
    """Setup logging configuration based on settings"""
    # Create logs directory if it doesn't exist
    log_dir = os.path.dirname(settings.logging.file)
    os.makedirs(log_dir, exist_ok=True)
    
    # Configure logging format
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Setup file handler with rotation
    from logging.handlers import RotatingFileHandler
    file_handler = RotatingFileHandler(
        settings.logging.file,
        maxBytes=settings.logging.max_size,
        backupCount=settings.logging.backup_count
    )
    file_handler.setFormatter(formatter)
    
    # Setup console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.logging.level))
    root_logger.addHandler(file_handler)
    
    # Only add console handler in development
    if settings.is_development:
        root_logger.addHandler(console_handler)
    
    # Suppress noisy loggers
    logging.getLogger("uvicorn").setLevel(logging.WARNING)
    logging.getLogger("fastapi").setLevel(logging.WARNING)


# Create global settings instance
settings = get_settings()