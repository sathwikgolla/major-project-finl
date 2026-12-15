import csv, json, io, hashlib, time
from django.core.cache import cache
from django.db import transaction, IntegrityError
from django.http import JsonResponse, HttpResponse

from django.views.decorators.http import require_http_methods
from Remote_User.models import fraud_detection, ClientRegister_Model
from .features import validate
from .models import Prediction, Version, Event
from .lifecycle import load
from .inference import score


def limited(request, scope):
    key = f"{scope}:{request.META.get('REMOTE_ADDR')}:{int(time.time()//60)}"
    cache.add(key, 0, 65)
    return cache.incr(key) > (10 if scope in ["login", "register"] else 60)


def public(p):
    return dict(
        id=p.pk,
        version=p.version_id,
        experimental_score=round(p.score, 4),
        category=p.band,
        predicted_fraud=p.flag,
        unusual=p.unusual,
        action="Request review" if p.priority else "Routine monitoring",
        status=p.status,
    )


def submit(request, rows):
    start = time.perf_counter()
    if not isinstance(rows, list) or not 1 <= len(rows) <= 50:
        raise ValueError("Submit 1 to 50 transactions")
    data = [validate(row) for row in rows]
    owner = None if request.user.is_staff else request.session.get("userid")
    actor = f"staff:{request.user.pk}" if owner is None else f"user:{owner}"
    v = Version.objects.filter(active=True).first()
    before = time.perf_counter()
    b = load(v)
    ms = 1000 * (time.perf_counter() - before)
    result = []
    for row in data:
        token = hashlib.sha256(
            json.dumps([actor, row], sort_keys=True).encode()
        ).hexdigest()
        p = Prediction.objects.filter(token=token).first()
        if not p:
            values = score(b, row)
            try:
                with transaction.atomic():
                    record = fraud_detection.objects.create(
                        **row,
                        Prediction=("" if values["flag"] else "No ")
                        + "Fraud Found in ECommerce Transaction",
                    )
                    p = Prediction.objects.create(
                        owner_id=owner,
                        record=record,
                        token=token,
                        version=v,
                        status="pending" if values["priority"] else "routine",
                        load_ms=ms,
                        **values,
                    )
                    Event.objects.create(actor=actor, action=f"Prediction {p.pk}")
                    p.total_ms = 1000 * (time.perf_counter() - start)
                    p.save(update_fields=["total_ms"])
            except IntegrityError:
                p = Prediction.objects.get(token=token)
        result.append(p)
        start = time.perf_counter()
        ms = 0
    return result


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate keys")
    return dict(pairs)


@require_http_methods(["GET", "POST"])
def api(request, kind, pk=None):
    staff = request.user.is_active and request.user.is_staff
    uid = request.session.get("userid")
    if not staff and not ClientRegister_Model.objects.filter(pk=uid).exists():
        return JsonResponse({"error": "Login required"}, status=403)
    if limited(request, "api"):
        return JsonResponse({"error": "Rate limited"}, status=429)
    if (kind in ["health", "status"]) != (request.method == "GET"):
        return HttpResponse(status=405)
    try:
        if kind == "health":
            v = Version.objects.filter(active=True).first()
            if not v:
                raise OSError()
            load(v)
            return JsonResponse(dict(ready=True, version=v.pk))
        if kind == "status":
            qs = (
                Prediction.objects.all()
                if staff
                else Prediction.objects.filter(owner_id=uid)
            )
            p = qs.filter(pk=pk).first()
            return JsonResponse(public(p) if p else {}, status=200 if p else 404)
        if kind == "csv":
            if not staff:
                return HttpResponse(status=403)
            f = request.FILES.get("file")
            if not f or not f.name.lower().endswith(".csv") or f.size > 524288:
                raise ValueError()
            reader = csv.reader(io.StringIO(f.read().decode("utf-8-sig")), strict=True)
            header = next(reader)
            if len(header) != len(set(header)):
                raise ValueError()
            rows = []
            for row in reader:
                if len(row) != len(header) or len(rows) >= 50:
                    raise ValueError()
                rows.append(dict(zip(header, row)))
        else:
            if request.content_type != "application/json" or len(request.body) > 524288:
                raise ValueError()
            item = json.loads(request.body, object_pairs_hook=unique)
            rows = [item] if kind == "predict" else item
        if not Version.objects.filter(active=True).exists():
            raise OSError()
        predictions = submit(request, rows)
        results = [public(p) for p in predictions]
        if kind == "csv":
            response = HttpResponse(content_type="text/csv")
            response["Content-Disposition"] = 'attachment; filename="predictions.csv"'
            response["X-Processed"] = str(len(results))
            response["X-Flagged"] = str(sum(r["predicted_fraud"] for r in results))
            writer = csv.DictWriter(response, fieldnames=["row", *results[0]])
            writer.writeheader()
            for i, r in enumerate(results, 1):
                writer.writerow(dict(row=i, **r))
            return response
        return JsonResponse(
            results[0]
            if kind == "predict"
            else dict(
                count=len(results),
                flagged=sum(r["predicted_fraud"] for r in results),
                results=results,
            )
        )
    except (
        ValueError,
        UnicodeError,
        csv.Error,
        StopIteration,
        RecursionError,
        OverflowError,
    ):
        return JsonResponse(
            {"error": "Invalid transaction, file or schema"}, status=400
        )
    except OSError:
        return JsonResponse({"ready": False}, status=503)
