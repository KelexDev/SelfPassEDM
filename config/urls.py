"""Únicamente recuperación de contraseñas FICTICIAS dentro del laboratorio."""
from django.urls import path
from django.views.generic import RedirectView
from accounts import views

urlpatterns = [
    path("", views.home, name="home"),
    path("verificar/", views.verify, name="verify"),
    path("nueva-contrasena/", views.new_password, name="new_password"),
    path("listo/", views.complete, name="complete"),
    path("ayuda/", views.access_help, name="access_help"),
    path("intentos/", views.rate_limited, name="rate_limited"),
    # Redirecciones para enlaces antiguos del prototipo V2.
    path("recuperar/", RedirectView.as_view(pattern_name="home", permanent=False)),
    path("cambiar/", RedirectView.as_view(pattern_name="home", permanent=False)),
    path("inicio/", RedirectView.as_view(pattern_name="home", permanent=False)),
]
