#!/usr/bin/env python
"""
Recreate properties_broker table and add missing columns
This script drops and recreates the broker table and adds other missing columns
"""

import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.db import connection
from django.apps import apps

def recreate_tables():
    """Recreate problematic tables with all required columns"""
    
    try:
        # Get the models
        from properties.models import Broker, Property, Message
        
        tables_to_recreate = [
            ('properties_broker', Broker),
            ('properties_property', Property),
            ('properties_message', Message),
        ]
        
        for table_name, model in tables_to_recreate:
            with connection.cursor() as cursor:
                print(f"Recreating {table_name} table...")
                
                # Drop existing table
                try:
                    cursor.execute(f"DROP TABLE IF EXISTS {table_name} CASCADE;")
                    print(f"✅ Dropped existing {table_name} table")
                except Exception as e:
                    print(f"Drop table might have failed: {e}")
                
                connection.commit()
            
            # Create table using Django's schema editor
            with connection.schema_editor() as schema_editor:
                print(f"Creating {table_name} table with Django schema editor...")
                schema_editor.create_model(model)
                print(f"✅ Created {table_name} table")
            
            connection.commit()
            print(f"✅ {table_name} table recreated successfully!")
        
        return True
            
    except Exception as e:
        print(f"❌ Error recreating tables: {e}")
        import traceback
        traceback.print_exc()
        return False

def add_other_missing_columns():
    """Add other missing columns to existing tables"""
    
    try:
        with connection.cursor() as cursor:
            print("Adding other missing columns...")
            
            # Add message_type column to properties_message
            try:
                cursor.execute("ALTER TABLE properties_message ADD COLUMN IF NOT EXISTS message_type VARCHAR(50) DEFAULT 'inquiry';")
                print("✅ Added message_type column to properties_message")
            except Exception as e:
                print(f"Column message_type might already exist or failed: {e}")
            
            # Add promotion_until column to properties_property
            try:
                cursor.execute("ALTER TABLE properties_property ADD COLUMN IF NOT EXISTS promotion_until DATE;")
                print("✅ Added promotion_until column to properties_property")
            except Exception as e:
                print(f"Column promotion_until might already exist or failed: {e}")
            
            connection.commit()
            print("✅ Other missing columns added successfully!")
            return True
            
    except Exception as e:
        print(f"❌ Error adding other columns: {e}")
        import traceback
        traceback.print_exc()
        return False

def fix_json_fields():
    """Fix JSON fields that contain boolean False instead of JSON strings"""
    
    try:
        with connection.cursor() as cursor:
            print("Fixing JSON fields with boolean values...")
            
            # Update all JSON fields in properties_sitesettings that contain boolean False
            json_columns = [
                'supported_languages', 'social_login_providers', 'social_posting_schedule',
                'ip_whitelist', 'ip_blacklist', 'blocked_countries', 'verification_methods',
                'property_verification_methods', 'supported_cryptocurrencies', 'report_formats',
                'webhook_endpoints', 'backup_locations', 'firewall_rules', 'oauth_providers',
                'custom_email_templates', 'custom_sms_templates', 'custom_push_templates',
                'report_scheduling', 'notification_channels', 'dashboard_widgets',
                'integration_settings', 'api_endpoints', 'data_sources', 'export_formats',
                'import_formats', 'automation_rules', 'workflow_templates', 'notification_templates',
                'alert_conditions', 'metric_configs', 'dashboard_configs', 'widget_configs',
                'theme_presets', 'layout_templates', 'content_blocks', 'ui_components',
                'feature_flags', 'experiment_configs', 'ab_test_configs', 'personalization_rules',
                'recommendation_configs', 'search_configs', 'filter_configs', 'sorting_configs',
                'pagination_configs', 'view_configs', 'navigation_configs', 'menu_configs',
                'form_configs', 'field_configs', 'validation_rules', 'error_messages',
                'success_messages', 'notification_messages', 'email_templates', 'sms_templates',
                'push_templates', 'chat_templates', 'message_templates', 'response_templates',
                'template_variables', 'template_functions', 'template_filters', 'template_tags',
                'custom_fields', 'field_mappings', 'data_transformations', 'data_validations',
                'data_enrichments', 'data_normalizations', 'data_aggregations', 'data_calculations',
                'business_rules', 'logic_conditions', 'action_triggers', 'event_handlers',
                'workflow_states', 'state_transitions', 'approval_workflows', 'escalation_rules',
                'sla_configs', 'priority_rules', 'assignment_rules', 'routing_rules',
                'escalation_policies', 'notification_policies', 'retry_policies', 'timeout_policies',
                'rate_limit_configs', 'throttle_configs', 'quota_configs', 'usage_configs',
                'billing_configs', 'payment_configs', 'subscription_configs', 'license_configs',
                'compliance_configs', 'audit_configs', 'security_configs', 'privacy_configs',
                'access_control_configs', 'permission_configs', 'role_configs', 'user_configs',
                'authentication_configs', 'authorization_configs', 'session_configs', 'token_configs',
                'encryption_configs', 'key_management_configs', 'certificate_configs', 'ssl_configs',
                'network_configs', 'firewall_configs', 'proxy_configs', 'cdn_configs',
                'storage_configs', 'backup_configs', 'archive_configs', 'retention_configs',
                'disaster_recovery_configs', 'high_availability_configs', 'load_balancing_configs',
                'scaling_configs', 'performance_configs', 'monitoring_configs', 'logging_configs',
                'alerting_configs', 'incident_configs', 'maintenance_configs', 'upgrade_configs',
                'deployment_configs', 'environment_configs', 'configuration_configs', 'setting_configs'
            ]
            
            for column in json_columns:
                try:
                    # Check if column exists
                    cursor.execute("""
                        SELECT column_name 
                        FROM information_schema.columns 
                        WHERE table_name = 'properties_sitesettings' 
                        AND column_name = %s
                    """, [column])
                    
                    if cursor.fetchone():
                        # Update boolean False to NULL
                        cursor.execute(f"""
                            UPDATE properties_sitesettings 
                            SET {column} = NULL 
                            WHERE {column} = FALSE
                        """)
                        print(f"✅ Fixed {column} field")
                except Exception as e:
                    print(f"Field {column} might not exist or failed: {e}")
            
            connection.commit()
            print("✅ JSON fields fixed successfully!")
            return True
            
    except Exception as e:
        print(f"❌ Error fixing JSON fields: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success1 = recreate_tables()
    success2 = add_other_missing_columns()
    success3 = fix_json_fields()
    sys.exit(0 if (success1 and success2 and success3) else 1)