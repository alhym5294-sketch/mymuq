# Generated migration to add missing auction-related fields
# This migration safely adds fields that were introduced in migration 0211
# but may not have been applied on Railway due to migration conflicts

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0248_auctionadvertisement_auctionlivestream_and_more'),
    ]

    operations = [
        # Add auction-related fields to BrokerPlanSubscription using SQL to avoid duplicate errors
        migrations.RunSQL(
            sql="""
                DO $$
                BEGIN
                    -- Add auctions_premium_used if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_brokerplansubscription'
                        AND column_name='auctions_premium_used'
                    ) THEN
                        ALTER TABLE properties_brokerplansubscription
                        ADD COLUMN auctions_premium_used INTEGER DEFAULT 0;
                    END IF;

                    -- Add auctions_regular_used if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_brokerplansubscription'
                        AND column_name='auctions_regular_used'
                    ) THEN
                        ALTER TABLE properties_brokerplansubscription
                        ADD COLUMN auctions_regular_used INTEGER DEFAULT 0;
                    END IF;

                    -- Add hotels_used if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_brokerplansubscription'
                        AND column_name='hotels_used'
                    ) THEN
                        ALTER TABLE properties_brokerplansubscription
                        ADD COLUMN hotels_used INTEGER DEFAULT 0;
                    END IF;

                    -- Add jobs_used if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_brokerplansubscription'
                        AND column_name='jobs_used'
                    ) THEN
                        ALTER TABLE properties_brokerplansubscription
                        ADD COLUMN jobs_used INTEGER DEFAULT 0;
                    END IF;

                    -- Add properties_premium_used if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_brokerplansubscription'
                        AND column_name='properties_premium_used'
                    ) THEN
                        ALTER TABLE properties_brokerplansubscription
                        ADD COLUMN properties_premium_used INTEGER DEFAULT 0;
                    END IF;

                    -- Add properties_regular_used if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_brokerplansubscription'
                        AND column_name='properties_regular_used'
                    ) THEN
                        ALTER TABLE properties_brokerplansubscription
                        ADD COLUMN properties_regular_used INTEGER DEFAULT 0;
                    END IF;

                    -- Add resorts_used if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_brokerplansubscription'
                        AND column_name='resorts_used'
                    ) THEN
                        ALTER TABLE properties_brokerplansubscription
                        ADD COLUMN resorts_used INTEGER DEFAULT 0;
                    END IF;

                    -- Add services_used if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_brokerplansubscription'
                        AND column_name='services_used'
                    ) THEN
                        ALTER TABLE properties_brokerplansubscription
                        ADD COLUMN services_used INTEGER DEFAULT 0;
                    END IF;
                END $$;
            """,
            reverse_sql="""
                -- Reverse migration: drop the columns if they exist
                DO $$
                BEGIN
                    ALTER TABLE properties_brokerplansubscription
                    DROP COLUMN IF EXISTS auctions_premium_used;
                    ALTER TABLE properties_brokerplansubscription
                    DROP COLUMN IF EXISTS auctions_regular_used;
                    ALTER TABLE properties_brokerplansubscription
                    DROP COLUMN IF EXISTS hotels_used;
                    ALTER TABLE properties_brokerplansubscription
                    DROP COLUMN IF EXISTS jobs_used;
                    ALTER TABLE properties_brokerplansubscription
                    DROP COLUMN IF EXISTS properties_premium_used;
                    ALTER TABLE properties_brokerplansubscription
                    DROP COLUMN IF EXISTS properties_regular_used;
                    ALTER TABLE properties_brokerplansubscription
                    DROP COLUMN IF EXISTS resorts_used;
                    ALTER TABLE properties_brokerplansubscription
                    DROP COLUMN IF EXISTS services_used;
                END $$;
            """,
        ),
        # Add auction-related fields to AdvancedSubscriptionPlan using SQL to avoid duplicate errors
        migrations.RunSQL(
            sql="""
                DO $$
                BEGIN
                    -- Add max_auctions_premium if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_advancedsubscriptionplan'
                        AND column_name='max_auctions_premium'
                    ) THEN
                        ALTER TABLE properties_advancedsubscriptionplan
                        ADD COLUMN max_auctions_premium INTEGER DEFAULT 0;
                    END IF;

                    -- Add max_auctions_regular if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_advancedsubscriptionplan'
                        AND column_name='max_auctions_regular'
                    ) THEN
                        ALTER TABLE properties_advancedsubscriptionplan
                        ADD COLUMN max_auctions_regular INTEGER DEFAULT 0;
                    END IF;

                    -- Add max_hotels if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_advancedsubscriptionplan'
                        AND column_name='max_hotels'
                    ) THEN
                        ALTER TABLE properties_advancedsubscriptionplan
                        ADD COLUMN max_hotels INTEGER DEFAULT 0;
                    END IF;

                    -- Add max_jobs if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_advancedsubscriptionplan'
                        AND column_name='max_jobs'
                    ) THEN
                        ALTER TABLE properties_advancedsubscriptionplan
                        ADD COLUMN max_jobs INTEGER DEFAULT 0;
                    END IF;

                    -- Add max_properties_premium if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_advancedsubscriptionplan'
                        AND column_name='max_properties_premium'
                    ) THEN
                        ALTER TABLE properties_advancedsubscriptionplan
                        ADD COLUMN max_properties_premium INTEGER DEFAULT 0;
                    END IF;

                    -- Add max_properties_regular if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_advancedsubscriptionplan'
                        AND column_name='max_properties_regular'
                    ) THEN
                        ALTER TABLE properties_advancedsubscriptionplan
                        ADD COLUMN max_properties_regular INTEGER DEFAULT 0;
                    END IF;

                    -- Add max_resorts if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_advancedsubscriptionplan'
                        AND column_name='max_resorts'
                    ) THEN
                        ALTER TABLE properties_advancedsubscriptionplan
                        ADD COLUMN max_resorts INTEGER DEFAULT 0;
                    END IF;

                    -- Add max_services if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_advancedsubscriptionplan'
                        AND column_name='max_services'
                    ) THEN
                        ALTER TABLE properties_advancedsubscriptionplan
                        ADD COLUMN max_services INTEGER DEFAULT 0;
                    END IF;
                END $$;
            """,
            reverse_sql="""
                -- Reverse migration: drop the columns if they exist
                DO $$
                BEGIN
                    ALTER TABLE properties_advancedsubscriptionplan
                    DROP COLUMN IF EXISTS max_auctions_premium;
                    ALTER TABLE properties_advancedsubscriptionplan
                    DROP COLUMN IF EXISTS max_auctions_regular;
                    ALTER TABLE properties_advancedsubscriptionplan
                    DROP COLUMN IF EXISTS max_hotels;
                    ALTER TABLE properties_advancedsubscriptionplan
                    DROP COLUMN IF EXISTS max_jobs;
                    ALTER TABLE properties_advancedsubscriptionplan
                    DROP COLUMN IF EXISTS max_properties_premium;
                    ALTER TABLE properties_advancedsubscriptionplan
                    DROP COLUMN IF EXISTS max_properties_regular;
                    ALTER TABLE properties_advancedsubscriptionplan
                    DROP COLUMN IF EXISTS max_resorts;
                    ALTER TABLE properties_advancedsubscriptionplan
                    DROP COLUMN IF EXISTS max_services;
                END $$;
            """,
        ),
        # Add missing Job fields
        migrations.RunSQL(
            sql="""
                DO $$
                BEGIN
                    -- Add application_deadline if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_job'
                        AND column_name='application_deadline'
                    ) THEN
                        ALTER TABLE properties_job
                        ADD COLUMN application_deadline DATE NULL;
                    END IF;

                    -- Add application_method if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_job'
                        AND column_name='application_method'
                    ) THEN
                        ALTER TABLE properties_job
                        ADD COLUMN application_method VARCHAR(50) NULL;
                    END IF;
                END $$;
            """,
            reverse_sql="""
                DO $$
                BEGIN
                    ALTER TABLE properties_job
                    DROP COLUMN IF EXISTS application_deadline;
                    ALTER TABLE properties_job
                    DROP COLUMN IF EXISTS application_method;
                END $$;
            """,
        ),
        # Add missing ServiceProvider fields
        migrations.RunSQL(
            sql="""
                DO $$
                BEGIN
                    -- Add phone_secondary if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_serviceprovider'
                        AND column_name='phone_secondary'
                    ) THEN
                        ALTER TABLE properties_serviceprovider
                        ADD COLUMN phone_secondary VARCHAR(20) NULL;
                    END IF;

                    -- Add instagram_url if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_serviceprovider'
                        AND column_name='instagram_url'
                    ) THEN
                        ALTER TABLE properties_serviceprovider
                        ADD COLUMN instagram_url VARCHAR(255) NULL;
                    END IF;

                    -- Add facebook_url if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_serviceprovider'
                        AND column_name='facebook_url'
                    ) THEN
                        ALTER TABLE properties_serviceprovider
                        ADD COLUMN facebook_url VARCHAR(255) NULL;
                    END IF;

                    -- Add portfolio_url if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_serviceprovider'
                        AND column_name='portfolio_url'
                    ) THEN
                        ALTER TABLE properties_serviceprovider
                        ADD COLUMN portfolio_url VARCHAR(255) NULL;
                    END IF;

                    -- Add website_url if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_serviceprovider'
                        AND column_name='website_url'
                    ) THEN
                        ALTER TABLE properties_serviceprovider
                        ADD COLUMN website_url VARCHAR(255) NULL;
                    END IF;

                    -- Add tiktok_url if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_serviceprovider'
                        AND column_name='tiktok_url'
                    ) THEN
                        ALTER TABLE properties_serviceprovider
                        ADD COLUMN tiktok_url VARCHAR(255) NULL;
                    END IF;

                    -- Add google_maps_url if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_serviceprovider'
                        AND column_name='google_maps_url'
                    ) THEN
                        ALTER TABLE properties_serviceprovider
                        ADD COLUMN google_maps_url VARCHAR(255) NULL;
                    END IF;

                    -- Add monday_hours if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_serviceprovider'
                        AND column_name='monday_hours'
                    ) THEN
                        ALTER TABLE properties_serviceprovider
                        ADD COLUMN monday_hours VARCHAR(100) NULL;
                    END IF;

                    -- Add tuesday_hours if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_serviceprovider'
                        AND column_name='tuesday_hours'
                    ) THEN
                        ALTER TABLE properties_serviceprovider
                        ADD COLUMN tuesday_hours VARCHAR(100) NULL;
                    END IF;

                    -- Add wednesday_hours if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_serviceprovider'
                        AND column_name='wednesday_hours'
                    ) THEN
                        ALTER TABLE properties_serviceprovider
                        ADD COLUMN wednesday_hours VARCHAR(100) NULL;
                    END IF;

                    -- Add thursday_hours if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_serviceprovider'
                        AND column_name='thursday_hours'
                    ) THEN
                        ALTER TABLE properties_serviceprovider
                        ADD COLUMN thursday_hours VARCHAR(100) NULL;
                    END IF;

                    -- Add friday_hours if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_serviceprovider'
                        AND column_name='friday_hours'
                    ) THEN
                        ALTER TABLE properties_serviceprovider
                        ADD COLUMN friday_hours VARCHAR(100) NULL;
                    END IF;

                    -- Add saturday_hours if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_serviceprovider'
                        AND column_name='saturday_hours'
                    ) THEN
                        ALTER TABLE properties_serviceprovider
                        ADD COLUMN saturday_hours VARCHAR(100) NULL;
                    END IF;

                    -- Add sunday_hours if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_serviceprovider'
                        AND column_name='sunday_hours'
                    ) THEN
                        ALTER TABLE properties_serviceprovider
                        ADD COLUMN sunday_hours VARCHAR(100) NULL;
                    END IF;

                    -- Add company_description if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_serviceprovider'
                        AND column_name='company_description'
                    ) THEN
                        ALTER TABLE properties_serviceprovider
                        ADD COLUMN company_description TEXT NULL;
                    END IF;

                    -- Add emergency_service if it doesn't exist
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name='properties_serviceprovider'
                        AND column_name='emergency_service'
                    ) THEN
                        ALTER TABLE properties_serviceprovider
                        ADD COLUMN emergency_service BOOLEAN DEFAULT FALSE;
                    END IF;
                END $$;
            """,
            reverse_sql="""
                DO $$
                BEGIN
                    ALTER TABLE properties_serviceprovider
                    DROP COLUMN IF EXISTS phone_secondary;
                    ALTER TABLE properties_serviceprovider
                    DROP COLUMN IF EXISTS instagram_url;
                    ALTER TABLE properties_serviceprovider
                    DROP COLUMN IF EXISTS facebook_url;
                    ALTER TABLE properties_serviceprovider
                    DROP COLUMN IF EXISTS portfolio_url;
                    ALTER TABLE properties_serviceprovider
                    DROP COLUMN IF EXISTS website_url;
                    ALTER TABLE properties_serviceprovider
                    DROP COLUMN IF EXISTS tiktok_url;
                    ALTER TABLE properties_serviceprovider
                    DROP COLUMN IF EXISTS google_maps_url;
                    ALTER TABLE properties_serviceprovider
                    DROP COLUMN IF EXISTS monday_hours;
                    ALTER TABLE properties_serviceprovider
                    DROP COLUMN IF EXISTS tuesday_hours;
                    ALTER TABLE properties_serviceprovider
                    DROP COLUMN IF EXISTS wednesday_hours;
                    ALTER TABLE properties_serviceprovider
                    DROP COLUMN IF EXISTS thursday_hours;
                    ALTER TABLE properties_serviceprovider
                    DROP COLUMN IF EXISTS friday_hours;
                    ALTER TABLE properties_serviceprovider
                    DROP COLUMN IF EXISTS saturday_hours;
                    ALTER TABLE properties_serviceprovider
                    DROP COLUMN IF EXISTS sunday_hours;
                    ALTER TABLE properties_serviceprovider
                    DROP COLUMN IF EXISTS company_description;
                    ALTER TABLE properties_serviceprovider
                    DROP COLUMN IF EXISTS emergency_service;
                END $$;
            """,
        ),
    ]
