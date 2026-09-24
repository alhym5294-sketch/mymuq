"""
Storage Backends for Dalal Platform
Supports S3-compatible storage (AWS S3, Cloudflare R2, etc.)
"""

import os
from django.conf import settings
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible

try:
    import boto3
    from botocore.exceptions import ClientError
    BOTO3_AVAILABLE = True
except ImportError:
    BOTO3_AVAILABLE = False


@deconstructible
class S3Storage(Storage):
    """
    S3-compatible storage backend for media files.
    Supports AWS S3, Cloudflare R2, DigitalOcean Spaces, etc.
    """
    
    def __init__(self):
        if not BOTO3_AVAILABLE:
            raise ImportError("boto3 is not installed. Please install it with: pip install boto3")
        
        self.bucket_name = settings.AWS_STORAGE_BUCKET_NAME
        self.endpoint_url = getattr(settings, 'AWS_S3_ENDPOINT_URL', None)
        self.region_name = getattr(settings, 'AWS_S3_REGION_NAME', 'us-east-1')
        self.access_key = settings.AWS_ACCESS_KEY_ID
        self.secret_key = settings.AWS_SECRET_ACCESS_KEY
        self.custom_domain = getattr(settings, 'AWS_S3_CUSTOM_DOMAIN', None)
        
        # Initialize S3 client
        self.s3_client = boto3.client(
            's3',
            endpoint_url=self.endpoint_url,
            region_name=self.region_name,
            aws_access_key_id=self.access_key,
            aws_secret_access_key=self.secret_key,
        )
    
    def _get_object_name(self, name):
        """Get the full object name in the bucket."""
        return name
    
    def _get_url(self, name):
        """Get the URL for the object."""
        if self.custom_domain:
            return f'https://{self.custom_domain}/{name}'
        elif self.endpoint_url:
            # For R2 and other S3-compatible services
            return f'{self.endpoint_url}/{self.bucket_name}/{name}'
        else:
            # For AWS S3
            return f'https://{self.bucket_name}.s3.{self.region_name}.amazonaws.com/{name}'
    
    def _open(self, name, mode='rb'):
        """Open the file from S3."""
        try:
            response = self.s3_client.get_object(Bucket=self.bucket_name, Key=name)
            return response['Body']
        except ClientError as e:
            raise FileNotFoundError(f"File {name} not found in S3") from e
    
    def _save(self, name, content):
        """Save the file to S3."""
        # Get the object name
        object_name = self._get_object_name(name)
        
        # Upload the file
        self.s3_client.upload_fileobj(
            content,
            self.bucket_name,
            object_name,
            ExtraArgs={
                'ContentType': content.content_type if hasattr(content, 'content_type') else 'application/octet-stream',
            }
        )
        
        return object_name
    
    def delete(self, name):
        """Delete the file from S3."""
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=name)
        except ClientError:
            pass  # File may not exist
    
    def exists(self, name):
        """Check if the file exists in S3."""
        try:
            self.s3_client.head_object(Bucket=self.bucket_name, Key=name)
            return True
        except ClientError:
            return False
    
    def url(self, name):
        """Get the URL for the file."""
        return self._get_url(name)
    
    def size(self, name):
        """Get the size of the file."""
        try:
            response = self.s3_client.head_object(Bucket=self.bucket_name, Key=name)
            return response['ContentLength']
        except ClientError:
            return 0


def get_storage_backend():
    """
    Get the appropriate storage backend based on configuration.
    Falls back to local filesystem if S3 is not configured.
    """
    if all([
        getattr(settings, 'AWS_ACCESS_KEY_ID', None),
        getattr(settings, 'AWS_SECRET_ACCESS_KEY', None),
        getattr(settings, 'AWS_STORAGE_BUCKET_NAME', None),
    ]):
        return S3Storage()
    else:
        # Fallback to local filesystem
        from django.core.files.storage import FileSystemStorage
        return FileSystemStorage(location=settings.MEDIA_ROOT)
