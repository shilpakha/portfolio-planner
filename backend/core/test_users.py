import pytest
from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from portfolio.models import Holding, Role, UserProfile

User = get_user_model()
pytestmark = pytest.mark.django_db
URL = "/api/users/"


def make(name, role=Role.CLIENT, **extra):
    user = User.objects.create_user(username=name, email=f"{name}@example.com", password="x")
    UserProfile.objects.create(user=user, role=role, **extra)
    return user


def api_for(user):
    api = APIClient()
    api.force_authenticate(user=user)
    return api


@pytest.fixture
def boss():
    return User.objects.create_superuser(username="boss", password="x")


def hold(user, symbol="A"):
    return Holding.objects.create(client=user, symbol=symbol, name="A", asset_class="equity", units=1, avg_cost=1)


@pytest.mark.parametrize("role", [Role.CLIENT, Role.ADVISOR, Role.MANAGER, None])
def test_only_admins_get_in(role):
    target = make("target")
    api = api_for(make("someone", role)) if role else APIClient()
    refused = 403 if role else 401
    assert api.get(URL).status_code == refused
    assert api.patch(f"{URL}{target.pk}/", {"role": "manager", "advisor": None}, format="json").status_code == refused
    assert api.delete(f"{URL}{target.pk}/", {"username": "target"}, format="json").status_code == refused
    assert User.objects.get(pk=target.pk).profile.role == "client"


def test_list(boss):
    asha = make("asha")
    hold(asha), hold(asha, "B")
    rows = api_for(boss).get(URL).data
    assert [(r["username"], r["role"], r["holdings"], r["goals"]) for r in rows] == [("asha", "client", 2, 0), ("boss", "admin", 0, 0)]
    assert "password" not in str(rows)


def test_assigning_an_advisor_gives_and_removes_access(boss):
    asha, ravi, api = make("asha"), make("ravi"), api_for(boss)
    hold(asha)
    seen = lambda: len(api_for(User.objects.get(pk=ravi.pk)).get("/api/portfolio/holdings/").data)
    change = lambda user, role, advisor=None: api.patch(f"{URL}{user.pk}/", {"role": role, "advisor": advisor}, format="json")
    assert change(asha, "client", ravi.pk).status_code == 400  # not an advisor yet
    assert change(ravi, "advisor").data["role"] == "advisor"
    assert change(asha, "client", ravi.pk).data["advisor"] == ravi.pk
    assert seen() == 1
    assert change(ravi, "client").status_code == 200
    assert UserProfile.objects.get(user=asha).assigned_advisor is None and seen() == 0


def test_admins_are_protected_and_cannot_be_made(boss):
    other, asha, api = make("other", Role.ADMIN), make("asha"), api_for(boss)
    for user in (boss, other):
        assert api.patch(f"{URL}{user.pk}/", {"role": "client", "advisor": None}, format="json").status_code == 403
        assert api.delete(f"{URL}{user.pk}/", {"username": user.username}, format="json").status_code == 403
    assert api.patch(f"{URL}{asha.pk}/", {"role": "admin", "advisor": None}, format="json").status_code == 400


def test_delete_needs_the_name_and_removes_only_that_person(boss):
    asha, ravi, api = make("asha"), make("ravi"), api_for(boss)
    hold(asha), hold(ravi)
    Token.objects.create(user=asha)
    assert api.delete(f"{URL}{asha.pk}/", {"username": "ravi"}, format="json").status_code == 400
    assert api.delete(f"{URL}{asha.pk}/", {"username": "asha"}, format="json").status_code == 204
    assert [h.client.username for h in Holding.objects.all()] == ["ravi"] and not Token.objects.exists()
    assert api.delete(f"{URL}{asha.pk}/", {"username": "asha"}, format="json").status_code == 404


def test_works_for_a_user_without_a_profile(boss):
    plain = User.objects.create_user(username="plain", password="x")
    assert api_for(boss).patch(f"{URL}{plain.pk}/", {"role": "advisor", "advisor": None}, format="json").data["role"] == "advisor"
