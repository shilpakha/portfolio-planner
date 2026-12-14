from decimal import Decimal
import pytest

from planning.engines import project_goal, project_retirement
from planning.recommendations import AllocationWeights, generate_recommendation_weights


def test_goal_projection_positive_sip():
    result = project_goal(
        current_amount=Decimal("100000.00"),
        monthly_contribution=Decimal("15000.00"),
        target_amount=Decimal("2500000.00"),
        annual_return_pct=Decimal("12.00"),
        years_to_goal=7,
    )
    assert result.projected_corpus > Decimal("0.00")
    assert result.required_monthly_sip >= Decimal("0.00")


def test_retirement_projection():
    result = project_retirement(
        current_age=35,
        retirement_age=60,
        retirement_horizon_years=25,
        current_savings=Decimal("1500000.00"),
        monthly_investment=Decimal("25000.00"),
        annual_return_pct=Decimal("11.00"),
        desired_monthly_retirement_expense_today=Decimal("60000.00"),
        inflation_pct=Decimal("6.00"),
    )
    assert result.years_to_retirement == 25
    assert result.projected_corpus_at_retirement > Decimal("1500000.00")
    assert result.estimated_corpus_needed > Decimal("0.00")


def test_recommendation_tiers_sum_to_100():
    for tier in ("stock_only", "mutual_fund_only", "combined"):
        weights = generate_recommendation_weights(tier=tier, risk_score=3)
        total = weights.equity + weights.mutual_fund + weights.debt + weights.cash
        assert total == Decimal("100.00")

    custom = generate_recommendation_weights(
        tier="customized",
        risk_score=4,
        custom_weights=AllocationWeights(
            equity=Decimal("40.00"),
            mutual_fund=Decimal("30.00"),
            debt=Decimal("25.00"),
            cash=Decimal("5.00"),
        ),
    )
    assert custom.equity == Decimal("40.00")

    with pytest.raises(ValueError):
        generate_recommendation_weights(
            tier="customized",
            risk_score=4,
            custom_weights=AllocationWeights(
                equity=Decimal("50.00"),
                mutual_fund=Decimal("30.00"),
                debt=Decimal("10.00"),
                cash=Decimal("5.00"),
            ),
        )