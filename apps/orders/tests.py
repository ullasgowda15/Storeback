import pytest
from django.urls import reverse
from apps.core.factories import (
    ProductFactory,
    CartFactory,
    CartItemFactory,
    OrderFactory,
)


@pytest.mark.django_db
class TestCheckout:
    def test_checkout_creates_order(
        self, authenticated_client, user
    ):
        product = ProductFactory(stock=10, price="100.00")
        cart = CartFactory(user=user)
        CartItemFactory(cart=cart, product=product, quantity=2)

        url = reverse("checkout")
        data = {"shipping_address": "123 Main St, Bengaluru"}
        response = authenticated_client.post(url, data)

        assert response.status_code == 201
        assert response.data["status"] == "pending"
        assert response.data["total_amount"] == "200.00"
        assert len(response.data["items"]) == 1

    def test_checkout_deducts_stock(
        self, authenticated_client, user
    ):
        product = ProductFactory(stock=10)
        cart = CartFactory(user=user)
        CartItemFactory(cart=cart, product=product, quantity=3)

        url = reverse("checkout")
        data = {"shipping_address": "123 Main St"}
        authenticated_client.post(url, data)

        product.refresh_from_db()
        assert product.stock == 7

    def test_checkout_clears_cart(
        self, authenticated_client, user
    ):
        product = ProductFactory(stock=10)
        cart = CartFactory(user=user)
        CartItemFactory(cart=cart, product=product, quantity=2)

        url = reverse("checkout")
        data = {"shipping_address": "123 Main St"}
        authenticated_client.post(url, data)

        cart.refresh_from_db()
        assert cart.items.count() == 0

    def test_checkout_empty_cart_fails(
        self, authenticated_client, user
    ):
        CartFactory(user=user)
        url = reverse("checkout")
        data = {"shipping_address": "123 Main St"}
        response = authenticated_client.post(url, data)
        assert response.status_code == 400
        assert response.data["error"] == "empty_cart"

    def test_checkout_out_of_stock_fails(
        self, authenticated_client, user
    ):
        product = ProductFactory(stock=2)
        cart = CartFactory(user=user)
        CartItemFactory(cart=cart, product=product, quantity=5)

        url = reverse("checkout")
        data = {"shipping_address": "123 Main St"}
        response = authenticated_client.post(url, data)
        assert response.status_code == 400
        assert response.data["error"] == "out_of_stock"

    def test_price_snapshot_at_purchase(
        self, authenticated_client, user
    ):
        product = ProductFactory(stock=10, price="50.00")
        cart = CartFactory(user=user)
        CartItemFactory(cart=cart, product=product, quantity=1)

        url = reverse("checkout")
        data = {"shipping_address": "123 Main St"}
        response = authenticated_client.post(url, data)

        # Now change the price
        product.price = "999.00"
        product.save()

        # Order item should still show original price
        order_item = response.data["items"][0]
        assert order_item["price_at_purchase"] == "50.00"


@pytest.mark.django_db
class TestOrderCancel:
    def test_cancel_pending_order(
        self, authenticated_client, user
    ):
        order = OrderFactory(user=user, status="pending")
        url = reverse("order-cancel", kwargs={"pk": order.pk})
        response = authenticated_client.patch(url)
        assert response.status_code == 200
        assert response.data["status"] == "cancelled"

    def test_cannot_cancel_delivered_order(
        self, authenticated_client, user
    ):
        order = OrderFactory(user=user, status="delivered")
        url = reverse("order-cancel", kwargs={"pk": order.pk})
        response = authenticated_client.patch(url)
        assert response.status_code == 400
        assert response.data["error"] == "cannot_cancel"

    def test_cancel_restores_stock(
        self, authenticated_client, user
    ):
        from apps.core.factories import OrderItemFactory
        product = ProductFactory(stock=5)
        order = OrderFactory(user=user, status="pending")
        OrderItemFactory(
            order=order, product=product, quantity=3
        )

        url = reverse("order-cancel", kwargs={"pk": order.pk})
        authenticated_client.patch(url)

        product.refresh_from_db()
        assert product.stock == 8

    def test_cannot_cancel_another_users_order(
        self, authenticated_client, db
    ):
        from apps.core.factories import UserFactory
        other_user = UserFactory()
        order = OrderFactory(user=other_user, status="pending")
        url = reverse("order-cancel", kwargs={"pk": order.pk})
        response = authenticated_client.patch(url)
        assert response.status_code == 404