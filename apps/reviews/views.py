from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied
from .models import Review
from .serializers import ReviewSerializer

from drf_spectacular.utils import extend_schema

@extend_schema(tags=["reviews"])
class ReviewCreateView(generics.CreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ReviewSerializer

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

@extend_schema(tags=["reviews"])
class ReviewListView(generics.ListAPIView):
    serializer_class = ReviewSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None  # show all reviews for a product

    def get_queryset(self):
        product_id = self.kwargs.get("product_id")
        return Review.objects.filter(
            product_id=product_id
        ).select_related("user", "product")

@extend_schema(tags=["reviews"])
class ReviewDeleteView(generics.DestroyAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Review.objects.filter(user=self.request.user)

    def perform_destroy(self, instance):
        # Extra safety — confirm ownership
        if instance.user != self.request.user:
            raise PermissionDenied(
                "You can only delete your own reviews."
            )
        instance.delete()