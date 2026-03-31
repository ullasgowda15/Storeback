from rest_framework import viewsets, permissions, filters, status
from rest_framework.response import Response
from django.core.cache import cache
from django_filters.rest_framework import DjangoFilterBackend
from .models import Category, Product
from .serializers import CategorySerializer, ProductSerializer
from .filters import ProductFilter
from .pagination import ProductPagination
from apps.core.cache import (
    make_product_list_key,
    make_product_detail_key,
    make_category_list_key,
    invalidate_product_cache,
    invalidate_category_cache,
    PRODUCT_LIST_TIMEOUT,
    PRODUCT_DETAIL_TIMEOUT,
    CATEGORY_LIST_TIMEOUT,
)


class IsAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_staff

from drf_spectacular.utils import extend_schema, extend_schema_view

@extend_schema_view(
    list=extend_schema(tags=["products"]),
    retrieve=extend_schema(tags=["products"]),
    create=extend_schema(tags=["products"]),
    update=extend_schema(tags=["products"]),
    partial_update=extend_schema(tags=["products"]),
    destroy=extend_schema(tags=["products"]),
)
class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    lookup_field = "slug"

    def get_queryset(self):
        return Category.objects.all()

    def list(self, request, *args, **kwargs):
        # Try cache first
        cache_key = make_category_list_key()
        cached = cache.get(cache_key)

        if cached is not None:
            return Response(cached)

        # Cache miss — hit the database
        queryset = self.get_queryset()
        serializer = CategorySerializer(queryset, many=True)

        # Store in cache
        cache.set(cache_key, serializer.data, CATEGORY_LIST_TIMEOUT)

        return Response(serializer.data)

    def perform_create(self, serializer):
        serializer.save()
        invalidate_category_cache()

    def perform_update(self, serializer):
        serializer.save()
        invalidate_category_cache()

    def perform_destroy(self, instance):
        instance.delete()
        invalidate_category_cache()

@extend_schema_view(
    list=extend_schema(tags=["products"]),
    retrieve=extend_schema(tags=["products"]),
    create=extend_schema(tags=["products"]),
    update=extend_schema(tags=["products"]),
    partial_update=extend_schema(tags=["products"]),
    destroy=extend_schema(tags=["products"]),
)
class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [IsAdminOrReadOnly]
    lookup_field = "slug"
    pagination_class = ProductPagination

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = ProductFilter
    search_fields = ["name", "description"]
    ordering_fields = ["price", "created_at", "name"]
    ordering = ["-created_at"]

    def get_queryset(self):
        return Product.objects.filter(
            is_active=True
        ).select_related("category")

    def list(self, request, *args, **kwargs):
        # Build cache key from query params
        # ?category=electronics gets different cache than ?category=clothing
        cache_key = make_product_list_key(request.query_params)
        cached = cache.get(cache_key)

        if cached is not None:
            return Response(cached)

        # Cache miss — run normal queryset + pagination
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)

        if page is not None:
            serializer = self.get_serializer(page, many=True)
            result = self.get_paginated_response(serializer.data).data
        else:
            serializer = self.get_serializer(queryset, many=True)
            result = serializer.data

        cache.set(cache_key, result, PRODUCT_LIST_TIMEOUT)
        return Response(result)

    def retrieve(self, request, *args, **kwargs):
        slug = kwargs.get("slug")
        cache_key = make_product_detail_key(slug)
        cached = cache.get(cache_key)

        if cached is not None:
            return Response(cached)

        instance = self.get_object()
        serializer = self.get_serializer(instance)
        cache.set(cache_key, serializer.data, PRODUCT_DETAIL_TIMEOUT)
        return Response(serializer.data)

    def perform_create(self, serializer):
        instance = serializer.save()
        invalidate_product_cache()

    def perform_update(self, serializer):
        instance = serializer.save()
        invalidate_product_cache(slug=instance.slug)

    def perform_destroy(self, instance):
        slug = instance.slug
        instance.delete()
        invalidate_product_cache(slug=slug)

# ## Understanding views

# **`ModelViewSet`** — this single class gives you all five actions automatically:
# ```
# list()     → GET    /api/products/
# create()   → POST   /api/products/
# retrieve() → GET    /api/products/{slug}/
# update()   → PUT    /api/products/{slug}/
# destroy()  → DELETE /api/products/{slug}/
# ```

# Five endpoints, zero boilerplate. You get all of this just by saying `viewsets.ModelViewSet`.

# **`IsAdminOrReadOnly`** — this is a custom permission class. `SAFE_METHODS` is a DRF constant containing `GET`, `HEAD`, `OPTIONS` — methods that only read data, never change it. So:
# ```
# GET  /api/products/  → anyone, even unauthenticated users can browse
# POST /api/products/  → only is_staff=True users


# get_queryset() — instead of queryset = Product.objects.all(), we override get_queryset() as a method. 
# This gives us more control — we filter out inactive products so customers never see them. .select_related("category") 
# is a database optimization — it fetches the related category in the same query instead of making a separate query 
# for each product. We'll talk more about this when we cover database optimization.
# lookup_field = "slug" — by default DRF uses pk (the numeric ID) to look up objects. 
# GET /api/products/1/. We change this to slug so URLs look like 
# GET /api/products/wireless-headphones/ — cleaner and doesn't expose database IDs.