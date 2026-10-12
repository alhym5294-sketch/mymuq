"""
Backup Utilities for Dalal Platform
Handles database backups with retention policies and S3 upload.
"""

import os
import sys
import logging
from datetime import datetime, timedelta

# Ensure Django is set up before importing models
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')

try:
    import django
    django.setup()
except Exception:
    # Django may not be set up during some imports
    pass

from django.conf import settings

logger = logging.getLogger(__name__)

try:
    import boto3
    BOTO3_AVAILABLE = True
except ImportError:
    BOTO3_AVAILABLE = False


class BackupManager:
    """
    Backup manager with retention policies and S3 upload support.
    """
    
    def __init__(self):
        self.backend = getattr(settings, 'BACKUP_STORAGE_BACKEND', 'local')
        self.retention_days = getattr(settings, 'BACKUP_RETENTION_DAYS', 30)
        self.retention_weekly = getattr(settings, 'BACKUP_RETENTION_WEEKLY', 4)
        self.retention_monthly = getattr(settings, 'BACKUP_RETENTION_MONTHLY', 3)
    
    def create_backup(self, database_url):
        """
        Create a database backup.
        
        Args:
            database_url: PostgreSQL connection URL
            
        Returns:
            Tuple of (success, backup_path, error_message)
        """
        try:
            import subprocess
            from pathlib import Path
            
            # Generate backup filename
            timestamp = datetime.now().strftime('%Y%m%d-%H%M%S')
            backup_filename = f'dalal-backup-{timestamp}.dump'
            
            # Local backup path
            local_path = Path('/data/backups') / backup_filename
            local_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Create backup using pg_dump
            command = [
                'pg_dump',
                '--format=custom',
                '--no-owner',
                '--no-acl',
                '--file', str(local_path),
                database_url
            ]
            
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=600  # 10 minutes timeout
            )
            
            if result.returncode != 0:
                return False, None, result.stderr
            
            # Verify backup file
            if not local_path.exists() or local_path.stat().st_size == 0:
                return False, None, "Backup file is empty or doesn't exist"
            
            # Upload to S3 if configured
            if self.backend == 's3':
                s3_path = self.upload_to_s3(local_path, backup_filename)
                if s3_path:
                    logger.info(f"Backup uploaded to S3: {s3_path}")
                    return True, s3_path, None
                else:
                    return False, None, "Failed to upload backup to S3"
            
            return True, str(local_path), None
            
        except subprocess.TimeoutExpired:
            return False, None, "Backup creation timed out"
        except Exception as e:
            logger.error(f"Backup creation failed: {e}")
            return False, None, str(e)
    
    def upload_to_s3(self, local_path, backup_filename):
        """
        Upload backup to S3.
        
        Args:
            local_path: Local backup file path
            backup_filename: Backup filename
            
        Returns:
            S3 path or None if failed
        """
        if not BOTO3_AVAILABLE:
            logger.warning("boto3 is not installed, skipping S3 upload")
            return None
            
        try:
            s3_client = boto3.client(
                's3',
                endpoint_url=getattr(settings, 'AWS_S3_ENDPOINT_URL', None),
                region_name=getattr(settings, 'AWS_S3_REGION_NAME', 'us-east-1'),
                aws_access_key_id=getattr(settings, 'AWS_ACCESS_KEY_ID', ''),
                aws_secret_access_key=getattr(settings, 'AWS_SECRET_ACCESS_KEY', ''),
            )
            
            bucket_name = getattr(settings, 'AWS_STORAGE_BUCKET_NAME', '')
            s3_key = f'backups/{backup_filename}'
            
            s3_client.upload_file(
                str(local_path),
                bucket_name,
                s3_key,
                ExtraArgs={
                    'ContentType': 'application/octet-stream',
                }
            )
            
            return f's3://{bucket_name}/{s3_key}'
            
        except Exception as e:
            logger.error(f"S3 upload failed: {e}")
            return None
    
    def apply_retention_policy(self):
        """
        Apply retention policy to old backups.
        Deletes backups older than retention periods.
        """
        try:
            from pathlib import Path
            
            backup_dir = Path('/data/backups')
            if not backup_dir.exists():
                return
            
            now = datetime.now()
            
            # Calculate cutoff dates
            daily_cutoff = now - timedelta(days=self.retention_days)
            weekly_cutoff = now - timedelta(weeks=self.retention_weekly)
            monthly_cutoff = now - timedelta(days=self.retention_monthly * 30)
            
            # List all backup files
            backup_files = list(backup_dir.glob('dalal-backup-*.dump'))
            
            deleted_count = 0
            for backup_file in backup_files:
                try:
                    # Extract date from filename
                    filename = backup_file.name
                    date_str = filename.replace('dalal-backup-', '').replace('.dump', '')
                    backup_date = datetime.strptime(date_str, '%Y%m%d-%H%M%S')
                    
                    # Check if backup should be deleted
                    if backup_date < daily_cutoff:
                        # Check if it's a weekly or monthly backup
                        is_weekly = backup_date.weekday() == 0  # Monday
                        is_monthly = backup_date.day == 1  # First of month
                        
                        if is_monthly and backup_date < monthly_cutoff:
                            backup_file.unlink()
                            deleted_count += 1
                            logger.info(f"Deleted old monthly backup: {filename}")
                        elif is_weekly and backup_date < weekly_cutoff:
                            backup_file.unlink()
                            deleted_count += 1
                            logger.info(f"Deleted old weekly backup: {filename}")
                        else:
                            backup_file.unlink()
                            deleted_count += 1
                            logger.info(f"Deleted old daily backup: {filename}")
                
                except (ValueError, IndexError) as e:
                    logger.warning(f"Could not parse backup filename {filename}: {e}")
            
            logger.info(f"Retention policy applied: {deleted_count} backups deleted")
            
        except Exception as e:
            logger.error(f"Retention policy application failed: {e}")
    
    def restore_backup(self, backup_path, database_url):
        """
        Restore a database from backup.
        
        Args:
            backup_path: Path to backup file (local or S3)
            database_url: PostgreSQL connection URL
            
        Returns:
            Tuple of (success, error_message)
        """
        try:
            import subprocess
            from pathlib import Path
            
            # If S3 path, download first
            if backup_path.startswith('s3://'):
                local_path = self.download_from_s3(backup_path)
                if not local_path:
                    return False, "Failed to download backup from S3"
            else:
                local_path = Path(backup_path)
            
            if not local_path.exists():
                return False, "Backup file doesn't exist"
            
            # Restore using pg_restore
            command = [
                'pg_restore',
                '--format=custom',
                '--no-owner',
                '--no-acl',
                '--dbname', database_url,
                str(local_path)
            ]
            
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=600
            )
            
            if result.returncode != 0:
                return False, result.stderr
            
            return True, None
            
        except subprocess.TimeoutExpired:
            return False, "Restore operation timed out"
        except Exception as e:
            logger.error(f"Backup restore failed: {e}")
            return False, str(e)
    
    def download_from_s3(self, s3_path):
        """
        Download backup from S3.
        
        Args:
            s3_path: S3 path (s3://bucket/key)
            
        Returns:
            Local path or None if failed
        """
        if not BOTO3_AVAILABLE:
            logger.warning("boto3 is not installed, cannot download from S3")
            return None
            
        try:
            from pathlib import Path
            
            # Parse S3 path
            s3_path = s3_path.replace('s3://', '')
            bucket_name, s3_key = s3_path.split('/', 1)
            
            # Local path
            local_dir = Path('/data/backups')
            local_dir.mkdir(parents=True, exist_ok=True)
            local_path = local_dir / Path(s3_key).name
            
            # Download
            s3_client = boto3.client(
                's3',
                endpoint_url=getattr(settings, 'AWS_S3_ENDPOINT_URL', None),
                region_name=getattr(settings, 'AWS_S3_REGION_NAME', 'us-east-1'),
                aws_access_key_id=getattr(settings, 'AWS_ACCESS_KEY_ID', ''),
                aws_secret_access_key=getattr(settings, 'AWS_SECRET_ACCESS_KEY', ''),
            )
            
            s3_client.download_file(bucket_name, s3_key, str(local_path))
            
            return local_path
            
        except Exception as e:
            logger.error(f"S3 download failed: {e}")
            return None


def create_scheduled_backup():
    """
    Create a scheduled backup with retention policy.
    This function can be called by a cron job or celery task.
    """
    try:
        from django.conf import settings
        
        database_url = os.getenv('DATABASE_URL')
        if not database_url:
            logger.error("DATABASE_URL not set")
            return False
        
        backup_manager = BackupManager()
        
        # Create backup
        success, backup_path, error = backup_manager.create_backup(database_url)
        if not success:
            logger.error(f"Backup creation failed: {error}")
            return False
        
        logger.info(f"Backup created successfully: {backup_path}")
        
        # Apply retention policy
        backup_manager.apply_retention_policy()
        
        return True
        
    except Exception as e:
        logger.error(f"Scheduled backup failed: {e}")
        return False
