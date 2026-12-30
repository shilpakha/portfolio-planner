"""Sign-in with a limit on repeated wrong passwords."""
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.serializers import AuthTokenSerializer
from rest_framework.exceptions import Throttled
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import SignInAttempt

WINDOW = timedelta(minutes=15)
MAX_PER_USERNAME_AND_ADDRESS = 5
MAX_PER_ADDRESS = 20
MAX_PER_USERNAME = 50  # High, so a stranger can't easily lock someone out.


def _hash(value):
    return salted_hmac("core.sign-in-attempt", value, algorithm="sha256").hexdigest()


def _address(request):
    # Vercel sets this header itself and overwrites anything the visitor sends.
    return request.headers.get("X-Real-IP") or request.META.get("REMOTE_ADDR", "")


def limit_tries(kind, most):
    """Refuse when `kind` has been tried more than `most` times in the last 15 minutes."""
    now = timezone.now()
    SignInAttempt.objects.filter(created_at__lt=now - WINDOW).delete()
    key = _hash(kind)
    attempt = SignInAttempt.objects.create(username_hash=_hash("not-a-sign-in"), address_hash=key)
    if SignInAttempt.objects.filter(address_hash=key, created_at__gte=now - WINDOW).count() > most:
        attempt.delete()  # Refused tries don't extend the wait.
        raise Throttled(detail="Too many tries. Please wait 15 minutes and try again.")


class SignInView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        username = str(request.data.get("username", "")).strip().lower()
        now = timezone.now()
        SignInAttempt.objects.filter(created_at__lt=now - WINDOW).delete()

        # Counted before the password is checked, so guesses sent at the same time count too.
        attempt = SignInAttempt.objects.create(
            username_hash=_hash(username), address_hash=_hash(_address(request))
        )
        recent = SignInAttempt.objects.filter(created_at__gte=now - WINDOW)
        same_username = recent.filter(username_hash=attempt.username_hash)
        same_address = recent.filter(address_hash=attempt.address_hash)
        same_both = same_username.filter(address_hash=attempt.address_hash)
        if (
            same_both.count() > MAX_PER_USERNAME_AND_ADDRESS
            or same_address.count() > MAX_PER_ADDRESS
            or same_username.count() > MAX_PER_USERNAME
        ):
            attempt.delete()  # Refused tries don't extend the wait.
            raise Throttled(detail="Too many failed sign-ins. Please wait 15 minutes and try again.")

        serializer = AuthTokenSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        same_both.delete()
        with transaction.atomic():
            # A new code each time, so an old or leaked one stops working.
            type(user).objects.select_for_update().get(pk=user.pk)
            Token.objects.filter(user=user).delete()
            token = Token.objects.create(user=user)
        return Response({"token": token.key})
