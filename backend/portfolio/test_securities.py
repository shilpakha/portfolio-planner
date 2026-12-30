import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from portfolio import securities

URL = "/api/portfolio/securities/"
COMPANIES = ["SYMBOL,NAME OF COMPANY, SERIES", "RELIANCE,Reliance Industries Limited,EQ", "RPOWER,Reliance Power Limited,EQ",
             "TATASTEEL,Tata Steel Limited,EQ", "M&M,Mahindra & Mahindra Limited,EQ"]
ETFS = ["Symbol,Underlying Asset,SecurityName", "NIFTYBEES,Nifty 50,X", "JUNIORBEES,Nippon India ETF Junior BeES,Y"]
FUNDS = ["Scheme Code;a;b;Scheme Name;Plan;Option;Net Asset Value;Date", "", "Some AMC",
         "1;I;-;Flexi Fund;Direct Plan;Growth;10;29-Dec-2026", "2;I;-;Closed Fund;Direct Plan;Growth;10;02-Jul-2018"]


@pytest.fixture
def api(db, monkeypatch):
    securities._lists.clear()
    files = {securities.COMPANIES: COMPANIES, securities.ETFS: ETFS, securities.AMFI: FUNDS}
    monkeypatch.setattr(securities, "_download", files.__getitem__)
    api = APIClient()
    api.force_authenticate(get_user_model().objects.create_user("asha", password="x"))
    yield api
    securities._lists.clear()


def find(api, text, kind="equity"):
    return [row["symbol"] for row in api.get(URL, {"asset_class": kind, "q": text}).data["results"]]


def test_search(api):
    assert find(api, "reliance") == ["RELIANCE", "RPOWER"]
    assert find(api, "steel tata") == ["TATASTEEL"]
    assert find(api, "m&m") == ["M&M"]
    assert find(api, "nothing here") == []
    assert find(api, "") == ["RELIANCE"]
    etf = api.get(URL, {"asset_class": "equity", "q": "niftybees"}).data
    assert etf == {"results": [{"symbol": "NIFTYBEES", "name": "Nifty 50 ETF", "type": "ETF"}], "total": 6}


def test_funds_leave_out_closed_ones(api):
    assert find(api, "fund", "mutual_fund") == ["1"]
    row = api.get(URL, {"asset_class": "mutual_fund", "q": "flexi"}).data["results"][0]
    assert row["name"] == "Flexi Fund - Direct Plan - Growth"


def test_list_is_kept_when_a_later_download_fails(api, monkeypatch):
    def fail(url):
        raise OSError("offline")

    find(api, "tata")
    monkeypatch.setattr(securities, "_download", fail)
    monkeypatch.setattr(securities, "KEEP_FOR", -1)
    assert find(api, "tata") == ["TATASTEEL"]
    securities._lists.clear()
    assert api.get(URL, {"asset_class": "equity"}).status_code == 503


def test_needs_sign_in_and_a_known_kind(api):
    assert APIClient().get(URL).status_code == 401
    assert api.get(URL, {"asset_class": "cash"}).status_code == 400
