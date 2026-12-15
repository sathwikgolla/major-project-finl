import json, time, secrets
from django.test import Client, override_settings
from django.db import transaction
from django.core.management.base import BaseCommand
from django.conf import settings
from django.contrib.auth import get_user_model
from Service_Provider.features import dataset, FIELDS, validate, np, pd
from Service_Provider.models import Version, Prediction
from Service_Provider.lifecycle import cached


class Command(BaseCommand):
    help = "Time local authenticated API requests inside a rolled-back transaction"

    @override_settings(ALLOWED_HOSTS=["testserver"])
    @transaction.atomic
    def handle(self, **kwargs):
        v = Version.objects.get(active=True)
        client = Client()
        user = get_user_model().objects.create_user(
            "benchmark-" + secrets.token_hex(6), is_staff=True
        )
        client.force_login(user)
        cached.cache_clear()
        samples = []
        for row in dataset().fillna("").to_dict("records"):
            row["ship_postal_code"] = str(row["ship_postal_code"]).removesuffix(".0")
            try:
                row = validate({k: str(row[k]) for k in FIELDS})
            except ValueError:
                continue
            start = time.perf_counter()
            r = client.post(
                "/api/predict/",
                row,
                content_type="application/json",
                REMOTE_ADDR="127.0.0.2",
            )
            elapsed = 1000 * (time.perf_counter() - start)
            if r.status_code != 200:
                raise RuntimeError(r.status_code)
            p = Prediction.objects.get(pk=r.json()["id"])
            samples.append(
                dict(
                    request_ms=elapsed,
                    load_ms=p.load_ms,
                    prediction_ms=p.predict_ms,
                    explanation_ms=p.explain_ms,
                )
            )
            if len(samples) == 30:
                break
        out = settings.RUN_DIR / str(v.pk)
        frame = pd.DataFrame(samples)
        frame.to_csv(out / "requests.csv", index=False)
        print(frame.describe(percentiles=[0.5, 0.95]).to_string())
        for url in [
            "/research/",
            f"/research/review/{p.pk}/",
            f"/research/plot/{v.pk}/summary/",
        ]:
            response = client.get(url)
            if response.status_code != 200:
                raise RuntimeError(url)
            if response.streaming:
                b"".join(response.streaming_content)
        transaction.set_rollback(True)
