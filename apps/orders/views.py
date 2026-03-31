from rest_framework import generics, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from django.db import transaction
from apps.cart.models import Cart, CartItem
from .models import Order, OrderItem
from .serializers import OrderSerializer, CheckoutSerializer


from apps.core.errors import OutOfStockError, EmptyCartError, OrderCancellationError

from .tasks import send_order_confirmation_email, send_low_stock_alert

from drf_spectacular.utils import extend_schema

@extend_schema(tags=["orders"])
class CheckoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            cart = Cart.objects.prefetch_related(
                "items__product"
            ).get(user=request.user)
        except Cart.DoesNotExist:
            raise EmptyCartError("You don't have a cart.")

        if not cart.items.exists():
            raise EmptyCartError()

        for item in cart.items.all():
            if item.quantity > item.product.stock:
                raise OutOfStockError(
                    f"'{item.product.name}' only has "
                    f"{item.product.stock} units in stock."
                )

        total = sum(
            item.product.price * item.quantity
            for item in cart.items.all()
        )

        order = Order.objects.create(
            user=request.user,
            total_amount=total,
            shipping_address=serializer.validated_data[
                "shipping_address"
            ],
        )

        for item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.quantity,
                price_at_purchase=item.product.price,
            )
            item.product.stock -= item.quantity
            item.product.save()

            # Trigger low stock alert if stock drops below 5
            if item.product.stock < 5:
                send_low_stock_alert.delay(item.product.id)

        cart.items.all().delete()

        # Queue confirmation email — non-blocking
        send_order_confirmation_email.delay(order.id)

        return Response(
            OrderSerializer(order).data,
            status=status.HTTP_201_CREATED,
        )

@extend_schema(tags=["orders"])
class OrderCancelView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk):
        try:
            order = Order.objects.get(
                pk=pk, user=request.user
            )
        except Order.DoesNotExist:
            return Response(
                {
                    "status": 404,
                    "error": "not_found",
                    "message": "Order not found.",
                    "details": None,
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        if order.status != Order.Status.PENDING:
            raise OrderCancellationError(
                f"Cannot cancel an order "
                f"with status '{order.status}'."
            )

        for item in order.items.select_related("product").all():
            item.product.stock += item.quantity
            item.product.save()

        order.status = Order.Status.CANCELLED
        order.save()

        return Response(OrderSerializer(order).data)

@extend_schema(tags=["orders"])
class OrderListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = OrderSerializer

    def get_queryset(self):
        return Order.objects.filter(
            user=self.request.user
        ).prefetch_related("items__product")


@extend_schema(tags=["orders"])
class OrderDetailView(generics.RetrieveAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = OrderSerializer

    def get_queryset(self):
        return Order.objects.filter(
            user=self.request.user
        ).prefetch_related("items__product")


@extend_schema(tags=["orders"])
class AdminOrderListView(generics.ListAPIView):
    permission_classes = [permissions.IsAdminUser]
    serializer_class = OrderSerializer

    def get_queryset(self):
        return Order.objects.all().prefetch_related(
            "items__product"
        ).select_related("user")
