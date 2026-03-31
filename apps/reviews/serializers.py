from rest_framework import serializers
from apps.products.models import Product
from .models import Review


class ReviewSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)
    product_id = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.filter(is_active=True),
        source="product",
        write_only=True,
    )

    class Meta:
        model = Review
        fields = [
            "id",
            "user",
            "product_id",
            "rating",
            "comment",
            "created_at",
        ]
        read_only_fields = ["id", "user", "created_at"]

    def validate(self, attrs):
        request = self.context.get("request")
        product = attrs.get("product")

        # Check if user already reviewed this product
        if Review.objects.filter(
            user=request.user,
            product=product
        ).exists():
            raise serializers.ValidationError(
                "You have already reviewed this product."
            )

        return attrs