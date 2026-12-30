from decimal import Decimal
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Role(models.TextChoices):
    CLIENT = "client", "Client"
    ADVISOR = "advisor", "Advisor"
    MANAGER = "manager", "Manager"
    ADMIN = "admin", "Admin"


class AssetClass(models.TextChoices):
    EQUITY = "equity", "Equity"
    MUTUAL_FUND = "mutual_fund", "Mutual Fund"
    DEBT = "debt", "Debt"
    CASH = "cash", "Cash"


class RecommendationTier(models.TextChoices):
    STOCK_ONLY = "stock_only", "Stock Only"
    MUTUAL_FUND_ONLY = "mutual_fund_only", "Mutual Fund Only"
    COMBINED = "combined", "Combined"
    LOCKED = "locked", "Locked"
    CUSTOMIZED = "customized", "Customized"


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CLIENT,
    )
    assigned_advisor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_clients",
    )
    current_age = models.PositiveSmallIntegerField(default=30)
    retirement_age = models.PositiveSmallIntegerField(default=60)
    monthly_investment = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    def __str__(self) -> str:
        return f"{self.user.username} ({self.get_role_display()})"


class Goal(models.Model):
    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="goals",
    )
    title = models.CharField(max_length=120)
    target_amount = models.DecimalField(max_digits=14, decimal_places=2)
    current_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    monthly_contribution = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    expected_annual_return = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("10.00"),
        help_text="Annual return percentage, e.g. 10.00 for 10%",
    )
    target_year = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["target_year", "id"]

    def __str__(self) -> str:
        return f"{self.title} - {self.client.username}"


class Holding(models.Model):
    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="holdings",
    )
    symbol = models.CharField(max_length=32)
    name = models.CharField(max_length=120)
    asset_class = models.CharField(max_length=20, choices=AssetClass.choices)
    units = models.DecimalField(max_digits=14, decimal_places=4)
    avg_cost = models.DecimalField(max_digits=12, decimal_places=2)
    manual_price = models.DecimalField(
        max_digits=14,
        decimal_places=4,
        null=True,
        blank=True,
        help_text="Used instead of the downloaded price",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["asset_class", "symbol"]

    def __str__(self) -> str:
        return f"{self.symbol} ({self.client.username})"


class Transaction(models.Model):
    """A dated purchase or sale. When a holding has any, its units and average cost come from them."""

    class Kind(models.TextChoices):
        BUY = "buy", "Buy"
        SELL = "sell", "Sell"

    holding = models.ForeignKey(Holding, on_delete=models.CASCADE, related_name="transactions")
    kind = models.CharField(max_length=4, choices=Kind.choices)
    date = models.DateField()
    units = models.DecimalField(
        max_digits=14, decimal_places=4, validators=[MinValueValidator(Decimal("0.0001"))]
    )
    price = models.DecimalField(
        max_digits=14, decimal_places=4, validators=[MinValueValidator(Decimal("0"))]
    )

    class Meta:
        ordering = ["date", "id"]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} {self.units} {self.holding.symbol} on {self.date}"


class Quote(models.Model):
    """The latest downloaded price for one share or fund."""

    key = models.CharField(max_length=60, unique=True)  # e.g. "equity:RELIANCE"
    price = models.DecimalField(max_digits=14, decimal_places=4, null=True)
    as_of = models.DateField(null=True)
    checked_at = models.DateTimeField()

    def __str__(self) -> str:
        return f"{self.key} {self.price}"


class RecommendationPlan(models.Model):
    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recommendation_plans",
    )
    tier = models.CharField(max_length=20, choices=RecommendationTier.choices)
    equity_weight = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("100.00"))],
    )
    mutual_fund_weight = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("100.00"))],
    )
    debt_weight = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("100.00"))],
    )
    cash_weight = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("100.00"))],
    )
    is_locked = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        lock_state = "Locked" if self.is_locked else "Unlocked"
        return f"{self.client.username} - {self.get_tier_display()} ({lock_state})"
class ReportRun(models.Model):
    period_key = models.CharField(max_length=32)  # e.g., "2026-12" or "2026-12-14"
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="report_runs",
    )
    output_path = models.CharField(max_length=255)
    row_count = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, default="completed")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Report {self.period_key} ({self.status}, {self.row_count} rows)"
