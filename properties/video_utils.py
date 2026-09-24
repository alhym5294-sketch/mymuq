"""
Video Processing Utilities for Dalal Platform
Handles video validation, compression, and thumbnail generation.
"""

import os
import logging

logger = logging.getLogger(__name__)


class VideoProcessor:
    """
    Video processing utility with configurable settings.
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
    def MAX_SIZE_MB(self):
        return self._get_config('VIDEO_MAX_SIZE_MB', 100)
    
    @property
    def MAX_DURATION_SECONDS(self):
        return self._get_config('VIDEO_MAX_DURATION_SECONDS', 600)
    
    @property
    def ALLOWED_FORMATS(self):
        return self._get_config('VIDEO_ALLOWED_FORMATS', ['mp4', 'webm', 'mov'])
    
    @property
    def ENABLE_COMPRESSION(self):
        return self._get_config('VIDEO_ENABLE_COMPRESSION', False)
    
    @property
    def COMPRESSION_QUALITY(self):
        return self._get_config('VIDEO_COMPRESSION_QUALITY', 'medium')
    
    @staticmethod
    def validate_video(video_file):
        """
        Validate a video file.
        
        Args:
            video_file: File object
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            # Check file size
            video_file.seek(0, 2)  # Seek to end
            file_size = video_file.tell()
            video_file.seek(0)  # Seek back to start
            
            max_size_mb = VideoProcessor._get_config('VIDEO_MAX_SIZE_MB', 100)
            max_size_bytes = max_size_mb * 1024 * 1024
            if file_size > max_size_bytes:
                return False, f"Video size exceeds {max_size_mb}MB limit"
            
            # Check file extension
            file_name = video_file.name.lower()
            allowed_formats = VideoProcessor._get_config('VIDEO_ALLOWED_FORMATS', ['mp4', 'webm', 'mov'])
            if not any(file_name.endswith(f'.{fmt}') for fmt in allowed_formats):
                return False, f"Video format not allowed. Allowed formats: {', '.join(allowed_formats)}"
            
            # Try to get video info using ffmpeg (if available)
            try:
                import subprocess
                result = subprocess.run(
                    ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', 
                     '-of', 'default=noprint_wrappers=1:nokey=1', video_file.name],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                
                if result.returncode == 0:
                    duration = float(result.stdout.strip())
                    max_duration = VideoProcessor._get_config('VIDEO_MAX_DURATION_SECONDS', 600)
                    if duration > max_duration:
                        return False, f"Video duration exceeds {max_duration} seconds limit"
                
            except (ImportError, subprocess.TimeoutExpired, FileNotFoundError):
                # FFmpeg not available, skip duration check
                logger.warning("FFmpeg not available, skipping video duration check")
            
            return True, None
            
        except Exception as e:
            return False, f"Invalid video file: {str(e)}"
    
    @staticmethod
    def get_video_info(video_file):
        """
        Get information about a video file.
        
        Args:
            video_file: File object or path
            
        Returns:
            Dictionary with video info or None if error
        """
        try:
            import subprocess
            
            result = subprocess.run(
                ['ffprobe', '-v', 'error', '-show_entries', 
                 'format=duration,size,bit_rate', 
                 '-show_entries', 'stream=width,height,codec_name',
                 '-of', 'json', video_file],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                import json
                return json.loads(result.stdout)
            
            return None
            
        except (ImportError, subprocess.TimeoutExpired, FileNotFoundError) as e:
            logger.error(f"Failed to get video info: {e}")
            return None
    
    @staticmethod
    def compress_video(input_path, output_path, quality='medium'):
        """
        Compress a video file using FFmpeg.
        
        Args:
            input_path: Input video file path
            output_path: Output video file path
            quality: Compression quality (low, medium, high)
            
        Returns:
            Tuple of (success, output_path or error_message)
        """
        try:
            import subprocess
            
            # Quality settings
            quality_settings = {
                'low': '-crf 28 -preset veryfast',
                'medium': '-crf 23 -preset medium',
                'high': '-crf 18 -preset slow',
            }
            
            crf_setting = quality_settings.get(quality, quality_settings['medium'])
            
            # Compress video
            command = [
                'ffmpeg', '-i', input_path,
                *crf_setting.split(),
                '-c:a', 'aac',
                '-b:a', '128k',
                '-movflags', '+faststart',
                '-y',  # Overwrite output file
                output_path
            ]
            
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=300  # 5 minutes timeout
            )
            
            if result.returncode == 0:
                return True, output_path
            else:
                return False, result.stderr
                
        except (ImportError, subprocess.TimeoutExpired, FileNotFoundError) as e:
            return False, f"Video compression failed: {str(e)}"
    
    @staticmethod
    def generate_thumbnail(video_file, output_path, timestamp='00:00:01'):
        """
        Generate a thumbnail from a video.
        
        Args:
            video_file: Video file object or path
            output_path: Output thumbnail path
            timestamp: Timestamp to capture thumbnail from
            
        Returns:
            Tuple of (success, output_path or error_message)
        """
        try:
            import subprocess
            
            command = [
                'ffmpeg', '-i', video_file,
                '-ss', timestamp,
                '-vframes', '1',
                '-vf', 'scale=320:-1',
                '-y',
                output_path
            ]
            
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                return True, output_path
            else:
                return False, result.stderr
                
        except (ImportError, subprocess.TimeoutExpired, FileNotFoundError) as e:
            return False, f"Thumbnail generation failed: {str(e)}"


def validate_and_process_video(video_file, path, compress=False, create_thumb=False):
    """
    Validate and optionally process a video file.
    
    Args:
        video_file: File object
        path: Destination path
        compress: Whether to compress the video
        create_thumb: Whether to create a thumbnail
        
    Returns:
        Tuple of (success, processed_path, thumbnail_path or None, error_message)
    """
    # Validate video
    is_valid, error = VideoProcessor.validate_video(video_file)
    if not is_valid:
        return False, None, None, error
    
    # Save video
    from django.core.files.storage import default_storage
    saved_path = default_storage.save(path, video_file)
    
    # Compress if requested
    processed_path = saved_path
    if compress and VideoProcessor._get_config('VIDEO_ENABLE_COMPRESSION', False):
        # Note: This requires saving to a temporary file first
        # For now, skip compression in this simplified version
        logger.info("Video compression requested but not implemented in save flow")
    
    # Create thumbnail if requested
    thumbnail_path = None
    if create_thumb:
        # Note: This requires saving to a temporary file first
        # For now, skip thumbnail in this simplified version
        logger.info("Thumbnail generation requested but not implemented in save flow")
    
    return True, processed_path, thumbnail_path, None
