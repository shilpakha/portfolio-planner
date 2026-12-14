from decimal import Decimal
from rest_framework import serializers
from .models import Goal, Holding, RecommendationPlan


class GoalSerializer(serializers.ModelSerializer):
    client_username = serializers.CharField(source="client.username", read_only=True)

    class Meta:
        model = Goal
        fields = [
            "id",
            "client",
            "client_username",
            "title",
            "target_amount",
            "current_amount",
            "monthly_contribution",
            "expected_annual_return",
            "target_year",
            "created_at",
        ]
        read_only_fields = ["id", "client", "client_username", "created_at"]


class HoldingSerializer(serializers.ModelSerializer):
    client_username = serializers.CharField(source="client.username", read_only=True)
    cost_basis = serializers.SerializerMethodField()

    class Meta:
        model = Holding
        fields = [
            "id",
            "client",
            "client_username",
            "symbol",
            "name",
            "asset_class",
            "units",
            "avg_cost",
            "cost_basis",
            "updated_at",
        ]
        read_only_fields = ["id", "client", "client_username", "cost_basis", "updated_at"]

    def get_cost_basis(self, obj: Holding) -> str:
        return str((obj.units * obj.avg_cost).quantize(Decimal("0.01")))


class RecommendationPlanSerializer(serializers.ModelSerializer):
    client_username = serializers.CharField(source="client.username", read_only=True)

    class Meta:
        model = RecommendationPlan
        fields = [
            "id",
            "client",
            "client_username",
            "tier",
            "equity_weight",
            "mutual_fund_weight",
            "debt_weight",
            "cash_weight",
            "is_locked",
            "notes",
            "updated_at",
        ]
        read_only_fields = ["id", "client", "client_username", "updated_at"]

    def validate(self, attrs):
        instance = getattr(self, "instance", None)
        if instance and instance.is_locked:
            # Allow unlocking only for manager/admin (checked in view/permission)
            non_lock_fields = {
                "tier",
                "equity_weight",
                "mutual_fund_weight",
                "debt_weight",
                "cash_weight",
                "notes",
            }
            if any(field in attrs for field in non_lock_fields):
                raise serializers.ValidationError(
                    "This recommendation plan is locked and cannot be modified while locked."
                )

        eq = attrs.get("equity_weight", instance.equity_weight if instance else Decimal("0.00"))
        mf = attrs.get("mutual_fund_weight", instance.mutual_fund_weight if instance else Decimal("0.00"))
        debt = attrs.get("debt_weight", instance.debt_weight if instance else Decimal("0.00"))
        cash = attrs.get("cash_weight", instance.cash_weight if instance else Decimal("0.00"))

        total = eq + mf + debt + cash
        if total != Decimal("100.00"):
            raise serializers.ValidationError(
                f"Allocation weights must sum to 100.00%, got {total}%."
            )
        return attrs