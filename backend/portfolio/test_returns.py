"""Prices, invested and market values, XIRR, and choosing a client."""
from datetime import date, timedelta
from decimal import Decimal
from urllib.error import HTTPError

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from portfolio import prices, valuation
from portfolio.models import Holding, Quote, Role, UserProfile

User = get_user_model()
TODAY = date(2026, 12, 30)
URL = "/api/portfolio/holdings/"


@pytest.fixture(autouse=True)
def fixed_day(monkeypatch):
    monkeypatch.setattr(valuation, "india_today", lambda: TODAY)
    monkeypatch.setattr(prices, "india_today", lambda: TODAY)


def person(name, role=Role.CLIENT, advisor=None):
    user = User.objects.create_user(username=name, password="x")
    UserProfile.objects.create(user=user, role=role, assigned_advisor=advisor)
    api = APIClient()
    api.force_authenticate(user=user)
    return user, api


@pytest.fixture
def api(db):
    return person("asha")[1]


def add(api, **changes):
    body = {"symbol": "ABC", "name": "Abc", "asset_class": "equity", "units": "10", "avg_cost": "100", **changes}
    return api.post(URL, body, format="json")


def deal(api, holding, kind, day, units, price):
    body = {"kind": kind, "date": day, "units": units, "price": price}
    return api.post(f"{URL}{holding}/transactions/", body, format="json")


def quote(price, symbol="ABC", kind="equity"):
    Quote.objects.create(key=f"{kind}:{symbol}", price=price, as_of=TODAY, checked_at=timezone.now())


def test_xirr_matches_microsofts_published_example():
    flows = [(date(2008, 1, 1), -10000), (date(2008, 3, 1), 2750), (date(2008, 10, 30), 4250),
             (date(2009, 2, 15), 3250), (date(2009, 4, 1), 2750)]
    assert valuation.xirr(flows) == pytest.approx(0.373362535, abs=1e-6)


def test_xirr_simple_and_impossible_cases():
    year = [(date(2025, 1, 1), -100), (date(2026, 1, 1), 110)]
    assert valuation.xirr(year) == pytest.approx(0.10)
    assert valuation.xirr(year[:1]) is None
    assert valuation.xirr([(date(2025, 1, 1), -100), (date(2026, 1, 1), 50)]) == pytest.approx(-0.5)
    assert valuation.xirr([(TODAY, -100), (TODAY, 120)]) is None
    assert valuation.xirr([(date(1970, 1, 1), -100), (TODAY, 5000)]) is not None


def test_values_with_a_price_and_buy_date(api):
    quote("121")
    row = add(api, buy_date="2024-12-30").data
    assert (row["cost_basis"], row["market_price"], row["market_value"], row["gain"]) == ("1000.00", 121, 1210, 210)
    assert row["xirr"] == Decimal("10.00")  # 21% over exactly two years
    assert [t["units"] for t in row["transactions"]] == ["10.0000"]


def test_without_price_or_date_nothing_is_made_up(api):
    row = add(api).data
    assert row["cost_basis"] == "1000.00" and row["market_value"] is row["gain"] is row["xirr"] is None
    quote("121")
    row = api.get(f"{URL}{row['id']}/").data
    assert row["market_value"] == 1210 and row["xirr"] is None


def test_own_price_wins_and_can_be_cleared(api):
    quote("121")
    pk = add(api, manual_price="150").data["id"]
    assert api.get(f"{URL}{pk}/").data["market_value"] == 1500
    cleared = api.patch(f"{URL}{pk}/", {"manual_price": None}, format="json").data
    assert cleared["market_value"] == 1210 and not cleared["price_is_manual"]


def test_buying_and_selling(api):
    quote("200")
    pk = add(api, buy_date="2024-01-01").data["id"]
    row = deal(api, pk, "buy", "2025-01-01", "10", "200").data
    assert (row["units"], row["avg_cost"], row["cost_basis"]) == ("20.0000", "150.00", "3000.00")
    row = deal(api, pk, "sell", "2026-01-01", "5", "250").data
    assert (row["units"], row["avg_cost"], row["cost_basis"], row["market_value"]) == ("15.0000", "150.00", "2250.00", 3000)
    flows = [(date(2024, 1, 1), -1000), (date(2025, 1, 1), -2000), (date(2026, 1, 1), 1250), (TODAY, 3000)]
    assert row["xirr"] == valuation.percent(valuation.xirr(flows))

    too_many = deal(api, pk, "sell", "2026-02-01", "99", "250")
    assert too_many.status_code == 400 and "more units" in str(too_many.data)
    assert deal(api, pk, "sell", "2023-01-01", "1", "1").status_code == 400  # before anything was bought
    assert deal(api, pk, "buy", "2027-01-01", "1", "1").status_code == 400
    assert deal(api, pk, "buy", "2026-01-01", "-1", "1").status_code == 400
    assert Holding.objects.get().units == 15 and Holding.objects.get().transactions.count() == 3

    first = row["transactions"][0]["id"]
    row = api.delete(f"{URL}{pk}/transactions/{first}/").data
    assert (row["units"], row["avg_cost"]) == ("5.0000", "200.00")
    assert api.delete(f"{URL}{pk}/transactions/{first}/").status_code == 404
    row = deal(api, pk, "sell", "2026-06-01", "5", "300").data
    assert (row["market_value"], row["cost_basis"]) == (0, "0.00") and row["xirr"] > 0


def test_units_come_from_transactions_once_dated(api):
    pk = add(api).data["id"]
    refused = deal(api, pk, "buy", "2025-01-01", "1", "1")
    assert refused.status_code == 400 and "already here" in str(refused.data)
    assert len(api.patch(f"{URL}{pk}/", {"buy_date": "2025-01-01"}, format="json").data["transactions"]) == 1
    assert api.patch(f"{URL}{pk}/", {"units": "99"}, format="json").status_code == 400
    assert api.patch(f"{URL}{pk}/", {"buy_date": "2025-01-01"}, format="json").status_code == 400
    assert api.patch(f"{URL}{pk}/", {"name": "New"}, format="json").status_code == 200


def test_others_cannot_touch_transactions(api, db):
    row = add(api, buy_date="2025-01-01").data
    stranger = person("stranger")[1]
    assert deal(stranger, row["id"], "buy", "2025-01-01", "1", "1").status_code == 404
    assert stranger.delete(f"{URL}{row['id']}/transactions/{row['transactions'][0]['id']}/").status_code == 404


def test_summary_covers_only_priced_holdings_and_own_clients(api):
    quote("121")
    add(api, buy_date="2024-12-30"), add(api, symbol="NOPRICE"), add(api)
    total = api.get("/api/portfolio/summary/").data[0]
    assert (total["invested"], total["market_value"], total["gain"], total["gain_percent"]) == (2000, 2420, 420, 21)
    assert (total["holdings"], total["without_price"], total["without_dates"], total["xirr"]) == (3, 1, 1, 10)
    assert person("stranger")[1].get("/api/portfolio/summary/").data == []
    boss = person("boss", Role.MANAGER)[1]
    assert [row["client_username"] for row in boss.get("/api/portfolio/summary/").data] == ["asha"]


def test_choosing_a_client(db):
    advisor, advisor_api = person("advisor", Role.ADVISOR)
    client, client_api = person("client", advisor=advisor)
    other, _ = person("other")
    names = lambda api: [row["username"] for row in api.get("/api/portfolio/clients/").data]
    assert names(advisor_api) == ["client"] and names(client_api) == []
    assert names(person("boss", Role.MANAGER)[1]) == ["advisor", "boss", "client", "other"]
    assert add(advisor_api, client_id=client.pk).data["client_username"] == "client"
    assert add(advisor_api, client_id=other.pk).status_code == 403
    assert add(advisor_api).status_code == 400
    assert add(advisor_api, client_id="abc").status_code == 400
    assert add(client_api, client_id=other.pk).data["client_username"] == "client"


NSE_FILE = ["SYMBOL, SERIES, DATE1, CLOSE_PRICE", "ABC, N1, 29-Dec-2026, 999.00", "ABC, EQ, 29-Dec-2026, 121.50", "BAD, EQ, 29-Dec-2026, -"]
AMFI_FILE = ["Scheme Code;ISIN Div Payout/ ISIN Growth;ISIN Div Reinvestment;Scheme Name;Plan;Option;Net Asset Value;Date",
             "", "123;INF1;-;Some; Fund;Growth;31.3614;29-Dec-2026", "124;INF2;-;Other;Direct;Growth;N.A.;29-Dec-2026"]


def test_prices_are_downloaded_once_and_skip_holidays(api, monkeypatch):
    asked = []

    def download(url):
        asked.append(url)
        if "30122026" in url:
            raise HTTPError(url, 404, "No file", {}, None)
        return AMFI_FILE if "amfi" in url else NSE_FILE

    monkeypatch.setattr(prices, "_download", download)
    add(api, symbol="abc "), add(api, symbol="BAD"), add(api, symbol="INF1", asset_class="mutual_fund")
    add(api, symbol="124", asset_class="mutual_fund"), add(api, symbol="CASH", asset_class="cash")
    assert api.post("/api/portfolio/prices/refresh/").data == {"updated": True}
    assert len(asked) == 3
    found = {row["symbol"]: row["market_price"] for row in api.get(URL).data}
    assert found == {"abc": Decimal("121.5"), "BAD": None, "INF1": Decimal("31.3614"), "124": None, "CASH": None}
    assert api.post("/api/portfolio/prices/refresh/").data == {"updated": False} and len(asked) == 3


def test_failed_download_keeps_the_last_price(api, monkeypatch):
    quote("121")
    Quote.objects.update(checked_at=timezone.now() - timedelta(days=2))
    add(api)

    def fail(url):
        raise OSError("offline")

    monkeypatch.setattr(prices, "_download", fail)
    assert api.post("/api/portfolio/prices/refresh/").data == {"updated": False}
    assert api.get(URL).data[0]["market_price"] == 121


def test_a_missing_symbol_keeps_its_earlier_price(api, monkeypatch):
    quote("121", symbol="GONE")
    Quote.objects.update(checked_at=timezone.now() - timedelta(days=2))
    add(api, symbol="GONE")
    monkeypatch.setattr(prices, "_download", lambda url: NSE_FILE)
    assert api.post("/api/portfolio/prices/refresh/").data == {"updated": False}
    saved = Quote.objects.get()
    assert saved.price == 121 and saved.checked_at > timezone.now() - timedelta(minutes=1)
