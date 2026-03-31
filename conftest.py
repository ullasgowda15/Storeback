import pytest
from rest_framework.test import APIClient
from django.core.cache import cache
from apps.core.factories import UserFactory, AdminFactory


@pytest.fixture(autouse=True)
def clear_cache():
    """Clear cache before every test automatically."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    return UserFactory()


@pytest.fixture
def admin(db):
    return AdminFactory()


@pytest.fixture
def authenticated_client(api_client, user):
    api_client.force_authenticate(user=user)
    return api_client


@pytest.fixture
def admin_client(api_client, admin):
    api_client.force_authenticate(user=admin)
    return api_client