from django.core.management.base import BaseCommand
from django.test import Client, override_settings
from django.contrib.auth import get_user_model
from django.db import transaction
import json, secrets
from django.conf import settings
from Service_Provider.models import Version, Prediction
from Service_Provider.features import FIELDS, dataset


class Command(BaseCommand):
    help = "Local defensive API checks with rollback"

    @override_settings(ALLOWED_HOSTS=["testserver"])
    @transaction.atomic
    def handle(self, **opts):
        v = Version.objects.get(active=True)
        user = get_user_model().objects.create_user(
            "check-" + secrets.token_hex(6), is_staff=True
        )
        client = Client(raise_request_exception=False)
        client.force_login(user)
        d = {k: str(dataset().iloc[1][k]) for k in FIELDS}
        d["ship_postal_code"] = d["ship_postal_code"].removesuffix(".0")
        cases = {
            "valid": d,
            "duplicate": d,
            "unknown": dict(d, Category="unseen"),
            "extreme": dict(d, Amount="10000000"),
            "optional blank": dict(d, Style=""),
            "missing": {},
            "negative": dict(d, Amount=-3),
            "bad quantity": dict(d, Qty="1.5"),
            "invalid date": dict(d, PDate="2022-15-35"),
            "bad type": dict(d, Category=[]),
            "malformed": "{",
            "invalid schema": dict(d, Label=1),
        }
        codes = {}
        for name, row in cases.items():
            r = client.post(
                "/api/predict/",
                row,
                content_type="application/json",
                REMOTE_ADDR="127.0.0.3",
            )
            codes[name] = r.status_code
        results = dict(
            status=codes,
            application_error_rate=sum(v >= 500 for v in codes.values()) / len(codes),
            rejection_rate=sum(v == 400 for v in codes.values()) / len(codes),
            distinct_records=Prediction.objects.filter(
                owner=None, token__isnull=False
            ).count(),
        )
        print(results)
        (settings.RUN_DIR / str(v.pk) / "api_checks.json").write_text(
            json.dumps(results, indent=2)
        )
        transaction.set_rollback(True)
