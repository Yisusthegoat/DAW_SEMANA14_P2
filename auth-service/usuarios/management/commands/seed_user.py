import os
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

class Command(BaseCommand):
    def handle(self, *args, **options):
        name, password = os.getenv('LAB_USERNAME'), os.getenv('LAB_PASSWORD')
        if not name or not password:
            raise CommandError('LAB_USERNAME y LAB_PASSWORD son obligatorios')
        user, created = get_user_model().objects.get_or_create(username=name, defaults={'is_staff': True, 'is_superuser': True})
        if created:
            user.set_password(password)
            user.save()
        self.stdout.write('Usuario de laboratorio disponible')
