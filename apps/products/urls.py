from rest_framework.routers import DefaultRouter
from .views import CategoryViewSet, ProductViewSet

router = DefaultRouter()
router.register("categories", CategoryViewSet, basename="category")
router.register("products", ProductViewSet, basename="product")

urlpatterns = router.urls


# What a Router does — instead of writing URL patterns manually for every endpoint, the router generates them 
# automatically from your ViewSet. One router.register line creates all five URLs for that resource.