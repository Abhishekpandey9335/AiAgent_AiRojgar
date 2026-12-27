"""Load REAL jobs from a CSV (replaces the demo data): python manage.py import_jobs jobs.csv
Header: title,company,city,type,min_exp,max_exp,salary,skills,description,apply_url,posted"""
import csv

from django.core.management.base import BaseCommand, CommandError

from jobs import db


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("path")

    def handle(self, *args, path, **options):
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            missing = set(db.COLUMNS) - set(reader.fieldnames or [])
            if missing:
                raise CommandError(f"Missing columns: {', '.join(sorted(missing))}")
            rows = []
            for row in reader:
                if not row["apply_url"].startswith(("http://", "https://")):
                    continue
                row["min_exp"], row["max_exp"] = int(row["min_exp"] or 0), int(row["max_exp"] or 0)
                rows.append(tuple(row[c] for c in db.COLUMNS))
        self.stdout.write(f"{db.rebuild(rows)} jobs imported")
