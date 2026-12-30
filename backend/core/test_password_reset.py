from datetime import datetime, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from core import password_reset

User = get_user_model()
pytestmark = pytest.mark.django_db
NEW = "green-boat-harvest"


@pytest.fixture(autouse=True)
def user(monkeypatch):
    monkeypatch.setattr(password_reset, "FORGOT_SECONDS", 0)
    return User.objects.create_user(username="asha", email="asha@example.com", password="blue-kite-monsoon")


def post(path, address="1.1.1.1", **body):
    return APIClient().post(f"/api/auth/{path}/", body, format="json", headers={"X-Real-IP": address})


def link_parts():
    line = next(line for line in mail.outbox[-1].body.splitlines() if "#" in line)
    return dict(zip(("uid", "token"), line.split("#")[1].split("/")))


def test_reset_by_email(user):
    Token.objects.create(user=user)
    for _ in range(6):
        post("token", username="asha", password="wrong")
    assert post("password/forgot", email="ASHA@example.com").status_code == 200
    assert mail.outbox[0].to == ["asha@example.com"] and "asha" in mail.outbox[0].body
    parts = link_parts()
    weak = post("password/reset", **parts, password="12345678")
    assert weak.status_code == 400 and list(weak.data) == ["password"]
    assert post("password/reset", **parts, password=NEW).data == {"username": "asha"}
    assert not Token.objects.exists()  # signed out everywhere
    assert post("token", username="asha", password="blue-kite-monsoon").status_code == 400
    assert post("token", username="asha", password=NEW).status_code == 200
    again = post("password/reset", **parts, password="another-long-one")
    assert again.status_code == 400 and "already used" in str(again.data["detail"])


def test_unknown_email_gets_the_same_answer():
    known, unknown = (post("password/forgot", email=f"{name}@example.com") for name in ("asha", "nobody"))
    assert (known.status_code, known.data) == (unknown.status_code, unknown.data)
    assert len(mail.outbox) == 1


def test_failed_sending_gives_the_same_answer(monkeypatch):
    def fail(*args):
        raise OSError("mail server down")

    monkeypatch.setattr(password_reset, "send_mail", fail)
    assert post("password/forgot", email="asha@example.com").data == {"detail": password_reset.SENT}


def test_links_expire_and_cannot_be_swapped(user, monkeypatch):
    post("password/forgot", email=user.email)
    parts = link_parts()
    other = User.objects.create_user(username="other", email="o@example.com", password="x")
    swapped = {**parts, "uid": password_reset.urlsafe_base64_encode(str(other.pk).encode())}
    assert post("password/reset", **swapped, password=NEW).status_code == 400
    for uid in ("!!", "AAAA", "_w"):
        assert post("password/reset", uid=uid, token=parts["token"], password=NEW).status_code == 400
    later = datetime.now() + timedelta(minutes=61)
    monkeypatch.setattr(default_token_generator, "_now", lambda: later)
    assert post("password/reset", **parts, password=NEW).status_code == 400


def test_requests_are_limited():
    answers = [post("password/forgot", address=f"1.1.1.{n}", email="asha@example.com").status_code for n in range(4)]
    assert answers == [200, 200, 200, 429] and len(mail.outbox) == 3
    assert [post("password/reset", uid="x", token="x", password=NEW).status_code for _ in range(11)][-1] == 429


def test_unavailable_until_email_is_set_up(settings):
    settings.EMAIL_READY = False
    assert post("password/forgot", email="asha@example.com").status_code == 503
    assert not mail.outbox
