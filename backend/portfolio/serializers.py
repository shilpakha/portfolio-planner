from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from . import valuation
from .models import Goal, Holding, RecommendationPlan, Transaction
from .prices import saved_quotes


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


def check_date(day):
    if day > valuation.india_today():
        raise serializers.ValidationError("The date can't be in the future.")
    if day.year < 1970:
        raise serializers.ValidationError("The date is too far in the past.")
    return day


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = ["id", "kind", "date", "units", "price"]

    def validate_date(self, day):
        return check_date(day)


class HoldingSerializer(serializers.ModelSerializer):
    client_username = serializers.CharField(source="client.username", read_only=True)
    transactions = TransactionSerializer(many=True, read_only=True)
    buy_date = serializers.DateField(write_only=True, required=False, allow_null=True)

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
            "manual_price",
            "buy_date",
            "transactions",
            "updated_at",
        ]
        read_only_fields = ["id", "client", "client_username", "updated_at"]
        extra_kwargs = {
            "units": {"min_value": Decimal("0")},
            "avg_cost": {"min_value": Decimal("0")},
            "manual_price": {"min_value": Decimal("0")},
        }

    def validate_buy_date(self, day):
        return day and check_date(day)

    def validate(self, attrs):
        if self.instance and self.instance.transactions.exists():
            if {"units", "avg_cost"} & attrs.keys() or attrs.get("buy_date"):
                raise serializers.ValidationError(
                    "Units and cost come from this holding's transactions. Change those instead."
                )
        elif attrs.get("buy_date"):
            if not attrs.get("units", self.instance.units if self.instance else 0):
                raise serializers.ValidationError("Enter the units you bought on that date.")
        return attrs

    @transaction.atomic
    def _save(self, save, attrs):
        day = attrs.pop("buy_date", None)
        holding = save(attrs)
        if day:
            holding.transactions.create(
                kind=Transaction.Kind.BUY, date=day, units=holding.units, price=holding.avg_cost
            )
        return holding

    def create(self, attrs):
        return self._save(super().create, attrs)

    def update(self, instance, attrs):
        return self._save(lambda rest: super(HoldingSerializer, self).update(instance, rest), attrs)

    def to_representation(self, holding):
        found = valuation.value(holding, self._quotes())
        return {
            **super().to_representation(holding),
            "cost_basis": str(valuation.money(found.invested)),
            "market_price": found.price,
            "price_date": found.price_date,
            "price_is_manual": found.is_manual,
            "market_value": valuation.money(found.market_value),
            "gain": valuation.money(found.gain),
            "xirr": valuation.percent(found.xirr),
        }

    def _quotes(self):
        # Looked up once per request, not once per holding.
        if "quotes" not in self.context:
            self.context["quotes"] = saved_quotes()
        return self.context["quotes"]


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
