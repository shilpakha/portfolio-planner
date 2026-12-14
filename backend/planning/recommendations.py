from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class AllocationWeights:
    equity: Decimal
    mutual_fund: Decimal
    debt: Decimal
    cash: Decimal

    def as_dict(self) -> dict[str, Decimal]:
        return {
            "equity": self.equity,
            "mutual_fund": self.mutual_fund,
            "debt": self.debt,
            "cash": self.cash,
        }


def _validate_hundred(weights: AllocationWeights) -> AllocationWeights:
    total = weights.equity + weights.mutual_fund + weights.debt + weights.cash
    if total != Decimal("100.00"):
        raise ValueError(f"Allocation weights must sum to 100.00%, got {total}%.")
    for field_name, val in weights.as_dict().items():
        if val < Decimal("0.00") or val > Decimal("100.00"):
            raise ValueError(f"{field_name} weight out of range [0, 100]: {val}")
    return weights


def generate_recommendation_weights(
    tier: str,
    risk_score: int,  # 1 (conservative) to 5 (aggressive)
    custom_weights: AllocationWeights | None = None,
    locked_weights: AllocationWeights | None = None,
) -> AllocationWeights:
    """Compute target allocation across equity, mutual_fund, debt, and cash for each tier."""
    clamped_risk = max(1, min(5, risk_score))

    if tier == "stock_only":
        # Higher risk allows more direct equity; conservative keeps a cash/liquidity buffer
        equity = Decimal("70.00") + Decimal((clamped_risk - 1) * 5)  # 70% to 90%
        cash = Decimal("100.00") - equity
        return _validate_hundred(
            AllocationWeights(
                equity=equity,
                mutual_fund=Decimal("0.00"),
                debt=Decimal("0.00"),
                cash=cash,
            )
        )

    if tier == "mutual_fund_only":
        mf = Decimal("65.00") + Decimal((clamped_risk - 1) * 5)  # 65% to 85%
        cash = Decimal("100.00") - mf
        return _validate_hundred(
            AllocationWeights(
                equity=Decimal("0.00"),
                mutual_fund=mf,
                debt=Decimal("0.00"),
                cash=cash,
            )
        )

    if tier == "combined":
        equity = Decimal("20.00") + Decimal((clamped_risk - 1) * 7)   # 20% to 48%
        mf = Decimal("25.00") + Decimal((clamped_risk - 1) * 5)       # 25% to 45%
        cash = Decimal("5.00")
        debt = Decimal("100.00") - (equity + mf + cash)
        return _validate_hundred(
            AllocationWeights(equity=equity, mutual_fund=mf, debt=debt, cash=cash)
        )

    if tier == "locked":
        if locked_weights is None:
            raise ValueError("locked_weights must be provided for the 'locked' tier.")
        return _validate_hundred(locked_weights)

    if tier == "customized":
        if custom_weights is None:
            raise ValueError("custom_weights must be provided for the 'customized' tier.")
        return _validate_hundred(custom_weights)

    raise ValueError(f"Unsupported recommendation tier: '{tier}'.")