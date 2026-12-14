from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _future_value_with_monthly_sip(
    present_value: Decimal,
    monthly_contribution: Decimal,
    annual_rate_pct: Decimal,
    years: int,
) -> Decimal:
    """Compound present_value and monthly contributions over `years` using monthly compounding."""
    if years <= 0:
        return _q2(present_value)

    months = years * 12
    monthly_rate = (annual_rate_pct / Decimal("100")) / Decimal("12")

    if monthly_rate == Decimal("0"):
        total = present_value + (monthly_contribution * Decimal(months))
        return _q2(total)

    growth_factor = (Decimal("1") + monthly_rate) ** months
    fv_pv = present_value * growth_factor
    fv_sip = monthly_contribution * ((growth_factor - Decimal("1")) / monthly_rate)
    return _q2(fv_pv + fv_sip)


@dataclass(frozen=True)
class GoalProjection:
    projected_corpus: Decimal
    target_amount: Decimal
    shortfall_or_surplus: Decimal
    required_monthly_sip: Decimal
    on_track: bool


def project_goal(
    current_amount: Decimal,
    monthly_contribution: Decimal,
    target_amount: Decimal,
    annual_return_pct: Decimal,
    years_to_goal: int,
) -> GoalProjection:
    """Project goal value at maturity and compute required monthly contribution to hit target."""
    projected = _future_value_with_monthly_sip(
        present_value=current_amount,
        monthly_contribution=monthly_contribution,
        annual_rate_pct=annual_return_pct,
        years=years_to_goal,
    )
    diff = _q2(projected - target_amount)

    if years_to_goal <= 0:
        req_sip = Decimal("0.00")
    else:
        months = years_to_goal * 12
        r = (annual_return_pct / Decimal("100")) / Decimal("12")
        growth = (Decimal("1") + r) ** months
        fv_current = current_amount * growth
        remaining_needed = max(Decimal("0.00"), target_amount - fv_current)

        if r == Decimal("0"):
            req_sip = remaining_needed / Decimal(months)
        else:
            req_sip = remaining_needed * (r / (growth - Decimal("1")))

    return GoalProjection(
        projected_corpus=projected,
        target_amount=_q2(target_amount),
        shortfall_or_surplus=diff,
        required_monthly_sip=_q2(req_sip),
        on_track=projected >= target_amount,
    )


@dataclass(frozen=True)
class RetirementProjection:
    years_to_retirement: int
    projected_corpus_at_retirement: Decimal
    estimated_corpus_needed: Decimal
    corpus_gap_or_surplus: Decimal
    estimated_monthly_income_in_retirement: Decimal


def project_retirement(
    current_age: int,
    retirement_age: int,
    retirement_horizon_years: int,
    current_savings: Decimal,
    monthly_investment: Decimal,
    annual_return_pct: Decimal,
    desired_monthly_retirement_expense_today: Decimal,
    inflation_pct: Decimal = Decimal("6.00"),
) -> RetirementProjection:
    """Project retirement readiness using inflation-adjusted post-retirement expenses."""
    years_to_retire = max(0, retirement_age - current_age)
    corpus_at_retire = _future_value_with_monthly_sip(
        present_value=current_savings,
        monthly_contribution=monthly_investment,
        annual_rate_pct=annual_return_pct,
        years=years_to_retire,
    )

    inflation_factor = (Decimal("1") + (inflation_pct / Decimal("100"))) ** years_to_retire
    monthly_expense_at_retire = desired_monthly_retirement_expense_today * inflation_factor

    # Present value of monthly expenses during retirement (conservatively modeled with real/low spread)
    post_retire_monthly_rate = max(
        Decimal("0.00"),
        ((annual_return_pct - inflation_pct) / Decimal("100")) / Decimal("12"),
    )
    retire_months = max(1, retirement_horizon_years * 12)

    if post_retire_monthly_rate == Decimal("0"):
        needed_corpus = monthly_expense_at_retire * Decimal(retire_months)
    else:
        discount_factor = (Decimal("1") + post_retire_monthly_rate) ** (-retire_months)
        needed_corpus = monthly_expense_at_retire * (
            (Decimal("1") - discount_factor) / post_retire_monthly_rate
        )

    # Approximate sustainable monthly withdrawal over retirement horizon
    if post_retire_monthly_rate == Decimal("0"):
        sustainable_monthly = corpus_at_retire / Decimal(retire_months)
    else:
        growth_retire = (Decimal("1") + post_retire_monthly_rate) ** retire_months
        sustainable_monthly = corpus_at_retire * (
            post_retire_monthly_rate * growth_retire
        ) / (growth_retire - Decimal("1"))

    return RetirementProjection(
        years_to_retirement=years_to_retire,
        projected_corpus_at_retirement=corpus_at_retire,
        estimated_corpus_needed=_q2(needed_corpus),
        corpus_gap_or_surplus=_q2(corpus_at_retire - needed_corpus),
        estimated_monthly_income_in_retirement=_q2(sustainable_monthly),
    )