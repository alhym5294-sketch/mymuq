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
                ('accept_recent_graduates', 'BOOLEAN DEFAULT FALSE'),
                ('available_for_students', 'BOOLEAN DEFAULT FALSE'),
                ('applicant_notes', 'TEXT NULL'),
                ('additional_requirements', 'TEXT NULL'),
                ('education_specialization', 'VARCHAR(255) NULL'),
                ('required_certificates', 'TEXT NULL'),
                ('required_software', 'TEXT NULL'),
                ('driving_license_required', 'BOOLEAN DEFAULT FALSE'),
                ('driving_license_type', 'VARCHAR(50) NULL'),
                ('bonuses', 'TEXT NULL'),
                ('commission', 'TEXT NULL'),
                ('additional_benefits', 'TEXT NULL'),
                ('meals_provided', 'BOOLEAN DEFAULT FALSE'),
                ('transport_provided', 'BOOLEAN DEFAULT FALSE'),
                ('housing_provided', 'BOOLEAN DEFAULT FALSE'),
                ('paid_vacations', 'BOOLEAN DEFAULT FALSE'),
                ('training_development', 'BOOLEAN DEFAULT FALSE'),
                ('promotion_opportunity', 'BOOLEAN DEFAULT FALSE'),
                ('department', 'VARCHAR(255) NULL'),
                ('field', 'VARCHAR(255) NULL'),
                ('day_off', 'VARCHAR(50) NULL'),
                ('work_days', 'VARCHAR(100) NULL'),
                ('interview_location', 'VARCHAR(255) NULL'),
                ('interview_method', 'VARCHAR(50) NULL'),
                ('language_level', 'VARCHAR(50) NULL'),
                ('district', 'VARCHAR(255) NULL'),
                ('neighborhood', 'VARCHAR(255) NULL'),
                ('contact_whatsapp', 'VARCHAR(20) NULL'),
                ('company_type', 'VARCHAR(100) NULL'),
                ('enable_gps', 'BOOLEAN DEFAULT FALSE'),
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
                ('open_24_hours', 'BOOLEAN DEFAULT FALSE'),
                ('company_description', 'TEXT NULL'),
                ('emergency_service', 'BOOLEAN DEFAULT FALSE'),
                ('trade_name', 'VARCHAR(255) NULL'),
                ('commercial_registration', 'VARCHAR(255) NULL'),
                ('establishment_date', 'DATE NULL'),
                ('owner_name', 'VARCHAR(255) NULL'),
                ('ownership_type', 'VARCHAR(100) NULL'),
                ('team_skills', 'TEXT NULL'),
                ('services_offered', 'TEXT NULL'),
                ('additional_services', 'TEXT NULL'),
                ('completed_projects_count', 'INTEGER DEFAULT 0'),
                ('clients_count', 'INTEGER DEFAULT 0'),
                ('business_status', 'VARCHAR(50) NULL'),
                ('pricing_method', 'VARCHAR(50) NULL'),
                ('currency', 'VARCHAR(10) NULL'),
                ('negotiable', 'BOOLEAN DEFAULT FALSE'),
                ('home_service', 'BOOLEAN DEFAULT FALSE'),
                ('free_consultation', 'BOOLEAN DEFAULT FALSE'),
                ('preferred_contact', 'VARCHAR(50) NULL'),
                ('city', 'VARCHAR(255) NULL'),
                ('district', 'VARCHAR(255) NULL'),
                ('areas_served', 'TEXT NULL'),
                ('catalog_pdf', 'VARCHAR(255) NULL'),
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
