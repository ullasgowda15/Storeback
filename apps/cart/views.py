from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Cart, CartItem
from .serializers import CartSerializer, CartItemSerializer

from apps.core.errors import OutOfStockError

from drf_spectacular.utils import extend_schema

@extend_schema(tags=["cart"])
class CartDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        cart, _ = Cart.objects.prefetch_related(
            "items__product__category"  # chain: items → product → category
        ).get_or_create(user=request.user)
        serializer = CartSerializer(cart)
        return Response(serializer.data)

@extend_schema(tags=["cart"])
class CartItemCreateView(generics.CreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CartItemSerializer


    def perform_create(self, serializer):
        cart, _ = Cart.objects.get_or_create(user=self.request.user)
        product = serializer.validated_data["product"]
        quantity = serializer.validated_data["quantity"]

        existing = CartItem.objects.filter(
            cart=cart, product=product
        ).first()

        if existing:
            new_quantity = existing.quantity + quantity
            if new_quantity > product.stock:
                raise OutOfStockError(
                    f"Cannot add {quantity} more. "
                    f"Only {product.stock - existing.quantity} "
                    f"additional units available."
                )
            existing.quantity = new_quantity
            existing.save()
        else:
            serializer.save(cart=cart)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        cart, _ = Cart.objects.prefetch_related(
            "items__product__category"
        ).get_or_create(user=request.user)
        return Response(
            CartSerializer(cart).data,
            status=status.HTTP_200_OK,
        )

@extend_schema(tags=["cart"])
class CartItemUpdateView(generics.UpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CartItemSerializer
    http_method_names = ["patch"]

    def get_queryset(self):
        return CartItem.objects.filter(
            cart__user=self.request.user
        ).select_related("product", "cart")  # ✓

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(
            instance, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        cart = Cart.objects.prefetch_related(
            "items__product__category"
        ).get(user=request.user)
        return Response(CartSerializer(cart).data)

@extend_schema(tags=["cart"])
class CartItemDeleteView(generics.DestroyAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CartItem.objects.filter(
            cart__user=self.request.user
        ).select_related("cart")  # ✓

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        cart = instance.cart
        instance.delete()
        cart = Cart.objects.prefetch_related(
            "items__product__category"
        ).get(user=request.user)
        return Response(CartSerializer(cart).data)