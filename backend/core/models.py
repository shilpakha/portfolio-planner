from django.db import models


class SignInAttempt(models.Model):
    """A recent failed sign-in. The username and address are stored only as hashes."""

    username_hash = models.CharField(max_length=64)
    address_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)


class InviteCode(models.Model):
    """The one code that lets people register. With no row, registration is closed."""

    code = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now=True)
