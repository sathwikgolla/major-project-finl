"""One-time local lab transfer into an empty migrated XAMPP database."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from django.conf import settings
from django.core import serializers
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from Service_Provider.lifecycle import load
from Service_Provider.models import Version


class Command(BaseCommand):
    help = "Copy lab accounts and research records to an empty local SQL installation."

    def handle(self, **options):
        if (
            connection.vendor != "mysql"
            or connection.settings_dict["HOST"] != "127.0.0.1"
        ):
            raise CommandError("Run in local SQL mode.")
        root = Path(settings.BASE_DIR)
        private = root / ".private"
        if not (private / "lab.sqlite3").is_file():
            raise CommandError("Missing source lab.")
        labels = ["auth.group", "auth.user", "Remote_User", "Service_Provider"]
        command = [
            sys.executable,
            "manage.py",
            "dumpdata",
            *labels,
            "--skip-checks",
            "--natural-foreign",
            "--verbosity",
            "0",
        ]
        payload = subprocess.check_output(
            command,
            cwd=root,
            env={**os.environ, "FRAUD_LOCAL": "1", "PYTHONIOENCODING": "utf-8"},
        ).decode("utf-8")
        raw = json.loads(payload)
        from django.apps import apps

        models = {apps.get_model(row["model"]) for row in raw}
        models.update(apps.get_app_config("Remote_User").get_models())
        models.update(apps.get_app_config("Service_Provider").get_models())
        models.update(apps.get_model(label) for label in labels[:2])
        if any(model.objects.exists() for model in models):
            raise CommandError("SQL target contains records. No changes made.")
        settings.MODEL_DIR.mkdir(parents=True, exist_ok=True)
        settings.RUN_DIR.mkdir(parents=True, exist_ok=True)
        with transaction.atomic():
            with connection.constraint_checks_disabled():
                for obj in serializers.deserialize("json", payload):
                    obj.save()
            connection.check_constraints()
            for version in Version.objects.exclude(digest=""):
                name = f"{version.pk}.joblib"
                dest = settings.MODEL_DIR / name
                if dest.exists() and dest.read_bytes() != (private / name).read_bytes():
                    raise CommandError("Conflicting model file.")
                if not dest.exists():
                    shutil.copy2(private / name, dest)
                load(version)
                source = root / "results" / str(version.pk)
                target = settings.RUN_DIR / str(version.pk)
                if source.is_dir() and not target.exists():
                    shutil.copytree(source, target)
            for row in raw:
                model = apps.get_model(row["model"])
                saved = model.objects.get(pk=row["pk"])
                actual = json.loads(
                    serializers.serialize(
                        "json", [saved], use_natural_foreign_keys=True
                    )
                )[0]
                if actual != row:
                    raise CommandError(
                        f"Failed verification for {row['model']} #{row['pk']}"
                    )
            self.stdout.write(f"Verified {len(raw)} records and signed artifacts.")
