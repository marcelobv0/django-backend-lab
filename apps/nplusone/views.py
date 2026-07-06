"""Three endpoints, one JSON shape, very different query counts.

    /books/naive/      -> 1 + 2N queries   (the N+1 problem, twice over)
    /books/optimized/  -> 2 queries         (select_related + prefetch_related)
    /books/annotated/  -> 1 query           (aggregate in the database)

Pagination is disabled here on purpose so the query math is exact and the
three responses are directly comparable.
"""

from django.db.models import Avg, Count
from rest_framework.generics import ListAPIView

from apps.nplusone.models import Book
from apps.nplusone.serializers import BookSerializer, BookStatsSerializer


class BooksNaiveView(ListAPIView):
    """No prefetching: every serialized book lazily loads its author and its
    reviews, so the database is hit 1 + 2N times for N books."""

    serializer_class = BookSerializer
    pagination_class = None
    queryset = Book.objects.all()


class BooksOptimizedView(ListAPIView):
    """Same output as the naive view, but two queries total regardless of N:
    one JOIN for the authors, one extra SELECT for all reviews."""

    serializer_class = BookSerializer
    pagination_class = None
    queryset = Book.objects.select_related("author").prefetch_related("reviews")


class BooksAnnotatedView(ListAPIView):
    """When you only need aggregates (count / average), let the database do it.
    A single query returns everything — no reviews are shipped to Python."""

    serializer_class = BookStatsSerializer
    pagination_class = None
    queryset = (
        Book.objects.select_related("author")
        .annotate(
            review_count=Count("reviews"),
            average_rating=Avg("reviews__rating"),
        )
        .order_by("id")
    )
