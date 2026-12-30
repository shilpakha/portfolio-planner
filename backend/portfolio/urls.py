from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    ClientChoicesView,
    GoalViewSet,
    HoldingViewSet,
    RecommendationPlanViewSet,
    RefreshPricesView,
    SecuritySearchView,
    SummaryView,
)

router = DefaultRouter()
router.register("goals", GoalViewSet, basename="goal")
router.register("holdings", HoldingViewSet, basename="holding")
router.register("plans", RecommendationPlanViewSet, basename="recommendation-plan")

urlpatterns = [
    path("summary/", SummaryView.as_view(), name="portfolio-summary"),
    path("prices/refresh/", RefreshPricesView.as_view(), name="portfolio-prices-refresh"),
    path("securities/", SecuritySearchView.as_view(), name="portfolio-securities"),
    path("clients/", ClientChoicesView.as_view(), name="portfolio-clients"),
    path("", include(router.urls)),
]
