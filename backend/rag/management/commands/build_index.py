"""Run the indexing pipeline: python manage.py build_index"""
from django.core.management.base import BaseCommand

from rag import knowledge


class Command(BaseCommand):
    def handle(self, *args, **options):
        profiles, passages = knowledge.build()
        self.stdout.write(self.style.SUCCESS(
            f"Vector index ready: {profiles} job profiles, {passages} knowledge chunks"))
