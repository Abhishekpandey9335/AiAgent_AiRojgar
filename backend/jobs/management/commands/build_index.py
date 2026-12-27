"""Create the vector index: python manage.py build_index  (run again after changing jobs or notes)"""
from django.core.management.base import BaseCommand

from jobs import db, semantic
from jobs.rag import NOTES


class Command(BaseCommand):
    def handle(self, *args, **options):
        rows = db.query("SELECT DISTINCT title, skills FROM job")
        profiles, notes = semantic.build(rows, NOTES)
        self.stdout.write(self.style.SUCCESS(f"Vector index ready: {profiles} job profiles, {notes} notes"))
