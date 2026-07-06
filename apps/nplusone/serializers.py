"""Serializers for the N+1 demo.

`BookSerializer` reaches across two relations per book — the author and the
reviews — the way real serializers do. It reads them through the
*cache-friendly* APIs so that a queryset built with ``select_related`` /
``prefetch_related`` serves them for free:

  * ``author.name``        -> free under ``select_related("author")``
  * ``list(obj.reviews.all())`` -> free under ``prefetch_related("reviews")``

Each relation is evaluated **exactly once** per book. Without optimisation that
is 2 extra queries per row (author + reviews) => the classic ``1 + 2N``.
"""

from rest_framework import serializers

from apps.nplusone.models import Book


class BookSerializer(serializers.ModelSerializer):
    # `author` is read via the FK; `super().to_representation` triggers it.
    author = serializers.CharField(source="author.name", read_only=True)

    class Meta:
        model = Book
        fields = ["id", "title", "published_year", "author"]

    def to_representation(self, obj: Book) -> dict:
        data = super().to_representation(obj)
        # One evaluation of the reviews relation, reused for both aggregates.
        # `.all()` returns the prefetch cache when the queryset was built with
        # prefetch_related("reviews"); otherwise it costs one query per book.
        reviews = list(obj.reviews.all())
        data["review_count"] = len(reviews)
        data["average_rating"] = (
            round(sum(r.rating for r in reviews) / len(reviews), 2) if reviews else None
        )
        return data


class BookStatsSerializer(serializers.ModelSerializer):
    """Reads values produced by ``.annotate()`` — no per-row relation access.

    ``review_count`` / ``average_rating`` are attached to each Book instance by
    the database, so the whole list costs a single query.
    """

    author = serializers.CharField(source="author.name", read_only=True)

    class Meta:
        model = Book
        fields = ["id", "title", "published_year", "author"]

    def to_representation(self, obj: Book) -> dict:
        data = super().to_representation(obj)
        avg = obj.average_rating
        data["review_count"] = obj.review_count
        data["average_rating"] = round(avg, 2) if avg is not None else None
        return data
