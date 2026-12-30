"""Prepares the Supabase database for this app. Run: python setup_database.py [address]

Creates the tables, blocks Supabase's web API from reading them, creates your
login, and saves the connection to Vercel. Safe to run again.
Nothing you type is stored on this computer.
"""
import os
import subprocess
import sys
from getpass import getpass
from urllib.parse import quote, urlsplit

VERCEL = ["npx.cmd" if os.name == "nt" else "npx", "--yes", "vercel", "env", "add", "DATABASE_URL",
          "--environment", "production", "--type", "secret", "--project", "portfolio-planner",
          "--scope", "meteam20", "--force", "--confirm-name", "DATABASE_URL", "--yes"]


def build_url(address, password, port):
    """Put the password into Supabase's connection string, whatever characters it has."""
    parts = urlsplit(address.strip().replace("[YOUR-PASSWORD]", "x").replace("[YOUR-DATABASE-PASSWORD]", "x"))
    if parts.scheme not in ("postgres", "postgresql") or not (parts.hostname or "").endswith(".pooler.supabase.com"):
        raise ValueError
    return f"postgresql://{parts.username}:{quote(password, safe='')}@{parts.hostname}:{port}/postgres"


def lock_tables(connection):
    """Turn on row level security with no rules, so Supabase's web API can read nothing.

    This app connects as the tables' owner, which isn't affected.
    """
    with connection.cursor() as cursor:
        cursor.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
        tables = [row[0] for row in cursor.fetchall()]
        for table in tables:
            name = connection.ops.quote_name(table)
            cursor.execute(f"ALTER TABLE public.{name} ENABLE ROW LEVEL SECURITY")
        cursor.execute("SELECT count(*) FROM pg_tables WHERE schemaname = 'public' AND NOT rowsecurity")
        if cursor.fetchone()[0]:
            raise RuntimeError("Some tables could not be locked.")
    return len(tables)


def connect():
    """Ask for the address and password, and connect. Returns the password and the live site's address."""
    if len(sys.argv) > 1:
        address = sys.argv[1]
    else:
        print("In Supabase, click Connect and copy the 'Transaction pooler' connection string.")
        address = input("Paste it here: ")
    password = getpass("Database password (hidden; right-click to paste): ").strip()
    if any(ord(character) < 32 for character in password):
        sys.exit("The paste didn't work: Ctrl+V sent a control code instead. Run this again and right-click to paste.")
    if password.startswith(("postgres://", "postgresql://")):
        sys.exit("That was the address, not the password. Copy the database password and run this again.")
    print(f"Received {len(password)} characters.")
    try:
        # Port 5432 suits setup work. Port 6543 suits the many short connections from Vercel.
        os.environ["DATABASE_URL"] = build_url(address, password, 5432)
        live_url = build_url(address, password, 6543)
    except ValueError:
        sys.exit("That isn't a Supabase pooler address. It should contain '.pooler.supabase.com'.")
    if not password:
        sys.exit("The password is empty.")
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"

    import django
    from django.db import OperationalError, connection

    django.setup()
    try:
        connection.ensure_connection()
    except OperationalError as error:
        if "password authentication failed" in str(error):
            sys.exit("Supabase refused the password. Check it, or reset it in Supabase under Connect.")
        sys.exit(f"Could not connect: {str(error).replace(password, '[hidden]')}")

    return password, live_url


def main():
    password, live_url = connect()

    from django.core.management import call_command
    from django.db import connection

    print("\n1. Creating the tables")
    call_command("migrate", interactive=False)
    print(f"\n2. Locked {lock_tables(connection)} tables against Supabase's web API")

    from django.contrib.auth import get_user_model

    if get_user_model().objects.filter(is_superuser=True).exists():
        print("\n3. An administrator login already exists")
    else:
        print("\n3. Create your login for the website (the email is optional)")
        call_command("createsuperuser")

    print("\n4. Saving the connection to Vercel")
    saved = subprocess.run(VERCEL, input=live_url, text=True, encoding="utf-8", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if saved.returncode:
        message = saved.stdout.replace(live_url, "[hidden]").replace(password, "[hidden]")
        sys.exit(f"{message}\nVercel did not accept it. The database itself is ready. If you are signed out, "
                 "run 'npx.cmd vercel login', then run this again.")
    print("\nAll done.")


if __name__ == "__main__":
    main()
