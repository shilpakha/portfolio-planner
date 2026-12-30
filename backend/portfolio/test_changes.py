"""Who can edit, delete and lock existing records."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from portfolio.models import Goal, Holding, RecommendationPlan, Role, UserProfile

User = get_user_model()
pytestmark = pytest.mark.django_db


def person(name, role=Role.CLIENT, advisor=None):
    user = User.objects.create_user(username=name, password="x")
    UserProfile.objects.create(user=user, role=role, assigned_advisor=advisor)
    api = APIClient()
    api.force_authenticate(user=user)
    return user, api


@pytest.fixture
def records():
    advisor, advisor_api = person("advisor", Role.ADVISOR)
    client, client_api = person("client", advisor=advisor)
    return {
        "client": client_api,
        "advisor": advisor_api,
        "manager": person("manager", Role.MANAGER)[1],
        "stranger": person("stranger")[1],
        "other advisor": person("other", Role.ADVISOR)[1],
        "holdings": Holding.objects.create(client=client, symbol="A", name="A", asset_class="equity", units=1, avg_cost=1),
        "goals": Goal.objects.create(client=client, title="Home", target_amount=10, target_year=2031),
        "plans": RecommendationPlan.objects.create(client=client, tier="combined", equity_weight=100),
    }


CHANGES = {"holdings": {"units": "5"}, "goals": {"title": "Car"}, "plans": {"equity_weight": "60", "cash_weight": "40"}}


@pytest.mark.parametrize("kind", CHANGES)
def test_edit_and_delete(records, kind):
    url = f"/api/portfolio/{kind}/{records[kind].pk}/"
    for who in ("stranger", "other advisor"):
        assert records[who].patch(url, CHANGES[kind], format="json").status_code == 404
        assert records[who].delete(url).status_code == 404
    for who in ("client", "advisor", "manager"):
        assert records[who].patch(url, CHANGES[kind], format="json").status_code == 200
    # A record can't be handed to someone else.
    assert records["client"].patch(url, {"client": 1, "client_id": 1}, format="json").data["client_username"] == "client"
    assert records["client"].delete(url).status_code == 204
    assert records["client"].get(url).status_code == 404


def test_locked_plans(records):
    url = f"/api/portfolio/plans/{records['plans'].pk}/"
    assert records["client"].patch(url, {"is_locked": True}, format="json").status_code == 403
    assert records["manager"].patch(url, {"is_locked": True}, format="json").status_code == 200
    for who in ("client", "advisor"):
        assert records[who].patch(url, {"is_locked": False}, format="json").status_code == 403
        assert records[who].delete(url).status_code == 403
    assert records["manager"].patch(url, CHANGES["plans"], format="json").status_code == 400
    assert records["manager"].patch(url, {"is_locked": False}, format="json").status_code == 200
    assert records["client"].patch(url, CHANGES["plans"], format="json").status_code == 200
