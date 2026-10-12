"""
Video processing utilities for storage optimization
"""
import os
from django.conf import settings


def validate_video_size(video_file):
    """
    Validate video file size.

    Args:
        video_file: Django UploadedFile object

    Returns:
        Tuple (is_valid, error_message)
    """
    max_size_mb = getattr(settings, 'VIDEO_MAX_SIZE_MB', 50)
    max_size_bytes = max_size_mb * 1024 * 1024

    if video_file.size > max_size_bytes:
        return False, f'Video size exceeds maximum of {max_size_mb}MB'

    return True, None


def validate_video_duration(video_file):
    """
    Validate video duration.

    Args:
        video_file: Django UploadedFile object

    Returns:
        Tuple (is_valid, error_message)
    """
    max_duration = getattr(settings, 'VIDEO_MAX_DURATION_SECONDS', 300)

    try:
        import moviepy.editor as mp
        temp_path = f'/tmp/{video_file.name}'

        # Save temporarily
        with open(temp_path, 'wb') as f:
            f.write(video_file.read())

        # Get duration
        video = mp.VideoFileClip(temp_path)
        duration = video.duration
        video.close()

        # Clean up
        os.remove(temp_path)

        if duration > max_duration:
            return False, f'Video duration exceeds maximum of {max_duration} seconds'

        return True, None

    except ImportError:
        # moviepy not installed, skip validation
        return True, None
    except Exception as e:
        # Error processing video, skip validation
        return True, None


def compress_video(video_file):
    """
    Compress video to reduce storage space.

    Args:
        video_file: Django UploadedFile object

    Returns:
        Compressed video file object
    """
    try:
        import moviepy.editor as mp
        from django.core.files.base import ContentFile

        temp_path = f'/tmp/{video_file.name}'
        output_path = f'/tmp/compressed_{video_file.name}'

        # Save temporarily
        with open(temp_path, 'wb') as f:
            f.write(video_file.read())

        # Compress video
        video = mp.VideoFileClip(temp_path)

        # Apply compression settings
        compression_quality = getattr(settings, 'VIDEO_COMPRESSION_QUALITY', 'medium')

        if compression_quality == 'low':
            # Low quality - smaller size
            video.write_videofile(
                output_path,
                codec='libx264',
                bitrate='500k',
                audio_codec='aac',
                audio_bitrate='64k'
            )
        elif compression_quality == 'high':
            # High quality - larger size
            video.write_videofile(
                output_path,
                codec='libx264',
                bitrate='2000k',
                audio_codec='aac',
                audio_bitrate='128k'
            )
        else:
            # Medium quality - balanced
            video.write_videofile(
                output_path,
                codec='libx264',
                bitrate='1000k',
                audio_codec='aac',
                audio_bitrate='96k'
            )

        video.close()

        # Read compressed video
        with open(output_path, 'rb') as f:
            compressed_data = f.read()

        # Clean up
        os.remove(temp_path)
        os.remove(output_path)

        # Create new file-like object
        compressed_file = ContentFile(compressed_data, name=video_file.name)

        return compressed_file

    except ImportError:
        # moviepy not installed, return original
        return video_file
    except Exception as e:
        # Error compressing, return original
        return video_file


def get_video_info(video_file):
    """
    Get information about a video file.

    Args:
        video_file: Django UploadedFile object

    Returns:
        Dictionary with video info
    """
    try:
        import moviepy.editor as mp

        temp_path = f'/tmp/{video_file.name}'

        # Save temporarily
        with open(temp_path, 'wb') as f:
            f.write(video_file.read())

        # Get info
        video = mp.VideoFileClip(temp_path)
        info = {
            'duration': video.duration,
            'fps': video.fps,
            'width': video.size[0],
            'height': video.size[1],
            'size_bytes': video_file.size,
            'size_mb': round(video_file.size / (1024 * 1024), 2),
        }
        video.close()

        # Clean up
        os.remove(temp_path)

        return info

    except ImportError:
        return {
            'size_bytes': video_file.size,
            'size_mb': round(video_file.size / (1024 * 1024), 2),
        }
    except Exception as e:
        return {
            'size_bytes': video_file.size,
            'size_mb': round(video_file.size / (1024 * 1024), 2),
        }
