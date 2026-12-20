# -*- coding: utf-8 -*-
"""
DALAL GLOBAL GYM - Create Sample Gyms Command
Create sample gyms for testing
"""

from django.core.management.base import BaseCommand
from properties.global_gym_sample_data import create_sample_gyms


class Command(BaseCommand):
    help = 'Create sample gyms for testing the global gym directory'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Creating sample gyms...'))
        
        gyms = create_sample_gyms()
        
        if gyms:
            self.stdout.write(self.style.SUCCESS(
                f'Created {len(gyms)} sample gyms successfully!'
            ))
        else:
            self.stdout.write(self.style.WARNING(
                'No gyms created. Make sure to run seed_global_gym first.'
            ))
