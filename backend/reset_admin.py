"""Shows the website's admin usernames and sets a new password. Run: python reset_admin.py [address]

For when the admin login is forgotten. Needs the database password.
Nothing you type is stored on this computer.
"""
import sys
from getpass import getpass

from setup_database import connect


def choose(admins):
    print("\nAdmin accounts:")
    for admin in admins:
        print(f"  {admin.get_username()}  ({admin.email or 'no email'})")
    if len(admins) == 1:
        return admins[0]
    name = input("Which one? Type its username: ").strip()
    return next((admin for admin in admins if admin.get_username() == name), None) or sys.exit("No admin has that username.")


def ask_password(user):
    from django.contrib.auth.password_validation import validate_password
    from django.core.exceptions import ValidationError

    while True:
        password = getpass("New website password (hidden as you type): ")
        try:
            if any(ord(character) < 32 for character in password):
                raise ValidationError("The paste didn't work. Type it, or right-click to paste.")
            validate_password(password, user)
        except ValidationError as error:
            print(" ".join(error.messages))
            continue
        if getpass("Same password again: ") == password:
            return password
        print("Those didn't match. Try again.")


def ask_email(user):
    from django.core.exceptions import ValidationError
    from django.core.validators import validate_email

    while True:
        email = input(f"Email for 'Forgot your password?' (Enter to keep {user.email or 'none'}): ").strip()
        if not email:
            return user.email
        try:
            validate_email(email)
            return email
        except ValidationError:
            print("That isn't an email address.")


def main():
    connect()

    from django.contrib.auth import get_user_model
    from django.db import transaction
    from rest_framework.authtoken.models import Token

    from core.models import SignInAttempt

    admins = list(get_user_model().objects.filter(is_superuser=True).order_by("username"))
    if not admins:
        sys.exit("There is no admin account. Run setup_database.py to create one.")
    user = choose(admins)
    user.set_password(ask_password(user))
    user.email = ask_email(user)
    with transaction.atomic():
        user.save(update_fields=["password", "email"])
        Token.objects.filter(user=user).delete()  # Sign out everywhere.
        SignInAttempt.objects.all().delete()  # Clears any wait from too many wrong guesses.
    print(f"\nAll done. Sign in to the website as: {user.get_username()}")


if __name__ == "__main__":
    main()
