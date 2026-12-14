from django.urls import path
from .views import GoalProjectionView, RecommendationPreviewView, RetirementProjectionView

urlpatterns = [
    path("projections/goal/", GoalProjectionView.as_view(), name="projection-goal"),
    path("projections/retirement/", RetirementProjectionView.as_view(), name="projection-retirement"),
    path("recommendations/preview/", RecommendationPreviewView.as_view(), name="recommendation-preview"),
]