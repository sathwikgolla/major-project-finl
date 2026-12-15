from django.contrib.auth.hashers import check_password
from django.contrib.auth import logout
from django.shortcuts import render, redirect
from django.urls import reverse
from .forms import ClientRegister_Form
from django.middleware.csrf import rotate_token
from django.views.decorators.http import require_POST
from .models import ClientRegister_Model
from Service_Provider.api import submit, limited, public
from Service_Provider.features import FIELDS


def login(request):
    if request.method == "POST":
        if limited(request, "login"):
            return render(request, "RUser/login.html", status=429)
        for user in ClientRegister_Model.objects.filter(
            username=request.POST.get("username", "")
        ):
            if check_password(request.POST.get("password", ""), user.password):
                request.session.flush()
                rotate_token(request)
                request.session["userid"] = user.pk
                return redirect("ViewYourProfile")
    return render(request, "RUser/login.html")


@require_POST
def signout(request):
    logout(request)
    return redirect("index")


def index(request):
    return render(request, "RUser/index.html")


def Register1(request):
    form = ClientRegister_Form(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        if limited(request, "register"):
            return render(
                request,
                "RUser/Register1.html",
                {
                    "form": ClientRegister_Form(
                        initial={
                            k: request.POST.get(k, "")
                            for k in form.fields
                            if k != "password"
                        }
                    ),
                    "throttled": True,
                },
                status=429,
            )
        if form.is_valid():
            form.save()
            request.session["registered"] = True
            return redirect(reverse("Register1") + "#registration")
    return render(
        request,
        "RUser/Register1.html",
        {"form": form, "registered": request.session.pop("registered", False)},
    )


def current(request):
    return ClientRegister_Model.objects.filter(pk=request.session.get("userid")).first()


def ViewYourProfile(request):
    user = current(request)
    if not user:
        return redirect("login")
    return render(request, "RUser/ViewYourProfile.html", {"object": user})


def Predict_Fraud_Detection_Type(request):
    user = current(request)
    if not user:
        return redirect("login")
    msg = ""
    if request.method == "POST":
        if limited(request, "form"):
            return render(
                request, "RUser/Predict_Fraud_Detection_Type.html", status=429
            )
        try:
            p = submit(request, [{k: request.POST.get(k, "") for k in FIELDS}])[0]
            msg = f"{p.record.Prediction} · Experimental score {p.score:.2f}/100 · {p.band} · {public(p)['action']}"
        except ValueError as e:
            msg = str(e)
        except OSError:
            msg = "Model unavailable"
    return render(request, "RUser/Predict_Fraud_Detection_Type.html", {"objs": msg})
