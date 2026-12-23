from django.urls import path
from . import views

urlpatterns = [
    path("predict/heart/", views.heart, name="predict_heart"),
    path("predict/liver/", views.liver, name="predict_liver"),
    path("predict/diabetes/", views.diabetes, name="predict_diabetes"),
    path("predict/kidney/", views.kidney, name="predict_kidney"),
    path("predict/breast-cancer/", views.breast_cancer, name="predict_breast_cancer"),
    path("predict/parkinsons/", views.parkinsons, name="predict_parkinsons"),
    path("predict/maternal/", views.maternal, name="predict_maternal"),
    path("predict/heart-failure/", views.heart_failure, name="predict_heart_failure"),
    path("predict/hepatitis/", views.hepatitis, name="predict_hepatitis"),
    path("predict/thyroid/", views.thyroid, name="predict_thyroid"),
    path("predictions/history/", views.history_list, name="prediction_history"),
    path("predictions/export/csv/", views.prediction_export_csv, name="prediction_export_csv"),
    path("predictions/<int:pk>/", views.prediction_detail, name="prediction_detail"),
    path("predictions/<int:pk>/report/", views.prediction_report, name="prediction_report"),
    path("predictions/<int:pk>/delete/", views.prediction_delete, name="prediction_delete"),
]
