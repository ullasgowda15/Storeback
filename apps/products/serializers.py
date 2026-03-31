from rest_framework import serializers
from .models import Category, Product


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug"]


class ProductSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        source="category",
        write_only=True,
    )
    in_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "price",
            "stock",
            "is_active",
            "in_stock",
            "category",
            "category_id",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]
        

# ModelSerializer — instead of describing every field manually, ModelSerializer looks at your model and generates 
# fields automatically. You just tell it which model and which fields to include. Compare:

# Without ModelSerializer you'd write:

# name = serializers.CharField(max_length=255)
# price = serializers.DecimalField(max_digits=10, decimal_places=2)
# stock = serializers.IntegerField()
# # ... every single field manually

# With ModelSerializer:
# class Meta:
#     model = Product
#     fields = ["name", "price", "stock"]  # done

