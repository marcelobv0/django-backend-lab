"""Prove the N+1 behaviour with assertNumQueries.

Counts are measured at the queryset + serializer level — the real unit under
test — so the numbers are the clean teaching values (``1 + 2N`` / ``2`` / ``1``)
and don't include request-level transaction savepoints.
"""

from django.db.models import Avg, Count
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from apps.nplusone.models import Author, Book, Review
from apps.nplusone.serializers import BookSerializer, BookStatsSerializer

N_BOOKS = 20


class NPlusOneQueryCountTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        authors = Author.objects.bulk_create(
            Author(name=f"Author {i}") for i in range(5)
        )
        books = Book.objects.bulk_create(
            Book(
                title=f"Book {i}",
                author=authors[i % len(authors)],
                published_year=2000 + i,
            )
            for i in range(N_BOOKS)
        )
        Review.objects.bulk_create(
            Review(book=book, rating=(i % 5) + 1) for book in books for i in range(2)
        )

    def test_naive_queryset_is_n_plus_one(self):
        # 1 for the book list + per book: 1 author + 1 reviews.
        with self.assertNumQueries(1 + 2 * N_BOOKS):
            _ = BookSerializer(Book.objects.all(), many=True).data

    def test_optimized_queryset_is_constant(self):
        # 1 JOINed query (books+authors) + 1 prefetch query (all reviews).
        qs = Book.objects.select_related("author").prefetch_related("reviews")
        with self.assertNumQueries(2):
            _ = BookSerializer(qs, many=True).data

    def test_annotated_queryset_is_single_query(self):
        qs = (
            Book.objects.select_related("author")
            .annotate(
                review_count=Count("reviews"),
                average_rating=Avg("reviews__rating"),
            )
            .order_by("id")
        )
        with self.assertNumQueries(1):
            _ = BookStatsSerializer(qs, many=True).data

    def test_all_endpoints_return_the_same_payload(self):
        client = APIClient()
        naive = client.get(reverse("nplusone:books-naive")).json()
        optimized = client.get(reverse("nplusone:books-optimized")).json()
        annotated = client.get(reverse("nplusone:books-annotated")).json()

        self.assertEqual(naive, optimized)
        self.assertEqual(naive, annotated)
        self.assertEqual(len(naive), N_BOOKS)
