from django.contrib.auth import authenticate, login
from django.shortcuts import redirect, render
from django.http import HttpResponse
from django.db.models import Count, Avg
import xlwt
from Remote_User.models import fraud_detection, ClientRegister_Model, detection_accuracy
from .api import limited
from .desk import staff, dashboard
from .models import Version


def serviceproviderlogin(request):
    if request.method == "POST":
        if limited(request, "login"):
            return HttpResponse(status=429)
        user = authenticate(
            request,
            username=request.POST.get("username"),
            password=request.POST.get("password"),
        )
        if user and user.is_staff:
            request.session.flush()
            login(request, user)
            return redirect("View_Remote_Users")
    return render(request, "SProvider/serviceproviderlogin.html")


def ratios():
    total = fraud_detection.objects.count()
    return (
        [
            dict(
                names=r["Prediction"],
                ratio=100 * r["n"] / total,
                dcount=100 * r["n"] / total,
            )
            for r in fraud_detection.objects.values("Prediction").annotate(
                n=Count("id")
            )
        ]
        if total
        else []
    )


def accuracy():
    v = Version.objects.filter(active=True).first()
    if v:
        return [
            dict(names=k, dcount=100 * r["accuracy"])
            for k, r in v.report["comparison"].items()
        ]
    return detection_accuracy.objects.values("names").annotate(dcount=Avg("ratio"))


@staff
def View_Fraud_Detection_Ratio(request):
    return render(
        request, "SProvider/View_Fraud_Detection_Ratio.html", {"objs": ratios()}
    )


@staff
def View_Remote_Users(request):
    return render(
        request,
        "SProvider/View_Remote_Users.html",
        {"objects": ClientRegister_Model.objects.all()},
    )


@staff
def View_Fraud_Detection_Status(request):
    return render(
        request,
        "SProvider/View_Fraud_Detection_Status.html",
        {"list_objects": fraud_detection.objects.all()},
    )


@staff
def charts(request, chart_type):
    return render(
        request, "SProvider/charts.html", {"form": ratios(), "chart_type": chart_type}
    )


@staff
def charts1(request, chart_type):
    return render(
        request,
        "SProvider/charts1.html",
        {"form": accuracy(), "chart_type": chart_type},
    )


@staff
def likeschart(request, like_chart):
    return render(
        request,
        "SProvider/likeschart.html",
        {"form": accuracy(), "like_chart": like_chart},
    )


train_model = dashboard


@staff
def Download_Trained_DataSets(request):

    response = HttpResponse(content_type="application/ms-excel")
    # decide file name
    response["Content-Disposition"] = 'attachment; filename="Predicted_Datasets.xls"'
    # creating workbook
    wb = xlwt.Workbook(encoding="utf-8")
    # adding sheet
    ws = wb.add_sheet("sheet1")
    # Sheet header, first row
    row_num = 0
    font_style = xlwt.XFStyle()
    # headers are bold
    font_style.font.bold = True
    # writer = csv.writer(response)
    obj = fraud_detection.objects.all()
    data = obj  # dummy method to fetch data.
    for my_row in data:
        row_num = row_num + 1

        ws.write(row_num, 0, my_row.Order_ID, font_style)
        ws.write(row_num, 1, my_row.PDate, font_style)
        ws.write(row_num, 2, my_row.Status, font_style)
        ws.write(row_num, 3, my_row.Fulfilment, font_style)
        ws.write(row_num, 4, my_row.Sales_Channel, font_style)
        ws.write(row_num, 5, my_row.ship_service_level, font_style)
        ws.write(row_num, 6, my_row.Style, font_style)
        ws.write(row_num, 7, my_row.SKU, font_style)
        ws.write(row_num, 8, my_row.Category, font_style)
        ws.write(row_num, 9, my_row.PSize, font_style)
        ws.write(row_num, 10, my_row.ASIN, font_style)
        ws.write(row_num, 11, my_row.Qty, font_style)
        ws.write(row_num, 12, my_row.currency, font_style)
        ws.write(row_num, 13, my_row.Amount, font_style)
        ws.write(row_num, 14, my_row.payment_by, font_style)
        ws.write(row_num, 15, my_row.ship_city, font_style)
        ws.write(row_num, 16, my_row.ship_state, font_style)
        ws.write(row_num, 17, my_row.ship_postal_code, font_style)
        ws.write(row_num, 18, my_row.ship_country, font_style)
        ws.write(row_num, 19, my_row.Prediction, font_style)

    wb.save(response)
    return response
