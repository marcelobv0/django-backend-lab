from django.urls import path

from apps.nplusone.views import (
    BooksAnnotatedView,
    BooksNaiveView,
    BooksOptimizedView,
)

app_name = "nplusone"

urlpatterns = [
    path("books/naive/", BooksNaiveView.as_view(), name="books-naive"),
    path("books/optimized/", BooksOptimizedView.as_view(), name="books-optimized"),
    path("books/annotated/", BooksAnnotatedView.as_view(), name="books-annotated"),
]
