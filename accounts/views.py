"""Flujo local de SelfPass. No llama a Entra ID, QuickPass ni Active Directory.

SEGURIDAD: Los códigos impresos en consola NO verifican identidad real. Este módulo
está expresamente limitado a una demostración en localhost con usuarios ficticios.
"""
import hashlib
import hmac
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.http import HttpResponseNotAllowed
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .forms import NewPasswordForm, UsernameForm, VerificationForm
from .models import PasswordEvent, PasswordHistory, RecoveryChallenge

CODE_TTL_MINUTES = 10
MAX_CODE_ATTEMPTS = 5
REQUEST_WINDOW_MINUTES = 15
MAX_REQUESTS_PER_USER = 3
MAX_REQUESTS_PER_SOURCE = 12


def _digest(label):
    return hmac.new(
        settings.SECRET_KEY.encode("utf-8"), label.encode("utf-8"), hashlib.sha256
    ).hexdigest()


def _code_digest(challenge_id, code):
    return _digest(f"challenge:{challenge_id}:{code}")


def _current_challenge(request):
    challenge_id = request.session.get("selfpass_challenge")
    if not challenge_id:
        return None
    try:
        return RecoveryChallenge.objects.select_related("user").get(pk=challenge_id)
    except (RecoveryChallenge.DoesNotExist, ValueError, TypeError):
        return None


def _next_change_allowed_at(user):
    """Si el usuario cambió su contraseña hace menos de 24 h, devuelve cuándo podrá
    volver a hacerlo; de lo contrario, None."""
    hours = getattr(settings, "PASSWORD_MIN_AGE_HOURS", 24)
    last = (
        PasswordEvent.objects.filter(user=user, created_at__gt=timezone.now() - timedelta(hours=hours))
        .order_by("-created_at")
        .first()
    )
    return last.created_at + timedelta(hours=hours) if last else None


def _render_too_soon(request, next_allowed):
    request.session.pop("selfpass_challenge", None)
    return render(request, "accounts/too_soon.html", {
        "next_allowed": timezone.localtime(next_allowed),
    })


def _live(challenge):
    return (
        challenge is not None
        and challenge.used_at is None
        and challenge.expires_at > timezone.now()
        and challenge.attempts < MAX_CODE_ATTEMPTS
    )


@require_http_methods(["GET", "POST"])
def home(request):
    form = UsernameForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        username = form.cleaned_data["username"]
        source = _digest("ip:" + request.META.get("REMOTE_ADDR", "local"))
        since = timezone.now() - timedelta(minutes=REQUEST_WINDOW_MINUTES)

        by_user = RecoveryChallenge.objects.filter(
            username=username, created_at__gte=since
        ).count()
        by_source = RecoveryChallenge.objects.filter(
            source_digest=source, created_at__gte=since
        ).count()
        request.session.pop("selfpass_challenge", None)

        if by_user >= MAX_REQUESTS_PER_USER or by_source >= MAX_REQUESTS_PER_SOURCE:
            return redirect("rate_limited")

        # La identidad y la base de datos son ÚNICAMENTE de laboratorio.
        user = get_user_model().objects.filter(username__iexact=username, is_active=True).first()
        code = f"{secrets.randbelow(1000000):06d}"
        challenge = RecoveryChallenge.objects.create(
            username=username,
            user=user,
            expires_at=timezone.now() + timedelta(minutes=CODE_TTL_MINUTES),
            source_digest=source,
        )
        challenge.code_digest = _code_digest(challenge.id, code)
        challenge.save(update_fields=["code_digest"])

        # Cambia el identificador de sesión para mitigar fijación de sesión.
        request.session.cycle_key()
        request.session["selfpass_challenge"] = str(challenge.id)

        # Un código sólo se imprime para un usuario ficticio existente.
        # Nunca sale a una dirección de correo real o a Microsoft Authenticator.
        if user is not None and settings.DEBUG:
            print("\n" + "=" * 55, flush=True)
            print("[SELFPASS - LABORATORIO LOCAL]", flush=True)
            print(f"Usuario ficticio: {username}", flush=True)
            print(f"Código de prueba: {code}", flush=True)
            print("Caducidad: 10 minutos | Intentos: 5", flush=True)
            print("NO es un código de Microsoft Authenticator.", flush=True)
            print("=" * 55 + "\n", flush=True)

        return redirect("verify")

    return render(request, "accounts/home.html", {"form": form, "step": 1})


@require_http_methods(["GET", "POST"])
def verify(request):
    challenge = _current_challenge(request)
    if challenge is None:
        return redirect("home")
    if not _live(challenge):
        request.session.pop("selfpass_challenge", None)
        return render(request, "accounts/expired.html", status=200)
    if challenge.verified_at is not None:
        return redirect("new_password")

    form = VerificationForm(request.POST or None)
    invalid_code = False
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            challenge = RecoveryChallenge.objects.select_for_update().get(pk=challenge.pk)
            if not _live(challenge):
                request.session.pop("selfpass_challenge", None)
                return redirect("home")
            if hmac.compare_digest(
                challenge.code_digest, _code_digest(challenge.id, form.cleaned_data["code"])
            ) and challenge.user_id is not None:
                challenge.verified_at = timezone.now()
                challenge.save(update_fields=["verified_at"])
                return redirect("new_password")
            challenge.attempts += 1
            challenge.save(update_fields=["attempts"])
            invalid_code = True

    return render(request, "accounts/verify.html", {
        "form": form, "step": 2, "invalid_code": invalid_code,
        "attempts_left": max(0, MAX_CODE_ATTEMPTS - challenge.attempts),
    })


@require_http_methods(["GET", "POST"])
def new_password(request):
    challenge = _current_challenge(request)
    # Verificación previa obligatoria y vínculo inmutable con un usuario concreto.
    if not _live(challenge) or challenge.verified_at is None or challenge.user_id is None:
        return redirect("home")
    # La aprobación del código sólo mantiene su validez durante cinco minutos.
    if challenge.verified_at + timedelta(minutes=5) <= timezone.now():
        request.session.pop("selfpass_challenge", None)
        return render(request, "accounts/expired.html")
    # Política: solo un cambio de contraseña por día. Se comprueba después de
    # verificar el código para no revelar a terceros qué cuentas existen.
    next_allowed = _next_change_allowed_at(challenge.user)
    if next_allowed:
        return _render_too_soon(request, next_allowed)

    form = NewPasswordForm(challenge.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            challenge = RecoveryChallenge.objects.select_for_update().get(pk=challenge.pk)
            if not _live(challenge) or challenge.verified_at is None:
                return redirect("home")
            next_allowed = _next_change_allowed_at(challenge.user)
            if next_allowed:
                return _render_too_soon(request, next_allowed)
            user = form.save()  # Actualiza sólo el hash de la cuenta ficticia verificada.
            PasswordHistory.objects.create(user=user, password_hash=user.password)
            challenge.used_at = timezone.now()
            challenge.save(update_fields=["used_at"])
            PasswordEvent.objects.create(user=challenge.user, event_type="recovered")
        request.session.pop("selfpass_challenge", None)
        return redirect("complete")
    return render(request, "accounts/new_password.html", {
        "form": form, "step": 3,
        "username": challenge.user.username,
    })


@require_http_methods(["GET"])
def complete(request):
    return render(request, "accounts/complete.html")


@require_http_methods(["GET"])
def access_help(request):
    return render(request, "accounts/access_help.html")


@require_http_methods(["GET"])
def rate_limited(request):
    return render(request, "accounts/rate_limited.html")
