import pytest
from django.urls import reverse
from apps.core.factories import UserFactory


@pytest.mark.django_db
class TestRegistration:
    def test_register_success(self, api_client):
        url = reverse("register")
        data = {
            "username": "newuser",
            "email": "new@example.com",
            "first_name": "New",
            "last_name": "User",
            "password": "SecurePass123!",
            "password2": "SecurePass123!",
        }
        response = api_client.post(url, data)
        assert response.status_code == 200
        assert "tokens" in response.data
        assert "access" in response.data["tokens"]
        assert "refresh" in response.data["tokens"]

    def test_register_passwords_dont_match(self, api_client):
        url = reverse("register")
        data = {
            "username": "newuser",
            "email": "new@example.com",
            "password": "SecurePass123!",
            "password2": "WrongPass123!",
        }
        response = api_client.post(url, data)
        assert response.status_code == 400
        assert response.data["error"] == "validation_error"

    def test_register_duplicate_username(self, api_client, db):
        UserFactory(username="existinguser")
        url = reverse("register")
        data = {
            "username": "existinguser",
            "email": "another@example.com",
            "password": "SecurePass123!",
            "password2": "SecurePass123!",
        }
        response = api_client.post(url, data)
        assert response.status_code == 400


@pytest.mark.django_db
class TestProfile:
    def test_profile_requires_auth(self, api_client):
        url = reverse("profile")
        response = api_client.get(url)
        assert response.status_code == 401

    def test_profile_returns_user_data(self, authenticated_client, user):
        url = reverse("profile")
        response = authenticated_client.get(url)
        assert response.status_code == 200
        assert response.data["username"] == user.username
        assert response.data["email"] == user.email