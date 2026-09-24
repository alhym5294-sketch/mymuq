"""Apply migrations with safety checks for production deployments.

This command allows migrations to run safely on existing databases by:
1. Allowing all migrations on empty databases (first deployment)
2. Checking for truly destructive operations on existing databases
3. Allowing safe data migrations (RunPython/RunSQL that don't delete data)
4. WARNING: RunSQL and RunPython are analyzed for destructive content

To bypass this check for a specific deployment (e.g., planned data cleanup),
set environment variable: ALLOW_DESTRUCTIVE_MIGRATIONS=true
"""

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connections
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.operations import DeleteModel, RemoveField, RunSQL, RunPython
import os
import re


class Command(BaseCommand):
    help = 'Run migrations with safety checks for production deployments.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force migrations even if destructive operations are detected',
        )

    def handle(self, *args, **options):
        executor = MigrationExecutor(connections['default'])
        plan = executor.migration_plan(executor.loader.graph.leaf_nodes())

        # Allow forced migrations via command line or environment variable
        force_migrations = (
            options.get('force', False) or
            os.getenv('ALLOW_DESTRUCTIVE_MIGRATIONS', 'false').lower() == 'true'
        )

        # On a brand-new database, allow all migrations without checks
        if not executor.loader.applied_migrations:
            self.stdout.write(
                self.style.SUCCESS('✓ Empty database detected - running all migrations')
            )
            call_command('migrate', interactive=False, verbosity=options.get('verbosity', 1))
            return

        # For existing databases, check for truly destructive operations
        # Now includes RunSQL and RunPython analysis
        destructive = []
        for migration, backwards in plan:
            if backwards:
                destructive.append(f'{migration.app_label}.{migration.name} (reverse migration)')
                continue
            
            for operation in migration.operations:
                # Block truly destructive schema operations
                if isinstance(operation, DeleteModel):
                    destructive.append(
                        f'{migration.app_label}.{migration.name}: DeleteModel({operation.name})'
                    )
                elif isinstance(operation, RemoveField):
                    destructive.append(
                        f'{migration.app_label}.{migration.name}: RemoveField({operation.model_name}.{operation.name})'
                    )
                # NEW: Analyze RunSQL for destructive content
                elif isinstance(operation, RunSQL):
                    sql = operation.sql.lower()
                    if any(keyword in sql for keyword in ['drop table', 'truncate', 'delete from', 'alter table']):
                        destructive.append(
                            f'{migration.app_label}.{migration.name}: RunSQL (contains: DROP/TRUNCATE/DELETE/ALTER)'
                        )
                # NEW: Analyze RunPython for potential destructiveness
                elif isinstance(operation, RunPython):
                    # RunPython can execute arbitrary code - flag as potentially destructive
                    destructive.append(
                        f'{migration.app_label}.{migration.name}: RunPython (arbitrary code execution)'
                    )

        if destructive and not force_migrations:
            error_msg = (
                '\n⚠️  WARNING: Potentially destructive migrations detected:\n\n' +
                '\n'.join(f'  • {item}' for item in destructive) +
                '\n\nThese operations may result in data loss. To proceed:\n' +
                '  1. Review the migrations carefully\n' +
                '  2. Backup your database\n' +
                '  3. Run with --force flag or set ALLOW_DESTRUCTIVE_MIGRATIONS=true\n'
            )
            raise CommandError(error_msg)

        if destructive and force_migrations:
            self.stdout.write(
                self.style.WARNING(
                    f'⚠️  Running {len(destructive)} destructive migration(s) with --force enabled'
                )
            )

        call_command('migrate', interactive=False, verbosity=options.get('verbosity', 1))
        self.stdout.write(self.style.SUCCESS('✓ Migrations completed successfully'))
