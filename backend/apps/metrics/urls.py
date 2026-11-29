
from django.urls import path
from .views import predict_module, predict_batch, export_screened_csv

urlpatterns = [
    path("predict/", predict_module, name="predict-module"),
    path("predict-batch/", predict_batch, name="predict-batch"),
    path("export-screened-csv/", export_screened_csv, name="export-screened-csv"),
]
