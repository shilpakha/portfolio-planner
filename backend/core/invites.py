"""The invite code people need to register. Admins create, replace and remove it."""
import secrets

from django.utils.crypto import constant_time_compare
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import InviteCode
from .users import IsAdmin

ONLY = 1  # There is a single code, always stored under this id.
LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # Leaves out lookalikes such as O and 0.


def _tidy(code):
    return "".join(character for character in code.upper() if character.isalnum())


def is_valid(code):
    current = InviteCode.objects.filter(pk=ONLY).first()
    return current is not None and constant_time_compare(_tidy(code), _tidy(current.code))


def _describe():
    current = InviteCode.objects.filter(pk=ONLY).first()
    return {"code": current.code if current else None}


class InviteCodeView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        return Response(_describe())

    def post(self, request):
        """Create a code. The previous one stops working."""
        letters = "".join(secrets.choice(LETTERS) for _ in range(8))
        InviteCode.objects.update_or_create(pk=ONLY, defaults={"code": f"{letters[:4]}-{letters[4:]}"})
        return Response(_describe(), status=status.HTTP_201_CREATED)

    def delete(self, request):
        InviteCode.objects.all().delete()
        return Response(_describe())
