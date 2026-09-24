"""
Image Optimization Utilities for Dalal Platform
Handles image compression, resizing, and format conversion.
"""

import io
import logging
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)


class ImageOptimizer:
    """
    Image optimization utility with configurable settings.
    """
    
    @staticmethod
    def _get_config(key, default):
        """Get configuration value from Django settings with fallback."""
        try:
            from django.conf import settings
            return getattr(settings, key, default)
        except:
            return default
    
    @property
    def MAX_WIDTH(self):
        return self._get_config('IMAGE_MAX_WIDTH', 1920)
    
    @property
    def MAX_HEIGHT(self):
        return self._get_config('IMAGE_MAX_HEIGHT', 1080)
    
    @property
    def QUALITY(self):
        return self._get_config('IMAGE_QUALITY', 85)
    
    @property
    def ENABLE_WEBP(self):
        return self._get_config('IMAGE_ENABLE_WEBP', True)
    
    @property
    def ENABLE_THUMBNAILS(self):
        return self._get_config('IMAGE_ENABLE_THUMBNAILS', True)
    
    @property
    def THUMBNAIL_SIZE(self):
        return self._get_config('IMAGE_THUMBNAIL_SIZE', (300, 300))
    
    @staticmethod
    def optimize_image(image_file, max_size=None, quality=None, convert_to_webp=None):
        """
        Optimize an image file.
        
        Args:
            image_file: File object or path
            max_size: Tuple of (max_width, max_height)
            quality: JPEG quality (1-100)
            convert_to_webp: Whether to convert to WebP format
            
        Returns:
            Optimized image as BytesIO object
        """
        try:
            # Get configuration
            if max_size is None:
                max_size = (ImageOptimizer._get_config('IMAGE_MAX_WIDTH', 1920), 
                          ImageOptimizer._get_config('IMAGE_MAX_HEIGHT', 1080))
            
            if quality is None:
                quality = ImageOptimizer._get_config('IMAGE_QUALITY', 85)
            
            if convert_to_webp is None:
                convert_to_webp = ImageOptimizer._get_config('IMAGE_ENABLE_WEBP', True)
            
            # Open image
            img = Image.open(image_file)
            
            # Convert to RGB if necessary (for JPEG/WebP)
            if img.mode in ('RGBA', 'P'):
                img = img.convert('RGB')
            
            # Apply max size
            if img.size[0] > max_size[0] or img.size[1] > max_size[1]:
                img.thumbnail(max_size, Image.LANCZOS)
                logger.info(f"Image resized from {img.size} to {img.size}")
            
            # Remove metadata (EXIF, etc.)
            img = ImageOps.exif_transpose(img)
            
            # Save optimized image
            output = io.BytesIO()
            
            if convert_to_webp:
                img.save(output, format='WEBP', quality=quality, optimize=True)
                logger.info("Image converted to WebP format")
            else:
                img.save(output, format='JPEG', quality=quality, optimize=True)
            
            output.seek(0)
            return output
            
        except Exception as e:
            logger.error(f"Image optimization failed: {e}")
            # Return original image if optimization fails
            return image_file
    
    @staticmethod
    def create_thumbnail(image_file, size=None):
        """
        Create a thumbnail of an image.
        
        Args:
            image_file: File object or path
            size: Tuple of (width, height)
            
        Returns:
            Thumbnail as BytesIO object
        """
        try:
            if not ImageOptimizer._get_config('IMAGE_ENABLE_THUMBNAILS', True):
                return None
            
            # Open image
            img = Image.open(image_file)
            
            # Apply thumbnail size
            if size is None:
                size = ImageOptimizer._get_config('IMAGE_THUMBNAIL_SIZE', (300, 300))
            
            # Create thumbnail
            img.thumbnail(size, Image.LANCZOS)
            
            # Save thumbnail
            output = io.BytesIO()
            img.save(output, format='JPEG', quality=80, optimize=True)
            
            output.seek(0)
            return output
            
        except Exception as e:
            logger.error(f"Thumbnail creation failed: {e}")
            return None
    
    @staticmethod
    def validate_image(image_file, max_size_mb=10):
        """
        Validate an image file.
        
        Args:
            image_file: File object
            max_size_mb: Maximum file size in MB
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            # Check file size
            image_file.seek(0, 2)  # Seek to end
            file_size = image_file.tell()
            image_file.seek(0)  # Seek back to start
            
            max_size_bytes = max_size_mb * 1024 * 1024
            if file_size > max_size_bytes:
                return False, f"Image size exceeds {max_size_mb}MB limit"
            
            # Try to open image
            img = Image.open(image_file)
            img.verify()
            
            # Reset file pointer
            image_file.seek(0)
            
            return True, None
            
        except Exception as e:
            return False, f"Invalid image file: {str(e)}"
    
    @staticmethod
    def get_image_dimensions(image_file):
        """
        Get the dimensions of an image.
        
        Args:
            image_file: File object or path
            
        Returns:
            Tuple of (width, height) or None if error
        """
        try:
            img = Image.open(image_file)
            return img.size
        except Exception as e:
            logger.error(f"Failed to get image dimensions: {e}")
            return None


def optimize_and_save(image_file, path, create_thumb=False):
    """
    Optimize an image and save it to the specified path.
    
    Args:
        image_file: File object
        path: Destination path
        create_thumb: Whether to create a thumbnail
        
    Returns:
        Tuple of (optimized_path, thumbnail_path or None)
    """
    # Optimize image
    optimized = ImageOptimizer.optimize_image(image_file)
    
    # Save optimized image
    from django.core.files.storage import default_storage
    optimized_path = default_storage.save(path, optimized)
    
    # Create thumbnail if requested
    thumbnail_path = None
    if create_thumb:
        thumb = ImageOptimizer.create_thumbnail(image_file)
        if thumb:
            thumb_path = path.replace('.', '_thumb.').replace('.jpeg', '.jpg')
            thumbnail_path = default_storage.save(thumb_path, thumb)
    
    return optimized_path, thumbnail_path
