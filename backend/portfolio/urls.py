from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import GoalViewSet, HoldingViewSet, RecommendationPlanViewSet

router = DefaultRouter()
router.register("goals", GoalViewSet, basename="goal")
router.register("holdings", HoldingViewSet, basename="holding")
router.register("plans", RecommendationPlanViewSet, basename="recommendation-plan")

urlpatterns = [
    path("", include(router.urls)),
]