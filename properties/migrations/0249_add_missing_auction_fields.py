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
    ]
