import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from core.models import InviteCode
from portfolio.models import Holding

User = get_user_model()
pytestmark = pytest.mark.django_db
GOOD = {"invite_code": "K7QF-M2XP", "username": "asha", "email": "asha@example.com", "password": "blue-kite-monsoon"}


@pytest.fixture(autouse=True)
def invite_code():
    return InviteCode.objects.create(pk=1, code="K7QF-M2XP")


def register(**changes):
    return APIClient().post("/api/auth/register/", {**GOOD, **changes}, format="json")


def signed_in(token):
    api = APIClient()
    api.credentials(HTTP_AUTHORIZATION=f"Token {token}")
    return api


def test_register_then_sign_in_and_out():
    created = register()
    assert created.status_code == 201 and created.data["role"] == "client"
    assert signed_in(created.data["token"]).get("/api/auth/me/").data == {"username": "asha", "role": "client"}
    token = APIClient().post("/api/auth/token/", GOOD, format="json").data["token"]
    assert signed_in(token).post("/api/auth/logout/").status_code == 204
    assert signed_in(token).get("/api/auth/me/").status_code == 401


def test_nobody_can_register_with_extra_powers():
    register(role="admin", is_superuser=True, is_staff=True)
    user = User.objects.get()
    assert (user.is_superuser, user.is_staff, user.profile.role) == (False, False, "client")


def test_new_account_sees_only_its_own_records():
    owner = User.objects.create_user(username="owner", password="x")
    Holding.objects.create(client=owner, symbol="A", name="A", asset_class="equity", units=1, avg_cost=1)
    api = signed_in(register().data["token"])
    assert "owner" not in str(api.get("/api/portfolio/holdings/").data)
    assert api.get("/api/portfolio/holdings/").data in ([], {"count": 0, "next": None, "previous": None, "results": []})
    mine = {"symbol": "B", "name": "B", "asset_class": "equity", "units": "1", "avg_cost": "1", "client_id": owner.id}
    assert api.post("/api/portfolio/holdings/", mine, format="json").status_code == 201
    assert Holding.objects.get(symbol="B").client.username == "asha"


@pytest.mark.parametrize("change, field", [
    ({"username": "OWNER"}, "username"), ({"username": "a b"}, "username"), ({"invite_code": "WRONG"}, "invite_code"), ({"invite_code": ""}, "invite_code"), ({"username": ""}, "username"),
    ({"email": "nope"}, "email"), ({"password": "12345678"}, "password"), ({"password": "short"}, "password"),
])
def test_bad_details_are_explained(change, field):
    User.objects.create_user(username="owner", password="x")
    answer = register(**change)
    assert answer.status_code == 400 and list(answer.data) == [field]
    assert User.objects.count() == 1


def test_registering_is_limited():
    assert [register(username="a b").status_code for _ in range(10)] == [400] * 10
    assert register().status_code == 429
    assert APIClient().post("/api/auth/token/", GOOD, format="json").status_code == 400  # counted separately


def test_a_wrong_code_does_not_reveal_usernames():
    User.objects.create_user(username="owner", password="x")
    assert list(register(username="owner", invite_code="WRONG").data) == ["invite_code"]


def test_code_can_be_typed_loosely():
    assert register(invite_code=" k7qf m2xp ").status_code == 201


def test_admin_controls_the_code(invite_code):
    boss = APIClient()
    boss.force_authenticate(user=User.objects.create_superuser(username="boss", password="x"))
    assert boss.get("/api/invite-code/").data == {"code": "K7QF-M2XP"}
    new = boss.post("/api/invite-code/").data["code"]
    assert new != "K7QF-M2XP" and InviteCode.objects.count() == 1
    assert register().status_code == 400
    assert register(invite_code=new).status_code == 201
    assert boss.delete("/api/invite-code/").data == {"code": None}
    for code in (new, "", "-", "None"):
        assert register(username="later", invite_code=code).status_code == 400


def test_others_cannot_see_or_change_the_code():
    client = signed_in(register().data["token"])
    for api, refused in ((client, 403), (APIClient(), 401)):
        assert [getattr(api, m)("/api/invite-code/").status_code for m in ("get", "post", "delete")] == [refused] * 3
    assert InviteCode.objects.get().code == "K7QF-M2XP"
