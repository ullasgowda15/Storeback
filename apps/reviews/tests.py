import pytest
from django.urls import reverse
from apps.core.factories import ProductFactory, ReviewFactory


@pytest.mark.django_db
class TestReviews:
    def test_create_review(self, authenticated_client):
        product = ProductFactory()
        url = reverse("review-create")
        data = {
            "product_id": product.id,
            "rating": 5,
            "comment": "Great product!",
        }
        response = authenticated_client.post(url, data)
        assert response.status_code == 201

    def test_cannot_review_same_product_twice(
        self, authenticated_client, user
    ):
        product = ProductFactory()
        ReviewFactory(user=user, product=product)

        url = reverse("review-create")
        data = {
            "product_id": product.id,
            "rating": 3,
            "comment": "Changed my mind.",
        }
        response = authenticated_client.post(url, data)
        assert response.status_code == 400
        assert response.data["error"] == "validation_error"

    def test_rating_must_be_between_1_and_5(
        self, authenticated_client
    ):
        product = ProductFactory()
        url = reverse("review-create")
        data = {
            "product_id": product.id,
            "rating": 6,
        }
        response = authenticated_client.post(url, data)
        assert response.status_code == 400

    def test_list_reviews_for_product(self, api_client):
        product = ProductFactory()
        ReviewFactory.create_batch(3, product=product)
        url = reverse(
            "product-reviews",
            kwargs={"product_id": product.id},
        )
        response = api_client.get(url)
        assert response.status_code == 200
        assert len(response.data) == 3

    def test_review_requires_auth(self, api_client):
        product = ProductFactory()
        url = reverse("review-create")
        data = {"product_id": product.id, "rating": 4}
        response = api_client.post(url, data)
        assert response.status_code == 401