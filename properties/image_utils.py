"""
Image compression utilities for storage optimization
"""
from PIL import Image
import io
from django.conf import settings


def compress_image(image_file, max_width=None, max_height=None, quality=None, convert_to_webp=None):
    """
    Compress an image to reduce storage space.

    Args:
        image_file: Django UploadedFile object
        max_width: Maximum width (default from settings)
        max_height: Maximum height (default from settings)
        quality: JPEG quality 1-100 (default from settings)
        convert_to_webp: Convert to WebP format (default from settings)

    Returns:
        Compressed image file object
    """
    if max_width is None:
        max_width = getattr(settings, 'IMAGE_MAX_WIDTH', 1600)
    if max_height is None:
        max_height = getattr(settings, 'IMAGE_MAX_HEIGHT', 900)
    if quality is None:
        quality = getattr(settings, 'IMAGE_QUALITY', 80)
    if convert_to_webp is None:
        convert_to_webp = getattr(settings, 'IMAGE_ENABLE_WEBP', True)

    # Open image
    img = Image.open(image_file)

    # Convert to RGB if necessary (for JPEG)
    if img.mode in ('RGBA', 'P'):
        img = img.convert('RGB')

    # Calculate new dimensions maintaining aspect ratio
    original_width, original_height = img.size
    ratio = min(max_width / original_width, max_height / original_height)

    if ratio < 1:
        new_width = int(original_width * ratio)
        new_height = int(original_height * ratio)
        img = img.resize((new_width, new_height), Image.LANCZOS)

    # Compress and save
    output = io.BytesIO()

    if convert_to_webp:
        img.save(output, format='WEBP', quality=quality, optimize=True)
        # Add .webp extension if not present
        name = image_file.name
        if not name.lower().endswith('.webp'):
            name = name.rsplit('.', 1)[0] + '.webp'
    else:
        img.save(output, format='JPEG', quality=quality, optimize=True)

    output.seek(0)

    # Create new file-like object
    from django.core.files.uploadedfile import InMemoryUploadedFile
    from django.core.files.base import ContentFile

    compressed_file = ContentFile(output.read(), name=name)

    return compressed_file


def create_thumbnail(image_file, size=None):
    """
    Create a thumbnail for an image.

    Args:
        image_file: Django UploadedFile object
        size: Tuple (width, height) (default from settings)

    Returns:
        Thumbnail image file object
    """
    if size is None:
        size = getattr(settings, 'IMAGE_THUMBNAIL_SIZE', (250, 250))

    # Open image
    img = Image.open(image_file)

    # Convert to RGB if necessary
    if img.mode in ('RGBA', 'P'):
        img = img.convert('RGB')

    # Create thumbnail
    img.thumbnail(size, Image.LANCZOS)

    # Save thumbnail
    output = io.BytesIO()
    img.save(output, format='JPEG', quality=85, optimize=True)
    output.seek(0)

    # Create new file-like object
    from django.core.files.base import ContentFile

    thumbnail_file = ContentFile(output.read(), name=f'thumb_{image_file.name}')

    return thumbnail_file


def get_image_info(image_file):
    """
    Get information about an image file.

    Args:
        image_file: Django UploadedFile object

    Returns:
        Dictionary with image info
    """
    img = Image.open(image_file)
    return {
        'width': img.width,
        'height': img.height,
        'format': img.format,
        'mode': img.mode,
        'size_bytes': image_file.size,
        'size_mb': round(image_file.size / (1024 * 1024), 2),
    }
