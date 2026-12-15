from functools import lru_cache
import io, os, hmac, hashlib, joblib
from django.conf import settings
from django.db import transaction
from django.core.signing import salted_hmac
from .models import Version, Event, Prediction
from .features import FIELDS, SCHEMA
from .inference import score


def path(pk):
    return settings.MODEL_DIR / f"{int(pk)}.joblib"


def sign(data, pk):
    return salted_hmac(f"fraud-{pk}", data, algorithm="sha256").hexdigest()


@lru_cache(maxsize=3)
def cached(pk, digest, mtime, size):
    data = path(pk).read_bytes()
    if not hmac.compare_digest(digest, sign(data, pk)):
        raise ValueError("Artifact integrity failure")
    b = joblib.load(io.BytesIO(data))
    if b["schema"] != SCHEMA:
        raise ValueError("Feature schema mismatch")
    return b


def load(v):
    if not v or v.schema != SCHEMA:
        raise ValueError("No compatible version")
    info = path(v.pk).stat()
    return cached(v.pk, v.digest, info.st_mtime_ns, info.st_size)


def activate(pk, actor):
    with transaction.atomic():
        versions = list(Version.objects.select_for_update().order_by("id"))
        v = next((i for i in versions if i.pk == pk), None)
        if not v or v.state not in ("candidate", "approved"):
            raise ValueError("No validated candidate")
        data = path(pk).read_bytes()
        if not hmac.compare_digest(sign(data, pk), v.digest):
            raise ValueError("Corrupt artifact")
        b = load(v)
        r = v.report
        if (
            r["comparison"]["Selected"]["validation_AP"]
            < float(os.getenv("MIN_AP", "0.45"))
            or r["malformed"]["errors"]
            or r["malformed"]["rejected"] != r["malformed"]["attempts"]
            or r["shap_max_error"] > 0.001
        ):
            raise ValueError("Acceptance checks failed")
        score(b, b["probe"])
        Version.objects.filter(active=True).update(active=False)
        Event.objects.create(
            actor=actor,
            action=(
                f"Approve and activate {pk}"
                if v.state == "candidate"
                else f"Rollback {pk}"
            ),
        )
        v.active = True
        v.state = "approved"
        v.save()


def verified():
    rows = []
    for p in Prediction.objects.filter(
        status__in=["fraud", "legitimate"]
    ).select_related("record"):
        r = p.review_set.order_by("-pk").first()
        if r and r.label is not None and r.evidence and r.decision == p.status:
            rows.append(
                dict({k: getattr(p.record, k) for k in FIELDS}, Label=int(r.label))
            )
    return rows


def train(actor, use_feedback=False):
    from django.core.files import locks

    settings.MODEL_DIR.mkdir(parents=True, exist_ok=True)
    with (settings.MODEL_DIR / "training.lock").open("a+b") as lock:
        if not locks.lock(lock, locks.LOCK_EX | locks.LOCK_NB):
            raise ValueError("Training already running")
        try:
            v = Version.objects.create(schema=SCHEMA)
            Event.objects.create(actor=actor, action=f"Train {v.pk}")
            try:
                from .experiments import run
                from .features import dataset

                rows = verified() if use_feedback else []
                if use_feedback and len(rows) < int(os.getenv("MIN_FEEDBACK", "1")):
                    raise ValueError("Insufficient feedback")
                b, r = run(settings.RUN_DIR / str(v.pk), rows)
                if use_feedback and not r["feedback"]:
                    raise ValueError("No independent feedback")
                r["artifact"] = path(v.pk).name
                probe = dataset().iloc[1].to_dict()
                probe["ship_postal_code"] = str(probe["ship_postal_code"]).removesuffix(
                    ".0"
                )
                b["probe"] = {k: str(probe[k]) for k in FIELDS}
                buf = io.BytesIO()
                joblib.dump(b, buf, compress=3)
                data = buf.getvalue()
                dest = path(v.pk)
                tmp = dest.with_suffix(".tmp")
                tmp.write_bytes(data)
                tmp.replace(dest)
                v.digest = sign(data, v.pk)
                v.report = r
                v.state = "candidate"
                v.save()
                return v
            except Exception as exc:
                v.state = "failed"
                v.error = type(exc).__name__
                v.save()
                raise
        finally:
            locks.unlock(lock)
