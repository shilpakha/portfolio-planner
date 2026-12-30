"""Lets the website send password reset emails from a Gmail account. Run: python setup_email.py

Needs a Gmail "app password" from https://myaccount.google.com/apppasswords
Nothing you type is stored on this computer.
"""
import smtplib
import subprocess
import sys
from email.message import EmailMessage
from getpass import getpass

from setup_database import VERCEL


def save(name, value):
    command = [name if part == "DATABASE_URL" else part for part in VERCEL]
    saved = subprocess.run(command, input=value, text=True, encoding="utf-8", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if saved.returncode:
        sys.exit(f"{saved.stdout.replace(value, '[hidden]')}\nVercel did not accept it. If you are signed out, "
                 "run 'npx.cmd vercel login', then run this again.")


def main():
    address = input("Gmail address to send from: ").strip()
    if "@" not in address:
        sys.exit("That isn't an email address.")
    # Google shows the app password in groups of four, with spaces that aren't part of it.
    password = "".join(getpass("App password (hidden; right-click to paste): ").split())
    if len(password) != 16 or not (password.isascii() and password.isalpha()):
        sys.exit(f"An app password is 16 letters, but this was {len(password)} characters. "
                 "It isn't your normal Gmail password. Create one at https://myaccount.google.com/apppasswords")

    print("\n1. Sending a test email to yourself")
    message = EmailMessage()
    message["Subject"] = "Portfolio Planner can send email"
    message["From"] = message["To"] = address
    message.set_content("This is a test. Password reset emails will come from this address.")
    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as server:
            server.starttls()
            server.login(address, password)
            server.send_message(message)
    except (smtplib.SMTPAuthenticationError, smtplib.SMTPServerDisconnected):
        # Gmail sometimes hangs up instead of saying the login is wrong.
        sys.exit("Google refused the address or app password. Check both, then run this again.")
    except (OSError, smtplib.SMTPException) as error:
        sys.exit(f"Could not send the email: {error}")

    print("2. Saving the settings to Vercel")
    save("EMAIL_USER", address)
    save("EMAIL_APP_PASSWORD", password)
    print("\nAll done. The website starts using them after its next deployment.")


if __name__ == "__main__":
    main()
