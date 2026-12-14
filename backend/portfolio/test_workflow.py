from decimal import Decimal
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from portfolio.models import Goal, Holding, RecommendationPlan, RecommendationTier, Role, UserProfile
from portfolio.reporting import write_portfolio_report

User = get_user_model()


@pytest.mark.django_db
def test_client_cannot_access_other_client_goal():
    client_a = User.objects.create_user(username="client_a", password="pw")
    client_b = User.objects.create_user(username="client_b", password="pw")
    UserProfile.objects.create(user=client_a, role=Role.CLIENT)
    UserProfile.objects.create(user=client_b, role=Role.CLIENT)

    goal_b = Goal.objects.create(
        client=client_b,
        title="Retirement",
        target_amount=Decimal("5000000.00"),
        current_amount=Decimal("500000.00"),
        monthly_contribution=Decimal("20000.00"),
        expected_annual_return=Decimal("11.00"),
        target_year=2045,
    )

    api = APIClient()
    api.force_authenticate(user=client_a)

    list_resp = api.get("/api/portfolio/goals/")
    assert list_resp.status_code == 200
    assert list_resp.data == []

    detail_resp = api.get(f"/api/portfolio/goals/{goal_b.id}/")
    assert detail_resp.status_code == 404


@pytest.mark.django_db
def test_locked_plan_blocks_non_manager_edit_and_report_writes_csv(tmp_path):
    client = User.objects.create_user(username="investor_1", password="pw")
    advisor = User.objects.create_user(username="advisor_1", password="pw")
    UserProfile.objects.create(user=advisor, role=Role.ADVISOR)
    UserProfile.objects.create(user=client, role=Role.CLIENT, assigned_advisor=advisor)

    Holding.objects.create(
        client=client,
        symbol="NIFTYBEES",
        name="Nifty 50 ETF",
        asset_class="equity",
        units=Decimal("100.0000"),
        avg_cost=Decimal("240.00"),
    )
    plan = RecommendationPlan.objects.create(
        client=client,
        tier=RecommendationTier.LOCKED,
        equity_weight=Decimal("60.00"),
        mutual_fund_weight=Decimal("20.00"),
        debt_weight=Decimal("15.00"),
        cash_weight=Decimal("5.00"),
        is_locked=True,
    )

    api = APIClient()
    api.force_authenticate(user=advisor)
    patch_resp = api.patch(
        f"/api/portfolio/plans/{plan.id}/",
        {"notes": "Attempting edit on locked plan"},
        format="json",
    )
    assert patch_resp.status_code == 400

    run = write_portfolio_report(output_dir=tmp_path, period_key="2026-12")
    assert run.row_count == 1
    assert (tmp_path / "portfolio_summary_2026-12.csv").exists()