from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from django.db.models import Q

from properties.models import (
    Property, HotelPage, Resort, TravelCompany, Job,
    ServiceProviderPage, AuctionAdvertisement
)


class Command(BaseCommand):
    help = 'Delete all publications older than 30 days'

    def handle(self, *args, **options):
        # Calculate 30 days ago
        thirty_days_ago = timezone.now() - timedelta(days=30)
        
        total_deleted = 0
        
        # Delete Properties older than 30 days
        try:
            properties = Property.objects.filter(
                created_at__lt=thirty_days_ago,
                status='published'
            )
            properties_count = properties.count()
            properties.delete()
            total_deleted += properties_count
            self.stdout.write(f'Deleted {properties_count} properties')
        except Exception as e:
            self.stdout.write(f'Error deleting properties: {e}')
        
        # Delete HotelPages older than 30 days
        try:
            hotels = HotelPage.objects.filter(
                created_at__lt=thirty_days_ago,
                status='published'
            )
            hotels_count = hotels.count()
            hotels.delete()
            total_deleted += hotels_count
            self.stdout.write(f'Deleted {hotels_count} hotels')
        except Exception as e:
            self.stdout.write(f'Error deleting hotels: {e}')
        
        # Delete Resorts older than 30 days
        try:
            resorts = Resort.objects.filter(
                created_at__lt=thirty_days_ago,
                status='published'
            )
            resorts_count = resorts.count()
            resorts.delete()
            total_deleted += resorts_count
            self.stdout.write(f'Deleted {resorts_count} resorts')
        except Exception as e:
            self.stdout.write(f'Error deleting resorts: {e}')
        
        # Delete TravelCompanies older than 30 days
        try:
            travel_companies = TravelCompany.objects.filter(
                created_at__lt=thirty_days_ago,
                is_active=True
            )
            travel_companies_count = travel_companies.count()
            travel_companies.delete()
            total_deleted += travel_companies_count
            self.stdout.write(f'Deleted {travel_companies_count} travel companies')
        except Exception as e:
            self.stdout.write(f'Error deleting travel companies: {e}')
        
        # Delete Jobs older than 30 days
        try:
            jobs = Job.objects.filter(
                created_at__lt=thirty_days_ago,
                status='published'
            )
            jobs_count = jobs.count()
            jobs.delete()
            total_deleted += jobs_count
            self.stdout.write(f'Deleted {jobs_count} jobs')
        except Exception as e:
            self.stdout.write(f'Error deleting jobs: {e}')
        
        # Delete ServiceProviderPages older than 30 days
        try:
            services = ServiceProviderPage.objects.filter(
                created_at__lt=thirty_days_ago,
                status='published'
            )
            services_count = services.count()
            services.delete()
            total_deleted += services_count
            self.stdout.write(f'Deleted {services_count} service providers')
        except Exception as e:
            self.stdout.write(f'Error deleting service providers: {e}')
        
        # Delete AuctionAdvertisements older than 30 days
        try:
            auctions = AuctionAdvertisement.objects.filter(
                created_at__lt=thirty_days_ago,
                status='published'
            )
            auctions_count = auctions.count()
            auctions.delete()
            total_deleted += auctions_count
            self.stdout.write(f'Deleted {auctions_count} auctions')
        except Exception as e:
            self.stdout.write(f'Error deleting auctions: {e}')
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Total deleted: {total_deleted} publications older than 30 days'
            )
        )
