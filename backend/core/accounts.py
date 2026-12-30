"""Creating an account, finding out who is signed in, and signing out."""
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.authtoken.models import Token
from rest_framework.exceptions import Throttled
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from portfolio.models import Role, UserProfile
from portfolio.permissions import get_user_role

from .models import SignInAttempt
from .sign_in import WINDOW, _address, _hash

User = get_user_model()

MAX_REGISTRATIONS_PER_ADDRESS = 10  # Includes tries refused for a taken name or weak password.
USERNAME_TAKEN = {"username": ["That username is taken. Please choose another."]}


def describe(user):
    return {"username": user.username, "role": get_user_role(user)}


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(min_length=3, max_length=30, validators=[User.username_validator])
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(max_length=128, trim_whitespace=False)

    def validate(self, data):
        if User.objects.filter(username__iexact=data["username"]).exists():
            raise serializers.ValidationError(USERNAME_TAKEN)
        try:
            validate_password(data["password"], User(username=data["username"], email=data["email"]))
        except ValidationError as error:
            raise serializers.ValidationError({"password": error.messages}) from error
        return data


class RegisterView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        now = timezone.now()
        SignInAttempt.objects.filter(created_at__lt=now - WINDOW).delete()
        # Prefixed, so registering and signing in are counted separately.
        attempt = SignInAttempt.objects.create(
            username_hash=_hash("register"), address_hash=_hash(f"register:{_address(request)}")
        )
        recent = SignInAttempt.objects.filter(address_hash=attempt.address_hash, created_at__gte=now - WINDOW)
        if recent.count() > MAX_REGISTRATIONS_PER_ADDRESS:
            attempt.delete()
            raise Throttled(detail="Too many tries. Please wait 15 minutes and try again.")

        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                user = User.objects.create_user(**serializer.validated_data)
                # Always a client: only an admin can give someone a higher role.
                UserProfile.objects.create(user=user, role=Role.CLIENT)
                token = Token.objects.create(user=user)
        except IntegrityError as error:
            raise serializers.ValidationError(USERNAME_TAKEN) from error
        return Response({"token": token.key, **describe(user)}, status=status.HTTP_201_CREATED)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(describe(request.user))


class SignOutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
