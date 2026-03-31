import pytest
from django.urls import reverse
from apps.core.factories import (
    ProductFactory,
    CartFactory,
    CartItemFactory,
)


@pytest.mark.django_db
class TestCartView:
    def test_cart_requires_auth(self, api_client):
        url = reverse("cart-detail")
        response = api_client.get(url)
        assert response.status_code == 401

    def test_cart_created_automatically(
        self, authenticated_client
    ):
        url = reverse("cart-detail")
        response = authenticated_client.get(url)
        assert response.status_code == 200
        assert response.data["items"] == []
        assert response.data["total"] == "0.00"


@pytest.mark.django_db
class TestAddToCart:
    def test_add_product_to_cart(
        self, authenticated_client
    ):
        product = ProductFactory(stock=10)
        url = reverse("cart-item-create")
        data = {"product_id": product.id, "quantity": 2}
        response = authenticated_client.post(url, data)
        assert response.status_code == 200
        assert len(response.data["items"]) == 1
        assert response.data["items"][0]["quantity"] == 2

    def test_cannot_add_out_of_stock_product(
        self, authenticated_client
    ):
        product = ProductFactory(stock=0)
        url = reverse("cart-item-create")
        data = {"product_id": product.id, "quantity": 1}
        response = authenticated_client.post(url, data)
        assert response.status_code == 400
        assert response.data["error"] == "validation_error"

    def test_cannot_exceed_available_stock(
        self, authenticated_client
    ):
        product = ProductFactory(stock=3)
        url = reverse("cart-item-create")
        data = {"product_id": product.id, "quantity": 5}
        response = authenticated_client.post(url, data)
        assert response.status_code == 400

    def test_adding_same_product_increases_quantity(
        self, authenticated_client, user
    ):
        product = ProductFactory(stock=10)
        cart = CartFactory(user=user)
        CartItemFactory(cart=cart, product=product, quantity=2)
        url = reverse("cart-item-create")
        data = {"product_id": product.id, "quantity": 3}
        response = authenticated_client.post(url, data)
        assert response.status_code == 200
        assert response.data["items"][0]["quantity"] == 5