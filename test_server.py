"""
Simple test server to verify Django environment
"""
import sys
from django.conf import settings
from django.core.management import execute_from_command_line

if __name__ == '__main__':
    settings.configure(
        DEBUG=True,
        SECRET_KEY='test',
        INSTALLED_APPS=[
            'django.contrib.contenttypes',
            'django.contrib.auth',
        ],
    )
    print("Django configured successfully!")
    print("Python version:", sys.version)
