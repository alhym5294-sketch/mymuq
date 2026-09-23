#!/usr/bin/env python
"""
Test runner script for Dalal Real Estate Platform
Runs the core test suite
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.test.utils import get_runner
from django.conf import settings


def run_tests():
    """Run the test suite"""
    TestRunner = get_runner(settings)
    # Use keepdb=True to avoid long migration setup time
    test_runner = TestRunner(verbosity=2, interactive=False, keepdb=True)
    
    # Run specific test modules
    failures = test_runner.run_tests(["properties.tests_core"])
    
    if failures:
        print(f"\n❌ Tests failed: {failures} failure(s)")
        return 1
    else:
        print(f"\n✅ All tests passed!")
        return 0


if __name__ == "__main__":
    sys.exit(run_tests())