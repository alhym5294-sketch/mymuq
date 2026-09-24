"""
File Validation Utilities for Dalal Platform
Handles file size, format, and content validation.
"""

import os
import logging

logger = logging.getLogger(__name__)


class FileValidator:
    """
    File validation utility with configurable limits.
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
    def MAX_UPLOAD_SIZE_MB(self):
        return self._get_config('MAX_UPLOAD_SIZE_MB', 10)
    
    @property
    def MAX_IMAGE_SIZE_MB(self):
        return self._get_config('MAX_IMAGE_SIZE_MB', 10)
    
    @property
    def MAX_VIDEO_SIZE_MB(self):
        return self._get_config('MAX_VIDEO_SIZE_MB', 100)
    
    @property
    def MAX_DOCUMENT_SIZE_MB(self):
        return self._get_config('MAX_DOCUMENT_SIZE_MB', 20)
    
    @property
    def ALLOWED_IMAGE_EXTENSIONS(self):
        return self._get_config('ALLOWED_IMAGE_EXTENSIONS', 
                                      ['jpg', 'jpeg', 'png', 'gif', 'webp', 'bmp'])
    
    @property
    def ALLOWED_VIDEO_EXTENSIONS(self):
        return self._get_config('ALLOWED_VIDEO_EXTENSIONS',
                                      ['mp4', 'webm', 'mov', 'avi', 'mkv'])
    
    @property
    def ALLOWED_DOCUMENT_EXTENSIONS(self):
        return self._get_config('ALLOWED_DOCUMENT_EXTENSIONS',
                                         ['pdf', 'doc', 'docx', 'txt', 'xls', 'xlsx'])
    
    @staticmethod
    def validate_file_size(file_obj, max_size_mb=None):
        """
        Validate file size.

        Args:
            file_obj: File object
            max_size_mb: Maximum size in MB (default: MAX_UPLOAD_SIZE_MB)

        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            if max_size_mb is None:
                max_size_mb = FileValidator._get_config('MAX_UPLOAD_SIZE_MB', 10)

            # Get file size
            file_obj.seek(0, 2)  # Seek to end
            file_size = file_obj.tell()
            file_obj.seek(0)  # Seek back to start

            max_size_bytes = max_size_mb * 1024 * 1024

            if file_size > max_size_bytes:
                return False, f"File size exceeds {max_size_mb}MB limit"

            return True, None

        except Exception as e:
            return False, f"File size validation failed: {str(e)}"
    
    @staticmethod
    def validate_file_extension(file_obj, allowed_extensions=None):
        """
        Validate file extension.

        Args:
            file_obj: File object
            allowed_extensions: List of allowed extensions

        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            if allowed_extensions is None:
                allowed_extensions = FileValidator._get_config('ALLOWED_IMAGE_EXTENSIONS',
                                                          ['jpg', 'jpeg', 'png', 'gif', 'webp', 'bmp'])

            # Get file extension
            file_name = file_obj.name.lower()
            file_ext = file_name.rsplit('.', 1)[-1] if '.' in file_name else ''

            if file_ext not in allowed_extensions:
                return False, f"File extension '{file_ext}' not allowed. Allowed: {', '.join(allowed_extensions)}"

            return True, None

        except Exception as e:
            return False, f"File extension validation failed: {str(e)}"
    
    @staticmethod
    def validate_image(file_obj):
        """
        Validate an image file.

        Args:
            file_obj: File object

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Validate size
        is_valid, error = FileValidator.validate_file_size(
            file_obj,
            FileValidator._get_config('MAX_IMAGE_SIZE_MB', 10)
        )
        if not is_valid:
            return False, error

        # Validate extension
        is_valid, error = FileValidator.validate_file_extension(
            file_obj,
            FileValidator._get_config('ALLOWED_IMAGE_EXTENSIONS',
                                      ['jpg', 'jpeg', 'png', 'gif', 'webp', 'bmp'])
        )
        if not is_valid:
            return False, error

        # Validate image content
        try:
            from PIL import Image
            file_obj.seek(0)
            img = Image.open(file_obj)
            img.verify()
            file_obj.seek(0)
            return True, None
        except Exception as e:
            return False, f"Invalid image file: {str(e)}"
    
    @staticmethod
    def validate_video(file_obj):
        """
        Validate a video file.

        Args:
            file_obj: File object

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Validate size
        is_valid, error = FileValidator.validate_file_size(
            file_obj,
            FileValidator._get_config('MAX_VIDEO_SIZE_MB', 100)
        )
        if not is_valid:
            return False, error

        # Validate extension
        is_valid, error = FileValidator.validate_file_extension(
            file_obj,
            FileValidator._get_config('ALLOWED_VIDEO_EXTENSIONS',
                                      ['mp4', 'webm', 'mov', 'avi', 'mkv'])
        )
        if not is_valid:
            return False, error

        # Note: Video content validation requires FFmpeg
        # This is handled in video_utils.py

        return True, None
    
    @staticmethod
    def validate_document(file_obj):
        """
        Validate a document file.

        Args:
            file_obj: File object

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Validate size
        is_valid, error = FileValidator.validate_file_size(
            file_obj,
            FileValidator._get_config('MAX_DOCUMENT_SIZE_MB', 20)
        )
        if not is_valid:
            return False, error

        # Validate extension
        is_valid, error = FileValidator.validate_file_extension(
            file_obj,
            FileValidator._get_config('ALLOWED_DOCUMENT_EXTENSIONS',
                                         ['pdf', 'doc', 'docx', 'txt', 'xls', 'xlsx'])
        )
        if not is_valid:
            return False, error

        return True, None
    
    @staticmethod
    def sanitize_filename(filename):
        """
        Sanitize a filename to prevent path traversal.
        
        Args:
            filename: Original filename
            
        Returns:
            Sanitized filename
        """
        import re
        
        # Remove path separators
        filename = filename.replace('/', '').replace('\\', '')
        
        # Remove dangerous characters
        filename = re.sub(r'[^\w\s.-]', '', filename)
        
        # Remove leading/trailing dots and spaces
        filename = filename.strip('. ')
        
        # Limit length
        max_length = 255
        if len(filename) > max_length:
            name, ext = os.path.splitext(filename)
            filename = name[:max_length - len(ext)] + ext
        
        return filename


def validate_upload(file_obj, file_type='image'):
    """
    Validate an uploaded file based on type.

    Args:
        file_obj: File object
        file_type: Type of file ('image', 'video', 'document')

    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        if file_type == 'image':
            return FileValidator.validate_image(file_obj)
        elif file_type == 'video':
            return FileValidator.validate_video(file_obj)
        elif file_type == 'document':
            return FileValidator.validate_document(file_obj)
        else:
            return FileValidator.validate_file_size(file_obj)
    except Exception as e:
        logger.error(f"File validation failed: {e}")
        return False, f"Validation failed: {str(e)}"
