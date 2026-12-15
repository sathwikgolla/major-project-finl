import pandas as pd
import numpy as np
from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpResponse, FileResponse, Http404
from django.shortcuts import redirect, render, get_object_or_404
from django.db import transaction
from django.db.models import Count
from django.views.decorators.http import require_POST
from .models import Version, Prediction, Review, Event
from .lifecycle import activate, train, load
from .features import FIELDS, features
from .inference import alternative
from .monitor import drift

staff = staff_member_required(login_url="serviceproviderlogin")
PLOTS = "comparison confusion ROC PR learning importance summary waterfall calibration anomaly drift cost robustness latency".split()


def raw(p):
    return {k: getattr(p.record, k) for k in FIELDS}


@staff
def dashboard(request):
    qs = Prediction.objects.all()
    versions = Version.objects.order_by("-pk")
    active = versions.filter(active=True).first()
    selected = (
        get_object_or_404(Version, pk=int(request.GET["version"]))
        if request.GET.get("version", "").isdecimal()
        and len(request.GET["version"]) < 10
        else active or versions.filter(state="candidate").first()
    )
    queue = qs.filter(status__in=["pending", "uncertain", "verify"]).order_by(
        "-priority", "pk"
    )
    times = list(qs.values_list("total_ms", flat=True))
    stats = {}
    if times:
        stats = dict(
            mean=np.mean(times), median=np.median(times), p95=np.percentile(times, 95)
        )
    live = {}
    error = ""
    recent = (
        list(qs.filter(version=active).select_related("record").order_by("-pk")[:500])
        if active
        else []
    )
    if recent:
        try:
            current = features(pd.DataFrame([raw(p) for p in recent])).assign(
                prediction=[int(p.flag) for p in recent]
            )
            live = drift(load(active)["reference"], current)
            if n_warnings := sum(a["warning"] for a in live.values()):
                error = f"{n_warnings} fields exceed the configured limit."
        except (OSError, ValueError):
            error = "Active model unavailable"
    return render(
        request,
        "SProvider/desk.html",
        dict(
            total=qs.count(),
            flagged=qs.filter(flag=True).count(),
            verified=qs.filter(status="fraud").count(),
            pending=queue.count(),
            queue=queue[:100],
            latest=qs.order_by("-pk")[:30],
            versions=versions,
            selected=selected,
            plots=PLOTS,
            stats=stats,
            live=live,
            n=len(recent),
            error=error,
            bands=qs.values("band").annotate(n=Count("id")),
            anomalies=qs.filter(unusual=True).count(),
            events=Event.objects.order_by("-pk")[:20],
        ),
    )


@staff
def review(request, pk):
    p = get_object_or_404(Prediction, pk=pk)
    alt = None
    if request.method == "POST":
        decision = request.POST.get("decision")
        if decision == "alternative":
            if not request.user.is_superuser:
                return HttpResponse(status=403)
            try:
                alt = alternative(load(p.version), raw(p))
            except (ValueError, OSError):
                return HttpResponse(status=503)
            Event.objects.create(
                actor=request.user.username, action=f"Alternative {pk}"
            )
        else:
            note = request.POST.get("comments", "").strip()
            evidence = request.POST.get("evidence", "").strip()
            label = {
                "fraud": True,
                "legitimate": False,
                "verify": None,
                "uncertain": None,
            }
            if (
                decision not in label
                or not 1 <= len(note) <= 2000
                or len(evidence) > 300
                or (label[decision] is not None and not evidence)
            ):
                return HttpResponse(
                    "Provide comments and an evidence reference for verified outcomes.",
                    status=400,
                )
            with transaction.atomic():
                p = Prediction.objects.select_for_update().get(pk=pk)
                Review.objects.create(
                    prediction=p,
                    decision=decision,
                    reviewer=request.user,
                    comments=note,
                    evidence=evidence,
                    label=label[decision],
                )
                p.status = decision
                p.save(update_fields=["status"])
                Event.objects.create(
                    actor=request.user.username, action=f"Review {pk} {decision}"
                )
            return redirect("review", pk=pk)
    exp = p.explanation
    return render(
        request,
        "SProvider/review.html",
        dict(
            p=p,
            data=raw(p),
            effects=[
                (k, exp["values"][k], v)
                for k, v in sorted(exp["effects"].items(), key=lambda i: -abs(i[1]))
            ],
            alt=alt,
        ),
    )


@staff
@require_POST
def manage(request):
    if not request.user.is_superuser:
        return HttpResponse(status=403)
    try:
        if "activate" in request.POST:
            activate(int(request.POST["activate"]), request.user.username)
        else:
            train(request.user.username, "feedback" in request.POST)
    except (ValueError, OSError, KeyError, OverflowError):
        return HttpResponse(
            "Operation rejected. Check artifacts, validation and training history.",
            status=409,
        )
    return redirect("dashboard")


@staff
def plot(request, pk, name):
    if name not in PLOTS:
        raise Http404()
    get_object_or_404(Version, pk=pk, state__in=["candidate", "approved"])
    try:
        return FileResponse(
            (settings.RUN_DIR / str(pk) / (name + ".png")).open("rb"),
            content_type="image/png",
        )
    except OSError:
        raise Http404()
