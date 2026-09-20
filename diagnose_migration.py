#!/usr/bin/env python
"""
Diagnostic script to run on Railway to understand migration status
"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'moqq.settings')
django.setup()

from django.db import connection
from django.db.migrations.executor import MigrationExecutor

print("=" * 70)
print("MIGRATION DIAGNOSTIC REPORT")
print("=" * 70)

# 1. Check applied migrations
executor = MigrationExecutor(connection)
applied_migrations = executor.loader.applied_migrations

print("\n[1] Last 10 Applied Migrations:")
print("-" * 70)
properties_migrations = sorted([
    (app, name) for app, name in applied_migrations 
    if app == 'properties'
], key=lambda x: x[1])[-10:]

for app, name in properties_migrations:
    print(f"  ✓ {app}.{name}")

# 2. Check pending migrations
print("\n[2] Pending Migrations:")
print("-" * 70)
plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
if plan:
    for migration, backwards in plan:
        status = "↩️ Rollback" if backwards else "▶️ Apply"
        print(f"  {status} {migration.app_label}.{migration.name}")
else:
    print("  ✓ No pending migrations")

# 3. Check if 0248 is applied
print("\n[3] Migration 0248 Status:")
print("-" * 70)
migration_0248 = ('properties', '0248_safe_new_features_final')
if migration_0248 in applied_migrations:
    print("  ✅ 0248_safe_new_features_final is APPLIED")
else:
    print("  ⏳ 0248_safe_new_features_final is PENDING")

# 4. Check database locks
print("\n[4] PostgreSQL Active Locks:")
print("-" * 70)
with connection.cursor() as cursor:
    cursor.execute("""
        SELECT 
            pg_class.relname,
            pg_locks.mode,
            pg_locks.granted,
            pg_stat_activity.query,
            pg_stat_activity.state,
            age(now(), pg_stat_activity.query_start) as duration
        FROM pg_locks
        JOIN pg_class ON pg_locks.relation = pg_class.oid
        LEFT JOIN pg_stat_activity ON pg_locks.pid = pg_stat_activity.pid
        WHERE pg_class.relname LIKE 'properties_%'
        AND pg_stat_activity.state != 'idle'
        ORDER BY pg_stat_activity.query_start;
    """)
    locks = cursor.fetchall()
    if locks:
        for lock in locks:
            print(f"  🔒 Table: {lock[0]}")
            print(f"     Mode: {lock[1]}, Granted: {lock[2]}")
            print(f"     Query: {lock[3][:80]}...")
            print(f"     Duration: {lock[5]}")
    else:
        print("  ✓ No active locks on properties tables")

# 5. Check table existence for new models
print("\n[5] New Models Table Status:")
print("-" * 70)
new_tables = [
    'properties_hotel',
    'properties_auction',
    'properties_resort',
    'properties_budgetsearch',
    'properties_useronlinestatus',
]

with connection.cursor() as cursor:
    for table in new_tables:
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = %s
            );
        """, [table])
        exists = cursor.fetchone()[0]
        status = "✅ EXISTS" if exists else "❌ MISSING"
        print(f"  {status} {table}")

# 6. Check migration file size and operation count
print("\n[6] Migration 0248 Analysis:")
print("-" * 70)
migration_file = "properties/migrations/0248_safe_new_features_final.py"
if os.path.exists(migration_file):
    size = os.path.getsize(migration_file)
    print(f"  📄 File size: {size:,} bytes ({size/1024:.1f} KB)")
    
    with open(migration_file, 'r', encoding='utf-8') as f:
        content = f.read()
        create_count = content.count('migrations.CreateModel')
        alter_count = content.count('migrations.AlterField')
        index_count = content.count('migrations.AddIndex')
        print(f"  📊 CreateModel: {create_count}")
        print(f"  📊 AlterField: {alter_count}")
        print(f"  📊 AddIndex: {index_count}")
        print(f"  📊 Total operations: {create_count + alter_count + index_count}")
else:
    print(f"  ❌ Migration file not found")

print("\n" + "=" * 70)
print("DIAGNOSIS COMPLETE")
print("=" * 70)
