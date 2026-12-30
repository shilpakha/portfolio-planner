from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import permissions, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from . import prices, securities, valuation
from .models import Goal, Holding, RecommendationPlan, Role
from .permissions import IsOwnerOrAdvisorOrManager, get_user_role
from .serializers import (
    GoalSerializer,
    HoldingSerializer,
    RecommendationPlanSerializer,
    TransactionSerializer,
)

User = get_user_model()


class RoleScoped:
    """Limits records to the ones this person may see."""

    def _scope_queryset(self, queryset):
        user = self.request.user
        role = get_user_role(user)

        if role in (Role.ADMIN, Role.MANAGER):
            return queryset
        if role == Role.ADVISOR:
            return queryset.filter(client__profile__assigned_advisor=user)
        return queryset.filter(client=user)

    def _visible_holdings(self):
        return self._scope_queryset(
            Holding.objects.select_related("client", "client__profile").prefetch_related("transactions")
        )


class BaseRoleScopedViewSet(RoleScoped, viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdvisorOrManager]

    def _resolve_target_client(self, serializer):
        user = self.request.user
        role = get_user_role(user)
        requested_client_id = self.request.data.get("client_id")

        if role == Role.CLIENT:
            return user

        if requested_client_id:
            try:
                target = User.objects.get(pk=requested_client_id)
            except (User.DoesNotExist, ValueError, TypeError) as exc:
                raise serializers.ValidationError({"client_id": "Target client not found."}) from exc

            if role == Role.ADVISOR:
                profile = getattr(target, "profile", None)
                if not profile or profile.assigned_advisor_id != user.id:
                    raise PermissionDenied("You can only create records for your assigned clients.")
            return target

        if role == Role.ADVISOR:
            # Advisors only see their clients' records, so one of their own would vanish.
            raise serializers.ValidationError({"detail": "Choose which client this is for."})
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
        return self._visible_holdings()

    def _locked_holding(self):
        holding = self.get_object()
        return Holding.objects.select_for_update().get(pk=holding.pk)

    def _recalculate(self, holding):
        """Work out the units and average cost again after a transaction changed."""
        transactions = list(holding.transactions.all())
        if transactions:
            try:
                holding.units, cost = valuation.position(transactions)
            except ValueError as error:
                raise serializers.ValidationError({"detail": str(error)}) from error
            if holding.units:
                holding.avg_cost = valuation.money(cost / holding.units)
            holding.save(update_fields=["units", "avg_cost", "updated_at"])
        return Response(self.get_serializer(self.get_queryset().get(pk=holding.pk)).data)

    @action(detail=True, methods=["post"], url_path="transactions")
    @transaction.atomic
    def add_transaction(self, request, pk=None):
        serializer = TransactionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        holding = self._locked_holding()
        if holding.units and not holding.transactions.exists():
            raise serializers.ValidationError(
                {"detail": "First enter when the units already here were bought."}
            )
        serializer.save(holding=holding)
        return self._recalculate(holding)

    @action(detail=True, methods=["delete"], url_path=r"transactions/(?P<transaction_id>\d+)")
    @transaction.atomic
    def remove_transaction(self, request, pk=None, transaction_id=None):
        holding = self._locked_holding()
        if not holding.transactions.filter(pk=transaction_id).delete()[0]:
            raise NotFound("That transaction no longer exists.")
        return self._recalculate(holding)


class SummaryView(RoleScoped, APIView):
    """Totals and yearly return for each client this person may see."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        clients = {}
        for holding in self._visible_holdings():
            clients.setdefault(holding.client, []).append(holding)
        quotes = prices.saved_quotes()
        return Response(
            [
                {"client": client.pk, "client_username": client.get_username(),
                 **valuation.summarise(holdings, quotes)}
                for client, holdings in sorted(clients.items(), key=lambda item: item[0].get_username())
            ]
        )


class RefreshPricesView(RoleScoped, APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        return Response({"updated": prices.refresh(self._visible_holdings())})


class SecuritySearchView(APIView):
    """Companies, ETFs or mutual funds matching what was typed."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        kind = request.query_params.get("asset_class", "")
        if kind not in securities.SOURCES:
            raise serializers.ValidationError({"detail": "Choose shares or mutual funds."})
        try:
            results, total = securities.search(kind, request.query_params.get("q", "")[:80])
        except Exception:
            return Response({"detail": "The list isn't available right now."}, status=503)
        return Response({"results": results, "total": total})


class ClientChoicesView(APIView):
    """The people this person may add records for."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        role = get_user_role(request.user)
        users = User.objects.filter(is_active=True).order_by("username")
        if role == Role.ADVISOR:
            users = users.filter(profile__assigned_advisor=request.user)
        elif role not in (Role.MANAGER, Role.ADMIN):
            users = users.none()
        return Response([{"id": user.pk, "username": user.get_username()} for user in users])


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
