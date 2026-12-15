"""Interactive password recovery for the owner of the local project."""

from getpass import getpass
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.contrib.sessions.models import Session
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from Remote_User.models import ClientRegister_Model


class Command(BaseCommand):
    requires_system_checks = []

    def handle(self, **options):
        db = settings.DATABASES["default"]
        lab = (
            db["ENGINE"] == "django.db.backends.sqlite3"
            and Path(db["NAME"]).name == "lab.sqlite3"
        )
        xampp = (
            db["ENGINE"] == "django.db.backends.mysql"
            and db["HOST"] == "127.0.0.1"
            and db["NAME"] == "a_multiperspective_fraud_detection"
            and (Path(settings.BASE_DIR) / ".private" / "xampp.json").exists()
        )
        if not (lab or xampp):
            raise CommandError("This command is for the local project only.")
        role = input("Choose 1 for Remote User or 2 for Service Provider: ").strip()
        if role not in ("1", "2"):
            raise CommandError("Select 1 or 2.")
        remote = role == "1"
        accounts = (
            ClientRegister_Model.objects.all()
            if remote
            else get_user_model().objects.filter(is_active=True, is_staff=True)
        )
        name = input("Username: ").strip()
        matches = list(accounts.filter(username=name)[:2]) if name else []
        if len(matches) != 1:
            raise CommandError(
                "No unique account matched. Check the username and role."
            )
        account = matches[0]
        while True:
            password = getpass("New password (8-128 characters): ")
            if not 8 <= len(password) <= 128 or not password.strip():
                self.stderr.write(
                    "Use 8-128 characters and include non-space characters."
                )
                continue
            try:
                validate_password(password, account)
            except ValidationError as exc:
                self.stderr.write(" ".join(exc.messages))
                continue
            if password == getpass("Repeat the new password: "):
                break
            self.stderr.write("Passwords did not match. Try again.")
        with transaction.atomic():
            if remote:
                account.password = make_password(password)
                ids = [
                    s.pk
                    for s in Session.objects.filter(expire_date__gt=timezone.now())
                    if s.get_decoded().get("userid") == account.pk
                ]
                Session.objects.filter(pk__in=ids).delete()
            else:
                account.set_password(password)
            account.save(update_fields=["password"])
        self.stdout.write("Password updated. Sign in with your new password.")
