import pytest
from django.urls import reverse
from apps.core.factories import ProductFactory, CategoryFactory


@pytest.mark.django_db
class TestProductList:
    def test_list_products_public(self, api_client):
        ProductFactory.create_batch(3)
        url = reverse("product-list")
        response = api_client.get(url)
        assert response.status_code == 200
        assert response.data["count"] == 3

    def test_inactive_products_excluded(self, api_client):
        ProductFactory(is_active=True)
        ProductFactory(is_active=False)
        url = reverse("product-list")
        response = api_client.get(url)
        assert response.data["count"] == 1

    def test_filter_by_category(self, api_client):
        cat1 = CategoryFactory(slug="electronics")
        cat2 = CategoryFactory(slug="clothing")
        ProductFactory(category=cat1)
        ProductFactory(category=cat1)
        ProductFactory(category=cat2)
        url = reverse("product-list")
        response = api_client.get(url, {"category": "electronics"})
        assert response.data["count"] == 2

    def test_filter_by_price_range(self, api_client):
        ProductFactory(price="50.00")
        ProductFactory(price="150.00")
        ProductFactory(price="300.00")
        url = reverse("product-list")
        response = api_client.get(
            url, {"min_price": 100, "max_price": 200}
        )
        assert response.data["count"] == 1

    def test_search_by_name(self, api_client):
        ProductFactory(name="Wireless Headphones")
        ProductFactory(name="Laptop Stand")
        url = reverse("product-list")
        response = api_client.get(url, {"search": "wireless"})
        assert response.data["count"] == 1


@pytest.mark.django_db
class TestProductCreate:
    def test_admin_can_create_product(
        self, admin_client
    ):
        category = CategoryFactory()
        url = reverse("product-list")
        data = {
            "name": "New Product",
            "slug": "new-product",
            "description": "A great product",
            "price": "99.99",
            "stock": 10,
            "category_id": category.id,
        }
        response = admin_client.post(url, data)
        assert response.status_code == 201

    def test_customer_cannot_create_product(
        self, authenticated_client
    ):
        category = CategoryFactory()
        url = reverse("product-list")
        data = {
            "name": "Sneaky Product",
            "slug": "sneaky-product",
            "price": "99.99",
            "stock": 10,
            "category_id": category.id,
        }
        response = authenticated_client.post(url, data)
        assert response.status_code == 403

    def test_unauthenticated_cannot_create_product(
        self, api_client
    ):
        url = reverse("product-list")
        response = api_client.post(url, {})
        assert response.status_code == 401