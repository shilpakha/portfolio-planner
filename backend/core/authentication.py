from datetime import timedelta

from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed

SIGN_IN_LASTS = timedelta(hours=12)


class ExpiringTokenAuthentication(TokenAuthentication):
    def authenticate_credentials(self, key):
        user, token = super().authenticate_credentials(key)
        if token.created <= timezone.now() - SIGN_IN_LASTS:
            raise AuthenticationFailed("Your sign-in has expired. Please sign in again.")
        return user, token
