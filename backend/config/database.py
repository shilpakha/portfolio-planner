from urllib.parse import unquote, urlsplit

from django.core.exceptions import ImproperlyConfigured


def parse_database_url(url):
    """Turn a Postgres connection string into Django's database settings."""
    try:
        parts = urlsplit(url.strip())
        port = parts.port or 5432
    except ValueError:
        parts = None
    # The address is left out of the message because it contains the password.
    if (
        parts is None
        or parts.scheme not in ("postgres", "postgresql")
        or not (parts.hostname and parts.username and parts.password)
    ):
        raise ImproperlyConfigured("DATABASE_URL is not a valid Postgres connection string.")
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(parts.path.lstrip("/")) or "postgres",
        "USER": unquote(parts.username),
        "PASSWORD": unquote(parts.password),
        "HOST": parts.hostname,
        "PORT": port,
        "OPTIONS": {"sslmode": "require", "connect_timeout": 10},
        # Supabase's transaction pooler can't keep a cursor open between queries.
        "DISABLE_SERVER_SIDE_CURSORS": True,
    }
