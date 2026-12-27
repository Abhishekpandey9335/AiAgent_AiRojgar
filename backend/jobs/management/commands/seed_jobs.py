"""Generate SYNTHETIC demo jobs: python manage.py seed_jobs --count 100000"""
import random
from datetime import date, timedelta

from django.core.management.base import BaseCommand

from jobs import db
from jobs.catalog import CITIES, ROLES

FIRST = ["Nimbus", "Quanta", "Vertex", "Saffron", "Lotus", "Orbit", "Pixel", "Cobalt", "Banyan", "Monsoon",
         "Kestrel", "Indus", "Nova", "Cedar", "Marigold", "Summit", "Ripple", "Falcon", "Amber", "Zenith"]
SECOND = ["Labs", "Systems", "Softworks", "Analytics", "Digital", "Technologies", "Cloudworks", "Infotech"]


def make_rows(count, seed=42):
    rnd = random.Random(seed)
    companies = [f"{a} {b} (Demo)" for a in FIRST for b in SECOND]
    today = date.today()
    for i in range(1, count + 1):
        role, (core, extra) = rnd.choice(list(ROLES.items()))
        internship = rnd.random() < 0.2
        low = 0 if internship else rnd.choices([0, 1, 2, 3, 5], [35, 25, 20, 12, 8])[0]
        high = 0 if internship else low + rnd.choice([1, 2, 3])
        skills = core + rnd.sample(extra, rnd.randint(1, 3))
        if rnd.random() < 0.3:
            skills.append("DSA")
        city, company = rnd.choice(CITIES), rnd.choice(companies)
        if internship:
            title, salary = f"{role} Intern", f"Rs {rnd.randrange(8, 41, 2)},000/month"
        else:
            base = 3 + low * 2 + rnd.randint(0, 4)
            title, salary = role, f"{base}-{base + rnd.randint(1, 5)} LPA"
        description = f"{company} is hiring a {title} in {city}. You will work with {', '.join(skills)}."
        yield (title, company, city, "Internship" if internship else "Full-time", low, high, salary,
               ", ".join(skills), description, f"https://example.com/apply/{i}",
               str(today - timedelta(days=rnd.randint(0, 45))))


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("--count", type=int, default=100_000)

    def handle(self, *args, count, **options):
        total = db.rebuild(make_rows(count))
        self.stdout.write(self.style.SUCCESS(f"{total} demo jobs created"))
