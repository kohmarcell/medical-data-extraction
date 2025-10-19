"""
Enhanced Image Processing Utilities

This module provides advanced image preprocessing capabilities for OCR optimization.
Includes noise reduction, contrast enhancement, and adaptive thresholding techniques.
"""

import logging
import numpy as np
import cv2
from PIL import Image, ImageEnhance, ImageFilter
from typing import Tuple, Optional
from config import settings

logger = logging.getLogger(__name__)


class ImageProcessor:
    """Advanced image processing class for OCR optimization"""
    
    def __init__(self):
        self.resize_factor = 1.5
        self.block_size = 65
        self.constant = 13
        
    def preprocess_image(self, img: Image.Image) -> np.ndarray:
        """
        Enhanced image preprocessing pipeline for optimal OCR results
        
        Args:
            img: PIL Image object
            
        Returns:
            Processed image as numpy array
        """
        try:
            logger.debug("Starting image preprocessing")
            
            # Convert PIL to numpy array
            img_array = np.array(img)
            
            # Step 1: Convert to grayscale
            gray = self._convert_to_grayscale(img_array)
            
            # Step 2: Resize for better OCR
            resized = self._resize_image(gray)
            
            # Step 3: Noise reduction
            denoised = self._reduce_noise(resized)
            
            # Step 4: Contrast enhancement
            enhanced = self._enhance_contrast(denoised)
            
            # Step 5: Adaptive thresholding
            processed = self._apply_adaptive_threshold(enhanced)
            
            # Step 6: Final cleanup
            cleaned = self._final_cleanup(processed)
            
            logger.debug("Image preprocessing completed successfully")
            return cleaned
            
        except Exception as e:
            logger.error(f"Image preprocessing failed: {str(e)}")
            raise
    
    def _convert_to_grayscale(self, img_array: np.ndarray) -> np.ndarray:
        """Convert image to grayscale"""
        if len(img_array.shape) == 3:
            return cv2.cvtColor(img_array, cv2.COLOR_BGR2GRAY)
        return img_array
    
    def _resize_image(self, img: np.ndarray, factor: Optional[float] = None) -> np.ndarray:
        """Resize image for better OCR results"""
        if factor is None:
            factor = self.resize_factor
            
        height, width = img.shape[:2]
        new_height = int(height * factor)
        new_width = int(width * factor)
        
        return cv2.resize(img, (new_width, new_height), interpolation=cv2.INTER_LINEAR)
    
    def _reduce_noise(self, img: np.ndarray) -> np.ndarray:
        """Apply noise reduction techniques"""
        # Apply bilateral filter for edge-preserving denoising
        denoised = cv2.bilateralFilter(img, 9, 75, 75)
        
        # Apply median filter for salt-and-pepper noise
        denoised = cv2.medianBlur(denoised, 3)
        
        return denoised
    
    def _enhance_contrast(self, img: np.ndarray) -> np.ndarray:
        """Enhance image contrast for better OCR"""
        # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(img)
        
        return enhanced
    
    def _apply_adaptive_threshold(self, img: np.ndarray) -> np.ndarray:
        """Apply adaptive thresholding with optimized parameters"""
        return cv2.adaptiveThreshold(
            img,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            self.block_size,
            self.constant
        )
    
    def _final_cleanup(self, img: np.ndarray) -> np.ndarray:
        """Final cleanup operations"""
        # Apply morphological operations to remove small noise
        kernel = np.ones((2, 2), np.uint8)
        cleaned = cv2.morphologyEx(img, cv2.MORPH_CLOSE, kernel)
        
        return cleaned


class PILImageProcessor:
    """Alternative image processor using PIL for different enhancement techniques"""
    
    @staticmethod
    def enhance_with_pil(img: Image.Image) -> Image.Image:
        """
        Enhance image using PIL ImageEnhance
        
        Args:
            img: PIL Image object
            
        Returns:
            Enhanced PIL Image
        """
        try:
            # Convert to grayscale
            if img.mode != 'L':
                img = img.convert('L')
            
            # Enhance contrast
            enhancer = ImageEnhance.Contrast(img)
            img = enhancer.enhance(2.0)
            
            # Enhance sharpness
            enhancer = ImageEnhance.Sharpness(img)
            img = enhancer.enhance(2.0)
            
            # Apply slight blur to reduce noise
            img = img.filter(ImageFilter.UnsharpMask(radius=1, percent=120, threshold=3))
            
            return img
            
        except Exception as e:
            logger.error(f"PIL image enhancement failed: {str(e)}")
            raise


class ImageQualityAssessment:
    """Assess image quality for OCR suitability"""
    
    @staticmethod
    def assess_quality(img: np.ndarray) -> dict:
        """
        Assess image quality metrics
        
        Args:
            img: Image as numpy array
            
        Returns:
            Dictionary containing quality metrics
        """
        try:
            # Calculate sharpness using Laplacian variance
            sharpness = cv2.Laplacian(img, cv2.CV_64F).var()
            
            # Calculate contrast using standard deviation
            contrast = img.std()
            
            # Calculate brightness using mean intensity
            brightness = img.mean()
            
            # Estimate noise using median absolute deviation
            noise = np.median(np.abs(img - np.median(img)))
            
            return {
                'sharpness': sharpness,
                'contrast': contrast,
                'brightness': brightness,
                'noise': noise,
                'overall_quality': (sharpness * contrast) / (noise + 1e-6)
            }
            
        except Exception as e:
            logger.error(f"Image quality assessment failed: {str(e)}")
            return {}


def preprocess_image(img: Image.Image) -> np.ndarray:
    """
    Legacy function for backward compatibility
    
    Args:
        img: PIL Image object
        
    Returns:
        Processed image as numpy array
    """
    processor = ImageProcessor()
    return processor.preprocess_image(img)


def preprocess_image_advanced(img: Image.Image, method: str = 'opencv') -> np.ndarray:
    """
    Advanced image preprocessing with method selection
    
    Args:
        img: PIL Image object
        method: Processing method ('opencv' or 'pil')
        
    Returns:
        Processed image as numpy array
    """
    if method == 'pil':
        pil_processor = PILImageProcessor()
        enhanced_pil = pil_processor.enhance_with_pil(img)
        return np.array(enhanced_pil)
    else:
        processor = ImageProcessor()
        return processor.preprocess_image(img)


def batch_preprocess_images(images: list, method: str = 'opencv') -> list:
    """
    Preprocess multiple images in batch
    
    Args:
        images: List of PIL Image objects
        method: Processing method
        
    Returns:
        List of processed images as numpy arrays
    """
    processed_images = []
    
    for i, img in enumerate(images):
        try:
            processed = preprocess_image_advanced(img, method)
            processed_images.append(processed)
            logger.debug(f"Processed image {i+1}/{len(images)}")
        except Exception as e:
            logger.error(f"Failed to process image {i+1}: {str(e)}")
            # Add original image as fallback
            processed_images.append(np.array(img))
    
    return processed_images


def optimize_for_handwriting(img: Image.Image) -> np.ndarray:
    """
    Specialized preprocessing for handwritten text
    
    Args:
        img: PIL Image object
        
    Returns:
        Processed image optimized for handwritten text
    """
    try:
        processor = ImageProcessor()
        
        # Convert to numpy array
        img_array = np.array(img)
        
        # Convert to grayscale
        gray = processor._convert_to_grayscale(img_array)
        
        # More aggressive resize for handwriting
        resized = processor._resize_image(gray, factor=2.0)
        
        # Stronger noise reduction for handwriting
        denoised = cv2.bilateralFilter(resized, 15, 80, 80)
        denoised = cv2.medianBlur(denoised, 5)
        
        # Different thresholding for handwriting
        processed = cv2.adaptiveThreshold(
            denoised,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,  # Smaller block size for handwriting
            5    # Smaller constant for handwriting
        )
        
        return processed
        
    except Exception as e:
        logger.error(f"Handwriting optimization failed: {str(e)}")
        raise


if __name__ == "__main__":
    # Test image processing
    try:
        from PIL import Image
        
        # Create a test image
        test_img = Image.new('RGB', (100, 100), color='white')
        
        # Test basic preprocessing
        processed = preprocess_image(test_img)
        print(f"Basic preprocessing successful. Output shape: {processed.shape}")
        
        # Test advanced preprocessing
        processed_advanced = preprocess_image_advanced(test_img, method='opencv')
        print(f"Advanced preprocessing successful. Output shape: {processed_advanced.shape}")
        
        # Test quality assessment
        quality = ImageQualityAssessment.assess_quality(processed)
        print(f"Quality assessment: {quality}")
        
    except Exception as e:
        print(f"Test failed: {str(e)}")