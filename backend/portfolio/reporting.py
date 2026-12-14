import csv
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Iterable

from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import Goal, Holding, RecommendationPlan, ReportRun

User = get_user_model()


def _q2(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def generate_client_summary_rows(users: Iterable) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []

    for user in users:
        goals = Goal.objects.filter(client=user)
        holdings = Holding.objects.filter(client=user)
        latest_plan = RecommendationPlan.objects.filter(client=user).first()

        total_goal_target = _q2(
            sum((g.target_amount for g in goals), Decimal("0.00"))
        )
        total_goal_current = _q2(
            sum((g.current_amount for g in goals), Decimal("0.00"))
        )
        total_cost_basis = _q2(
            sum((h.units * h.avg_cost for h in holdings), Decimal("0.00"))
        )

        rows.append(
            {
                "username": user.username,
                "goal_count": str(goals.count()),
                "total_goal_target": str(total_goal_target),
                "total_goal_current": str(total_goal_current),
                "holdings_count": str(holdings.count()),
                "total_cost_basis": str(total_cost_basis),
                "recommendation_tier": latest_plan.tier if latest_plan else "none",
                "plan_locked": str(latest_plan.is_locked) if latest_plan else "False",
            }
        )

    return rows


def write_portfolio_report(
    output_dir: Path,
    period_key: str | None = None,
    generated_by=None,
) -> ReportRun:
    resolved_period = period_key or timezone.now().strftime("%Y-%m-%d")
    output_dir.mkdir(parents=True, exist_ok=True)
    file_path = output_dir / f"portfolio_summary_{resolved_period}.csv"

    clients = User.objects.filter(profile__role="client").order_by("username")
    rows = generate_client_summary_rows(clients)

    fieldnames = [
        "username",
        "goal_count",
        "total_goal_target",
        "total_goal_current",
        "holdings_count",
        "total_cost_basis",
        "recommendation_tier",
        "plan_locked",
    ]

    with file_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return ReportRun.objects.create(
        period_key=resolved_period,
        generated_by=generated_by,
        output_path=str(file_path),
        row_count=len(rows),
        status="completed",
    )