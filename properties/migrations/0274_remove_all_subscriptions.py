# Generated manually - Remove all subscription-related models and fields

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0273_add_subscription_usage_fields'),
    ]

    operations = [
        # AdminChat linked to SubscriptionRequest; the link must go before the
        # referenced model is deleted, otherwise every later migration fails to
        # render the app state ("lazy reference to 'properties.subscriptionrequest'").
        migrations.RemoveField(
            model_name='adminchat',
            name='subscription_request',
        ),

        # Remove subscription fields from Broker model
        migrations.RemoveField(
            model_name='broker',
            name='subscription_plan',
        ),
        migrations.RemoveField(
            model_name='broker',
            name='subscription_start_date',
        ),
        migrations.RemoveField(
            model_name='broker',
            name='subscription_end_date',
        ),
        
        # Delete PropertyDallalAssignment model
        migrations.DeleteModel(
            name='PropertyDallalAssignment',
        ),
        
        # Delete all subscription models
        migrations.DeleteModel(
            name='BrokerSubscription',
        ),
        migrations.DeleteModel(
            name='BrokerSubscriptionStats',
        ),
        migrations.DeleteModel(
            name='AdvancedSubscriptionPlan',
        ),
        migrations.DeleteModel(
            name='BrokerPlanSubscription',
        ),
        migrations.DeleteModel(
            name='SubscriptionRenewalRequest',
        ),
        migrations.DeleteModel(
            name='BuildingRequestSubscription',
        ),
        migrations.DeleteModel(
            name='AuctionSubscription',
        ),
        migrations.DeleteModel(
            name='SubscriptionPlan',
        ),
        migrations.DeleteModel(
            name='DallalSubscription',
        ),
        migrations.DeleteModel(
            name='SubscriptionRequest',
        ),
        migrations.DeleteModel(
            name='PushSubscription',
        ),
        migrations.DeleteModel(
            name='ChannelSubscription',
        ),
    ]
