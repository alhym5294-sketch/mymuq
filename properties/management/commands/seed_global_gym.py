# -*- coding: utf-8 -*-
"""
DALAL GLOBAL GYM - Management Command
Seed initial data for global gym directory
"""

from django.core.management.base import BaseCommand
from properties.global_gym_seeds import run_all_seeds


class Command(BaseCommand):
    help = 'Seed initial data for DALAL GLOBAL GYM'

    def handle(self, *args, **options):
        self.stdout.write('Starting DALAL GLOBAL GYM seed...')
        
        results = run_all_seeds()
        
        self.stdout.write(self.style.SUCCESS(
            f'Successfully seeded:\n'
            f'  - {results["countries"]} countries\n'
            f'  - {results["categories"]} categories\n'
            f'  - {results["cities"]} cities'
        ))
        
        self.stdout.write('\nDALAL GLOBAL GYM is ready!')
        self.stdout.write('Access the directory at: /global-gym/')
