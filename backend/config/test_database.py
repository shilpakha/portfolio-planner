import pytest
from django.core.exceptions import ImproperlyConfigured

from config.database import parse_database_url
from setup_database import build_url

ADDRESS = "postgresql://postgres.abc:[YOUR-PASSWORD]@aws-1-ap-south-1.pooler.supabase.com:6543/postgres"


def test_password_with_special_characters_survives():
    password = "p@ss/w:rd#?%[1]"
    parsed = parse_database_url(build_url(ADDRESS, password, 6543))
    assert parsed["PASSWORD"] == password
    assert parsed["USER"] == "postgres.abc"
    assert parsed["HOST"] == "aws-1-ap-south-1.pooler.supabase.com"
    assert (parsed["PORT"], parsed["NAME"]) == (6543, "postgres")
    assert parsed["OPTIONS"]["sslmode"] == "require"


@pytest.mark.parametrize("url", ["", "secret-text", "mysql://u:secret-text@h/db", "postgresql://u:secret-text@h:bad/db"])
def test_bad_address_is_refused_without_showing_it(url):
    with pytest.raises(ImproperlyConfigured) as error:
        parse_database_url(url)
    assert "secret-text" not in str(error.value)


def test_setup_accepts_only_supabase():
    with pytest.raises(ValueError):
        build_url("postgresql://u:x@example.com/postgres", "x", 5432)
