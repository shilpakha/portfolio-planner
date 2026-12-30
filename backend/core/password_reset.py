"""Forgot password: emails a one-time link that lets someone choose a new password."""
import logging
import time

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import serializers, status
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import SignInAttempt
from .sign_in import _address, _hash, limit_tries

logger = logging.getLogger(__name__)
User = get_user_model()

# Every request takes this long, so the timing doesn't reveal whether the email has an account.
FORGOT_SECONDS = 4
MAX_ACCOUNTS_PER_EMAIL = 5
SENT = "If that email has an account, a link to choose a new password is on its way."
BAD_LINK = "This link has expired or was already used. Please ask for a new one."

MESSAGE = """Hello {username},

Someone asked to reset the password for your Portfolio & Financial Planner account.
To choose a new password, open this link within one hour:

{link}

If this wasn't you, ignore this email. Your password stays the same.
"""


class ForgotSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)


class ResetSerializer(serializers.Serializer):
    uid = serializers.CharField(max_length=64)
    token = serializers.CharField(max_length=128)
    password = serializers.CharField(max_length=128, trim_whitespace=False)


def _send_links(email):
    for user in User.objects.filter(email__iexact=email, is_active=True).order_by("pk")[:MAX_ACCOUNTS_PER_EMAIL]:
        if not user.has_usable_password():
            continue
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        # After the '#', so the browser never sends the code to a server or another site.
        link = f"{settings.SITE_URL}/reset-password#{uid}/{default_token_generator.make_token(user)}"
        # Sent to the saved address, not the typed one, which could be a lookalike.
        send_mail(
            "Choose a new password",
            MESSAGE.format(username=user.get_username(), link=link),
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
        )


class ForgotPasswordView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        if not settings.EMAIL_READY:
            return Response(
                {"detail": "Password reset isn't available yet. Please contact the site owner."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        started = time.monotonic()
        limit_tries(f"forgot:{_address(request)}", 10)
        serializer = ForgotSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        limit_tries(f"forgot-email:{email.lower()}", 3)
        try:
            _send_links(email)
        except Exception:
            # Not shown to the visitor, because it would reveal that the account exists.
            logger.exception("A password reset email could not be sent.")
        time.sleep(max(0, FORGOT_SECONDS - (time.monotonic() - started)))
        return Response({"detail": SENT})


class ResetPasswordView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        limit_tries(f"reset:{_address(request)}", 10)
        serializer = ResetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        with transaction.atomic():
            try:
                pk = force_str(urlsafe_base64_decode(data["uid"]))
                # Locked, so the same link can't be used twice at once.
                user = User.objects.select_for_update().get(pk=pk, is_active=True)
            except (User.DoesNotExist, ValueError, OverflowError, ValidationError):
                user = None
            if user is None or not default_token_generator.check_token(user, data["token"]):
                raise serializers.ValidationError({"detail": BAD_LINK})
            try:
                validate_password(data["password"], user)
            except ValidationError as error:
                raise serializers.ValidationError({"password": error.messages}) from error
            user.set_password(data["password"])
            user.save(update_fields=["password"])
            Token.objects.filter(user=user).delete()
            # Let them sign in straight away, even after too many wrong guesses.
            SignInAttempt.objects.filter(username_hash=_hash(user.get_username().lower())).delete()
        return Response({"username": user.get_username()})
