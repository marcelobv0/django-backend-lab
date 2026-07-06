"""Populate the library with deterministic demo data.

Idempotent: it clears the three tables first, then recreates a fixed dataset so
the query-count numbers in the README are reproducible.
"""

import random

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.nplusone.models import Author, Book, Review

AUTHORS = [
    "Ada Lovelace",
    "Alan Turing",
    "Grace Hopper",
    "Donald Knuth",
    "Barbara Liskov",
    "Edsger Dijkstra",
    "Leslie Lamport",
    "Margaret Hamilton",
]
TITLES = [
    "Notes on the Engine",
    "Computable Numbers",
    "Compiling Dreams",
    "The Art of Loops",
    "Abstractions",
    "A Discipline of Programming",
    "Time, Clocks, Order",
    "Software and Spaceflight",
    "On Recursion",
    "Graphs in Practice",
    "Indexing the World",
    "Query Plans",
]


class Command(BaseCommand):
    help = "Seed authors, books and reviews for the N+1 demo."

    def add_arguments(self, parser):
        parser.add_argument("--books", type=int, default=40)

    @transaction.atomic
    def handle(self, *args, **options):
        rng = random.Random(42)
        Review.objects.all().delete()
        Book.objects.all().delete()
        Author.objects.all().delete()

        authors = Author.objects.bulk_create(Author(name=n) for n in AUTHORS)

        books = []
        for i in range(options["books"]):
            books.append(
                Book(
                    title=f"{rng.choice(TITLES)} #{i + 1}",
                    author=rng.choice(authors),
                    published_year=rng.randint(1950, 2025),
                )
            )
        books = Book.objects.bulk_create(books)

        reviews = []
        for book in books:
            for _ in range(rng.randint(0, 5)):
                reviews.append(
                    Review(
                        book=book,
                        rating=rng.randint(1, 5),
                        comment=rng.choice(["Loved it", "Solid", "Meh", ""]),
                    )
                )
        Review.objects.bulk_create(reviews)

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(authors)} authors, {len(books)} books, "
                f"{len(reviews)} reviews."
            )
        )
