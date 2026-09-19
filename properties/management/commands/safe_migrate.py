"""Apply only non-destructive migrations to an existing database."""

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connections
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.operations import DeleteModel, RemoveField, RunPython, RunSQL


class Command(BaseCommand):
    help = 'Run migrations, refusing destructive operations on an initialized database.'

    def handle(self, *args, **options):
        executor = MigrationExecutor(connections['default'])
        plan = executor.migration_plan(executor.loader.graph.leaf_nodes())

        # A brand-new service needs the complete historical migration chain.
        # Every following deployment is checked before it can modify the schema.
        if executor.loader.applied_migrations:
            destructive = []
            for migration, backwards in plan:
                if backwards:
                    destructive.append(f'{migration.app_label}.{migration.name} (reverse)')
                    continue
                for operation in migration.operations:
                    if isinstance(operation, (DeleteModel, RemoveField, RunPython, RunSQL)):
                        destructive.append(
                            f'{migration.app_label}.{migration.name}: {operation.__class__.__name__}'
                        )
            if destructive:
                raise CommandError(
                    'Refusing potentially destructive migration(s). Back up PostgreSQL and review it manually.\n  - '
                    + '\n  - '.join(destructive)
                )

        call_command('migrate', interactive=False, verbosity=options.get('verbosity', 1))
