from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = 'Fix schema mismatch by adding missing columns directly'

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            self.stdout.write('Fixing schema mismatch...')
            
            # Fix BrokerPlanSubscription
            self.stdout.write('Fixing BrokerPlanSubscription...')
            fields_broker = [
                ('auctions_premium_used', 'INTEGER DEFAULT 0'),
                ('auctions_regular_used', 'INTEGER DEFAULT 0'),
                ('hotels_used', 'INTEGER DEFAULT 0'),
                ('jobs_used', 'INTEGER DEFAULT 0'),
                ('properties_premium_used', 'INTEGER DEFAULT 0'),
                ('properties_regular_used', 'INTEGER DEFAULT 0'),
                ('resorts_used', 'INTEGER DEFAULT 0'),
                ('services_used', 'INTEGER DEFAULT 0'),
            ]
            
            for field_name, field_type in fields_broker:
                self.add_column_if_missing(cursor, 'properties_brokerplansubscription', field_name, field_type)
            
            # Fix AdvancedSubscriptionPlan
            self.stdout.write('Fixing AdvancedSubscriptionPlan...')
            fields_advanced = [
                ('max_auctions_premium', 'INTEGER DEFAULT 0'),
                ('max_auctions_regular', 'INTEGER DEFAULT 0'),
                ('max_hotels', 'INTEGER DEFAULT 0'),
                ('max_jobs', 'INTEGER DEFAULT 0'),
                ('max_properties_premium', 'INTEGER DEFAULT 0'),
                ('max_properties_regular', 'INTEGER DEFAULT 0'),
                ('max_resorts', 'INTEGER DEFAULT 0'),
                ('max_services', 'INTEGER DEFAULT 0'),
            ]
            
            for field_name, field_type in fields_advanced:
                self.add_column_if_missing(cursor, 'properties_advancedsubscriptionplan', field_name, field_type)
            
            # Fix Job
            self.stdout.write('Fixing Job...')
            fields_job = [
                ('application_deadline', 'DATE NULL'),
                ('application_method', 'VARCHAR(50) NULL'),
            ]
            
            for field_name, field_type in fields_job:
                self.add_column_if_missing(cursor, 'properties_job', field_name, field_type)
            
            # Fix ServiceProvider
            self.stdout.write('Fixing ServiceProvider...')
            fields_serviceprovider = [
                ('phone_secondary', 'VARCHAR(20) NULL'),
                ('instagram_url', 'VARCHAR(255) NULL'),
                ('facebook_url', 'VARCHAR(255) NULL'),
                ('portfolio_url', 'VARCHAR(255) NULL'),
                ('website_url', 'VARCHAR(255) NULL'),
                ('tiktok_url', 'VARCHAR(255) NULL'),
                ('google_maps_url', 'VARCHAR(255) NULL'),
                ('monday_hours', 'VARCHAR(100) NULL'),
                ('tuesday_hours', 'VARCHAR(100) NULL'),
                ('wednesday_hours', 'VARCHAR(100) NULL'),
                ('thursday_hours', 'VARCHAR(100) NULL'),
                ('friday_hours', 'VARCHAR(100) NULL'),
                ('saturday_hours', 'VARCHAR(100) NULL'),
                ('sunday_hours', 'VARCHAR(100) NULL'),
                ('company_description', 'TEXT NULL'),
                ('emergency_service', 'BOOLEAN DEFAULT FALSE'),
            ]
            
            for field_name, field_type in fields_serviceprovider:
                self.add_column_if_missing(cursor, 'properties_serviceprovider', field_name, field_type)
            
            self.stdout.write(self.style.SUCCESS('Schema mismatch fixed successfully!'))
    
    def add_column_if_missing(self, cursor, table_name, column_name, column_type):
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.columns
                WHERE table_name = %s
                AND column_name = %s
            );
        """, [table_name, column_name])
        
        exists = cursor.fetchone()[0]
        
        if not exists:
            self.stdout.write(f'  Adding {table_name}.{column_name}...')
            cursor.execute(f"""
                ALTER TABLE {table_name}
                ADD COLUMN {column_name} {column_type};
            """)
            self.stdout.write(f'  ✓ Added {table_name}.{column_name}')
        else:
            self.stdout.write(f'  ✓ {table_name}.{column_name} already exists')
