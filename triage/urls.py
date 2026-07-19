from django.urls import path
from . import views

app_name = "triage"

urlpatterns = [
    path("", views.landing, name="landing"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("signup/", views.signup_view, name="signup"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("patients/", views.patients, name="patients"),
    path("new/", views.new_session, name="new_session"),
    path("patient/<str:patient_id>/", views.patient_summary, name="patient_summary"),
    path("api/analyze/", views.analyze, name="analyze"),
    path("api/chat/", views.chat, name="chat"),
]
