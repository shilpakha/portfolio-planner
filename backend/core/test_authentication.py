from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from core.models import SignInAttempt
from portfolio.models import RecommendationPlan, Role, UserProfile

User = get_user_model()
pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return User.objects.create_user(username="asha", password="right-password")


def sign_in(password="right-password", username="asha", address="1.1.1.1"):
    return APIClient().post(
        "/api/auth/token/", {"username": username, "password": password}, format="json", headers={"X-Real-IP": address}
    )


def with_token(key):
    api = APIClient()
    api.credentials(HTTP_AUTHORIZATION=f"Token {key}")
    return api


def test_guessing_is_limited_then_allowed_again(user):
    assert [sign_in("wrong").status_code for _ in range(5)] == [400] * 5
    assert sign_in("wrong", username="ASHA").status_code == 429
    blocked = sign_in()
    assert blocked.status_code == 429 and "wait 15 minutes" in blocked.data["detail"]
    assert sign_in(address="2.2.2.2").status_code == 200  # the owner, elsewhere
    SignInAttempt.objects.update(created_at=timezone.now() - timedelta(minutes=16))
    assert sign_in().status_code == 200


def test_one_address_cannot_try_many_usernames(user):
    for number in range(20):
        assert sign_in("wrong", username=f"user{number}").status_code == 400
    assert sign_in("wrong", username="another").status_code == 429


def test_signing_in_clears_earlier_mistakes_and_hides_names(user):
    sign_in("wrong")
    assert "asha" not in str(SignInAttempt.objects.values_list())
    sign_in()
    assert not SignInAttempt.objects.exists()


def test_sign_in_expires_and_is_replaced(user):
    old = sign_in().data["token"]
    assert with_token(old).get("/api/portfolio/plans/").status_code == 200
    Token.objects.update(created=timezone.now() - timedelta(hours=12, minutes=1))
    expired = with_token(old).get("/api/portfolio/plans/")
    assert expired.status_code == 401 and "expired" in expired.data["detail"]
    goal = {"target_amount": "100000", "years_to_goal": 5}
    assert with_token(old).post("/api/planning/projections/goal/", goal, format="json").status_code == 200
    new = sign_in().data["token"]
    assert new != old
    assert with_token(new).get("/api/portfolio/plans/").status_code == 200
    assert with_token(old).get("/api/portfolio/plans/").status_code == 401


@pytest.mark.parametrize("role, locked, status", [
    (Role.CLIENT, True, 403), (Role.ADVISOR, True, 403), (Role.MANAGER, True, 204), (Role.CLIENT, False, 204),
])
def test_who_can_delete_a_plan(user, role, locked, status):
    person = user
    if role != Role.CLIENT:
        person = User.objects.create_user(username="staff", password="x")
        UserProfile.objects.create(user=person, role=role)
    UserProfile.objects.create(user=user, assigned_advisor=person if role == Role.ADVISOR else None)
    plan = RecommendationPlan.objects.create(client=user, tier="combined", equity_weight=Decimal("100"), is_locked=locked)
    api = APIClient()
    api.force_authenticate(user=person)
    assert api.delete(f"/api/portfolio/plans/{plan.id}/").status_code == status
    assert RecommendationPlan.objects.exists() is (status == 403)
