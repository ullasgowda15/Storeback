from django.urls import path
from .views import ReviewCreateView, ReviewListView, ReviewDeleteView

urlpatterns = [
    path(
        "reviews/",
        ReviewCreateView.as_view(),
        name="review-create",
    ),
    path(
        "products/<int:product_id>/reviews/",
        ReviewListView.as_view(),
        name="product-reviews",
    ),
    path(
        "reviews/<int:pk>/",
        ReviewDeleteView.as_view(),
        name="review-delete",
    ),
]