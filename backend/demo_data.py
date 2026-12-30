"""Adds three made-up clients to try the website with, or removes them.

Run:  python demo_data.py           to add them
      python demo_data.py remove    to delete them and everything recorded for them

Nobody can sign in as these clients. Managers and admins see them on the Portfolio page.
Needs the database password. Nothing you type is stored on this computer.
"""
import sys
from datetime import date
from decimal import Decimal

from setup_database import connect

# Shares: real NSE closing prices on the buying and selling dates. Fund and FD figures are made up.
# Each deal is (kind, date, units, price).
CLIENTS = {
    "demo_priya": {
        "age": 34, "monthly": 40000,
        "holdings": [
            ("RELIANCE", "Reliance Industries", "equity", None, [
                ("buy", date(2025, 1, 15), 100, "1252.20"), ("sell", date(2025, 6, 16), 40, "1437.80")]),
            ("SBIN", "State Bank of India", "equity", None, [
                ("buy", date(2025, 1, 15), 150, "753.70"), ("buy", date(2025, 9, 15), 50, "824.75")]),
            ("NIFTYBEES", "Nippon India Nifty 50 ETF", "equity", None, [
                ("buy", date(2025, 1, 15), 400, "259.58")]),
            ("122639", "Parag Parikh Flexi Cap Fund", "mutual_fund", None, [
                ("buy", date(2025, 1, 15), "1250.5", "86.40")]),
        ],
        "goals": [("Home down payment", 3000000, 650000, 25000, 11, 2030)],
        "plans": [("combined", 45, 35, 15, 5, False, "Demo plan: balanced growth")],
    },
    "demo_arjun": {
        "age": 45, "monthly": 60000,
        "holdings": [
            ("TCS", "Tata Consultancy Services", "equity", None, [
                ("buy", date(2025, 1, 15), 30, "4249.60"), ("buy", date(2026, 3, 16), 30, "2409.20")]),
            ("INFY", "Infosys", "equity", None, [("buy", date(2025, 6, 16), 80, "1623.80")]),
            ("GOLDBEES", "Nippon India Gold ETF", "equity", None, [
                ("buy", date(2025, 1, 15), 2000, "66.26"), ("sell", date(2026, 3, 16), 500, "127.22")]),
            ("120716", "UTI Nifty 50 Index Fund", "mutual_fund", None, [
                ("buy", date(2025, 9, 15), 600, "172.50")]),
        ],
        "goals": [("Daughter's college", 4000000, 900000, 30000, 10, 2032),
                  ("Retirement", 30000000, 4500000, 60000, 11, 2041)],
        "plans": [("customized", 50, 30, 10, 10, True, "Demo plan: locked after review")],
    },
    "demo_kavita": {
        "age": 58, "monthly": 20000,
        "holdings": [
            ("118825", "Mirae Asset Large Cap Fund", "mutual_fund", None, [
                ("buy", date(2025, 6, 16), 900, "124.30")]),
            ("FD-2028", "Bank fixed deposit", "debt", "106.90", [
                ("buy", date(2025, 12, 30), 5000, "100.00")]),
            # No dates, so no XIRR. No price either for the savings account.
            ("ITC", "ITC", "equity", None, (300, "412.65")),
            ("SAVINGS", "Savings account", "cash", None, (1, "150000.00")),
        ],
        "goals": [("Retirement income", 12000000, 8200000, 20000, 8, 2029)],
        "plans": [("mutual_fund_only", 0, 40, 45, 15, False, "Demo plan: lower risk")],
    },
}


def existing():
    """Demo clients already there. Stops if a real person has one of the names."""
    from django.contrib.auth import get_user_model

    users = list(get_user_model().objects.filter(username__in=CLIENTS))
    for user in users:
        if user.has_usable_password() or user.is_staff or user.is_superuser:
            sys.exit(f"'{user.get_username()}' is a real account, so nothing was changed.")
    return users


def remove():
    from django.db import transaction

    with transaction.atomic():
        users = existing()
        for user in users:
            user.delete()
    return len(users)


def add():
    from django.contrib.auth import get_user_model
    from django.db import transaction

    from portfolio import valuation
    from portfolio.models import Goal, Holding, RecommendationPlan, UserProfile

    with transaction.atomic():
        if existing():
            sys.exit("The demo clients are already there. To start again, run: python demo_data.py remove")
        for username, data in CLIENTS.items():
            user = get_user_model()(username=username)
            user.set_unusable_password()
            user.save()
            UserProfile.objects.update_or_create(
                user=user, defaults={"current_age": data["age"], "monthly_investment": data["monthly"]}
            )
            for symbol, name, asset_class, own_price, deals in data["holdings"]:
                holding = Holding(
                    client=user, symbol=symbol, name=name, asset_class=asset_class,
                    manual_price=own_price and Decimal(own_price), units=0, avg_cost=0,
                )
                if isinstance(deals, tuple):
                    holding.units, holding.avg_cost = deals[0], Decimal(deals[1])
                    holding.save()
                    continue
                holding.save()
                rows = [
                    holding.transactions.create(kind=kind, date=day, units=Decimal(units), price=Decimal(price))
                    for kind, day, units, price in deals
                ]
                holding.units, cost = valuation.position(rows)
                holding.avg_cost = valuation.money(cost / holding.units)
                holding.save()
            for title, target, current, monthly, rate, year in data["goals"]:
                Goal.objects.create(
                    client=user, title=title, target_amount=target, current_amount=current,
                    monthly_contribution=monthly, expected_annual_return=rate, target_year=year,
                )
            for tier, equity, funds, debt, cash, locked, notes in data["plans"]:
                RecommendationPlan.objects.create(
                    client=user, tier=tier, equity_weight=equity, mutual_fund_weight=funds,
                    debt_weight=debt, cash_weight=cash, is_locked=locked, notes=notes,
                )


def show():
    """Print each client's totals with the latest prices, to compare with the website."""
    from portfolio import prices, valuation
    from portfolio.models import Holding

    prices.refresh(Holding.objects.filter(client__username__in=CLIENTS))
    quotes = prices.saved_quotes()
    for username in CLIENTS:
        holdings = Holding.objects.filter(client__username=username).prefetch_related("transactions")
        total = valuation.summarise(holdings, quotes)
        print(f"  {username:12} invested {total['invested']:>12,}  market value {total['market_value']:>12,}"
              f"  gain {total['gain']:>11,}  XIRR {total['xirr']}%")


def main():
    removing = "remove" in sys.argv[1:]
    sys.argv = [argument for argument in sys.argv if argument != "remove"]
    connect()
    if removing:
        print(f"\nRemoved {remove()} demo clients.")
        return
    add()
    print("\nAdded three demo clients:")
    show()


if __name__ == "__main__":
    main()
