from django.urls import path
from . import api, desk

urlpatterns = [
    path("research/", desk.dashboard, name="dashboard"),
    path("research/manage/", desk.manage, name="manage"),
    path("research/review/<int:pk>/", desk.review, name="review"),
    path("research/plot/<int:pk>/<str:name>/", desk.plot, name="plot"),
    path("api/status/<int:pk>/", api.api, {"kind": "status"}, name="status"),
    *[
        path(f"api/{k}/", api.api, {"kind": k}, name="api_" + k)
        for k in ["predict", "batch", "health", "csv"]
    ],
]
