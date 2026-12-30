import pytest


@pytest.fixture(autouse=True)
def quick_password_hashing(settings):
    """The live site's hashing is slow on purpose. Tests sign in often, so they use a quick one."""
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
