#!/usr/bin/env python
"""
Script to help diagnose and fix database synchronization issues
"""
import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.db import connection
from django.core.management import call_command
from django.conf import settings

print("=" * 60)
print("DATABASE DIAGNOSTIC REPORT")
print("=" * 60)

# Check current database engine
db_engine = settings.DATABASES['default']['ENGINE']
print(f"\nCurrent Database Engine: {db_engine}")

if 'postgresql' in db_engine:
    print("You are using PostgreSQL")
    print("\nThis means you're connected to a production/postgreSQL database")
    print("The error suggests the migrations haven't been applied to this database.")
elif 'sqlite' in db_engine:
    print("You are using SQLite (local development)")
    print("\nYour local SQLite database has the broker table.")
    print("The PostgreSQL error suggests you're accessing a different environment.")

print("\n" + "=" * 60)
print("RECOMMENDED ACTIONS")
print("=" * 60)

if 'postgresql' in db_engine:
    print("\nFor PostgreSQL database:")
    print("1. Run: python manage.py migrate")
    print("   This will apply all pending migrations to the PostgreSQL database")
    print("2. If that fails, try: python manage.py migrate --fake-initial")
    print("3. Check if the database is empty: python manage.py showmigrations")
else:
    print("\nFor local development (SQLite):")
    print("1. Your local database is fine")
    print("2. If you're seeing PostgreSQL errors, you might be:")
    print("   - Accessing a Railway/deployment environment")
    print("   - Have DATABASE_URL set in environment variables")
    print("3. Check your .env file or Railway environment variables")

print("\n" + "=" * 60)
print("CURRENT MIGRATION STATUS")
print("=" * 60)

try:
    call_command('showmigrations', '--plan', verbosity=0)
except Exception as e:
    print(f"Error checking migrations: {e}")

print("\n" + "=" * 60)
print("ENVIRONMENT CHECK")
print("=" * 60)

print(f"DATABASE_URL set: {'Yes' if os.getenv('DATABASE_URL') else 'No'}")
print(f"RAILWAY_POSTGRES_DATABASE_URL set: {'Yes' if os.getenv('RAILWAY_POSTGRES_DATABASE_URL') else 'No'}")
print(f"DEBUG mode: {settings.DEBUG}")

if os.getenv('DATABASE_URL') or os.getenv('RAILWAY_POSTGRES_DATABASE_URL'):
    print("\nWARNING: You have PostgreSQL database URLs configured!")
    print("This is causing the application to use PostgreSQL instead of SQLite.")
    print("To use local SQLite, unset these environment variables or create a .env file.")
