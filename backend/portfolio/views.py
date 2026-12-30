from django.contrib.auth import get_user_model
from rest_framework import permissions, serializers, viewsets
from rest_framework.exceptions import PermissionDenied

from .models import Goal, Holding, RecommendationPlan, Role
from .permissions import IsOwnerOrAdvisorOrManager, get_user_role
from .serializers import GoalSerializer, HoldingSerializer, RecommendationPlanSerializer

User = get_user_model()


class BaseRoleScopedViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdvisorOrManager]

    def _scope_queryset(self, queryset):
        user = self.request.user
        role = get_user_role(user)

        if role in (Role.ADMIN, Role.MANAGER):
            return queryset
        if role == Role.ADVISOR:
            return queryset.filter(client__profile__assigned_advisor=user)
        return queryset.filter(client=user)

    def _resolve_target_client(self, serializer):
        user = self.request.user
        role = get_user_role(user)
        requested_client_id = self.request.data.get("client_id")

        if role == Role.CLIENT:
            return user

        if requested_client_id:
            try:
                target = User.objects.get(pk=requested_client_id)
            except User.DoesNotExist as exc:
                raise serializers.ValidationError({"client_id": "Target client not found."}) from exc

            if role == Role.ADVISOR:
                profile = getattr(target, "profile", None)
                if not profile or profile.assigned_advisor_id != user.id:
                    raise PermissionDenied("You can only create records for your assigned clients.")
            return target

        return user

    def perform_create(self, serializer):
        target_client = self._resolve_target_client(serializer)
        serializer.save(client=target_client)


class GoalViewSet(BaseRoleScopedViewSet):
    serializer_class = GoalSerializer

    def get_queryset(self):
        return self._scope_queryset(Goal.objects.select_related("client", "client__profile"))


class HoldingViewSet(BaseRoleScopedViewSet):
    serializer_class = HoldingSerializer

    def get_queryset(self):
        return self._scope_queryset(Holding.objects.select_related("client", "client__profile"))


class RecommendationPlanViewSet(BaseRoleScopedViewSet):
    serializer_class = RecommendationPlanSerializer

    def get_queryset(self):
        return self._scope_queryset(
            RecommendationPlan.objects.select_related("client", "client__profile")
        )

    def perform_update(self, serializer):
        role = get_user_role(self.request.user)
        if "is_locked" in serializer.validated_data and role not in (Role.MANAGER, Role.ADMIN):
            raise PermissionDenied("Only managers or admins can lock or unlock a recommendation plan.")
        serializer.save()

    def perform_destroy(self, instance):
        role = get_user_role(self.request.user)
        if instance.is_locked and role not in (Role.MANAGER, Role.ADMIN):
            raise PermissionDenied("Only managers or admins can delete a locked recommendation plan.")
        instance.delete()
