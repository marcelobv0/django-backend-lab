"""Seed places clustered around a few cities for the geohashing demo."""

import random

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.geo.models import Place

# (city, lat, lng) cluster centres.
CITIES = [
    ("Madrid", 40.4168, -3.7038),
    ("Barcelona", 41.3874, 2.1686),
    ("Sevilla", 37.3891, -5.9845),
]
POI = ["Cafe", "Library", "Park", "Museum", "Market", "Station", "Plaza", "Gym"]


class Command(BaseCommand):
    help = "Seed Places scattered around several city centres."

    def add_arguments(self, parser):
        parser.add_argument("--per-city", type=int, default=20)

    @transaction.atomic
    def handle(self, *args, **options):
        rng = random.Random(7)
        Place.objects.all().delete()

        places = []
        for city, clat, clng in CITIES:
            for i in range(options["per_city"]):
                # +/- ~0.02 deg is roughly a couple of km.
                places.append(
                    Place(
                        name=f"{city} {rng.choice(POI)} {i + 1}",
                        lat=clat + rng.uniform(-0.02, 0.02),
                        lng=clng + rng.uniform(-0.02, 0.02),
                    )
                )
        # save() computes each geohash; bulk_create would skip it.
        for place in places:
            place.save()

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(places)} places across {len(CITIES)} cities.\n"
                f"Try:  /api/geo/nearby/?lat=40.4168&lng=-3.7038&radius_m=1500"
            )
        )
