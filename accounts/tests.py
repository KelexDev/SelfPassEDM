"""Pruebas de integración del laboratorio SelfPass V3 (sin AD ni correo real)."""
from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import PasswordEvent, RecoveryChallenge

NEW_PASSWORD = "AzulSeguro_2026!"
CODE = "123456"


class RecoveryFlowTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            username="empleado01", email="empleado01@example.test", password=None,
            first_name="Camila",
        )
        self.other = User.objects.create_user(
            username="empleado02", email="empleado02@example.test", password=None,
            first_name="Andres",
        )

    def start(self, username="empleado01"):
        with patch("accounts.views.secrets.randbelow", return_value=123456):
            with patch("builtins.print"):
                return self.client.post(reverse("home"), {"username": username})

    def verify(self, code=CODE):
        return self.client.post(reverse("verify"), {"code": code})

    def test_home_uses_username_without_old_password(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Usuario corporativo")
        self.assertNotContains(response, 'type="password"')
        self.assertContains(response, '<style id="selfpass-v3-inline-css">')
        self.assertNotContains(response, 'href="/static/css/style.css')

    def test_start_recovery_without_login_or_old_password(self):
        response = self.start()
        self.assertRedirects(response, reverse("verify"))
        self.assertEqual(RecoveryChallenge.objects.count(), 1)
        self.assertEqual(RecoveryChallenge.objects.first().user, self.owner)

    def test_valid_code_advances_to_new_password(self):
        self.start()
        self.assertRedirects(self.verify(), reverse("new_password"))
        self.assertContains(self.client.get(reverse("new_password")), "Crea tu nueva contraseña")

    def test_invalid_code_does_not_verify(self):
        self.start()
        response = self.verify("555555")
        self.assertContains(response, "El código no es válido")
        self.assertIsNone(RecoveryChallenge.objects.first().verified_at)
        self.assertRedirects(self.client.get(reverse("new_password")), reverse("home"))

    def test_code_attempt_limit(self):
        self.start()
        for i in range(5):
            response = self.verify("555555")
            self.assertEqual(response.status_code, 200)
        self.assertContains(self.client.get(reverse("verify")), "venció")
        self.assertRedirects(self.client.get(reverse("new_password")), reverse("home"))

    def test_expired_code_rejected(self):
        self.start()
        challenge = RecoveryChallenge.objects.first()
        challenge.expires_at = timezone.now() - timedelta(seconds=1)
        challenge.save(update_fields=["expires_at"])
        self.assertContains(self.client.get(reverse("verify")), "venció")
        self.assertRedirects(self.client.get(reverse("new_password")), reverse("home"))

    def test_cannot_post_password_without_verifying(self):
        response = self.client.post(reverse("new_password"), {
            "new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD
        })
        self.assertRedirects(response, reverse("home"))
        self.owner.refresh_from_db()
        self.assertFalse(self.owner.has_usable_password())

    def test_reset_ignores_submitted_username_and_only_changes_verified_account(self):
        self.start()
        self.verify()
        response = self.client.post(reverse("new_password"), {
            "username": self.other.username,
            "user_id": self.other.pk,
            "new_password1": NEW_PASSWORD,
            "new_password2": NEW_PASSWORD,
        })
        self.assertRedirects(response, reverse("complete"))
        self.owner.refresh_from_db()
        self.other.refresh_from_db()
        self.assertTrue(self.owner.check_password(NEW_PASSWORD))
        self.assertFalse(self.other.has_usable_password())
        self.assertEqual(PasswordEvent.objects.filter(event_type="recovered").count(), 1)

    def test_password_validation_keeps_old_state(self):
        self.start()
        self.verify()
        response = self.client.post(reverse("new_password"), {
            "new_password1": "123", "new_password2": "123"
        })
        self.assertEqual(response.status_code, 200)
        self.owner.refresh_from_db()
        self.assertFalse(self.owner.has_usable_password())
        self.assertEqual(PasswordEvent.objects.count(), 0)

    def test_code_cannot_be_reused_after_success(self):
        self.start()
        self.verify()
        self.client.post(reverse("new_password"), {
            "new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD,
        })
        self.assertRedirects(self.client.get(reverse("new_password")), reverse("home"))
        self.assertRedirects(self.client.get(reverse("verify")), reverse("home"))
        self.assertIsNotNone(RecoveryChallenge.objects.first().used_at)

    def test_verified_code_expires_after_five_minutes(self):
        self.start()
        self.verify()
        challenge = RecoveryChallenge.objects.first()
        challenge.verified_at = timezone.now() - timedelta(minutes=6)
        challenge.save(update_fields=["verified_at"])
        self.assertContains(self.client.get(reverse("new_password")), "comenzar de nuevo")

    def test_unknown_username_uses_generic_verification_screen(self):
        response = self.start("noexiste99")
        self.assertRedirects(response, reverse("verify"))
        challenge = RecoveryChallenge.objects.first()
        self.assertIsNone(challenge.user)
        self.assertContains(self.client.get(reverse("verify")), "Verifica tu identidad")
        self.assertRedirects(self.client.get(reverse("new_password")), reverse("home"))

    def test_new_request_rate_limit_by_username(self):
        for _ in range(3):
            self.assertRedirects(self.start(), reverse("verify"))
        self.assertRedirects(self.start(), reverse("rate_limited"))
        self.assertEqual(RecoveryChallenge.objects.count(), 3)

    def test_another_browser_cannot_use_challenge(self):
        self.start()
        another_browser = Client()
        self.assertRedirects(another_browser.get(reverse("verify")), reverse("home"))
        self.assertRedirects(another_browser.get(reverse("new_password")), reverse("home"))

    def test_session_stores_only_challenge_identifier_not_code(self):
        self.start()
        session = dict(self.client.session)
        self.assertNotIn(CODE, str(session))
        self.assertNotIn("empleado01", str(session))
        self.assertIn("selfpass_challenge", session)

    def test_account_lock_help_and_expired_password_support(self):
        page = self.client.get(reverse("access_help"))
        self.assertContains(page, "bloqueada por intentos")
        self.assertContains(page, "soporte TI")
        self.assertNotContains(page, "Desbloquear cuenta")

    def test_no_password_reset_api_is_exposed(self):
        # Las rutas del prototipo no son endpoints para operar en Active Directory.
        response = self.client.get("/api/ad/reset-password/")
        self.assertEqual(response.status_code, 404)

    def test_csrf_required_for_start(self):
        browser = Client(enforce_csrf_checks=True)
        response = browser.post(reverse("home"), {"username": "empleado01"})
        self.assertEqual(response.status_code, 403)


class PasswordPolicyTests(TestCase):
    """Política de contraseñas de EDM."""

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="empleado01", password=None, first_name="Andrés", last_name="Pérez Gómez",
        )

    def start_and_verify(self):
        with patch("accounts.views.secrets.randbelow", return_value=123456):
            with patch("builtins.print"):
                self.client.post(reverse("home"), {"username": "empleado01"})
        self.client.post(reverse("verify"), {"code": CODE})

    def submit(self, password):
        return self.client.post(reverse("new_password"), {
            "new_password1": password, "new_password2": password,
        })

    def assert_rejected(self, password, message):
        # Un rechazo no consume la verificación: se puede reintentar en la misma sesión.
        if "selfpass_challenge" not in self.client.session:
            self.start_and_verify()
        response = self.submit(password)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, message)
        self.user.refresh_from_db()
        self.assertFalse(self.user.has_usable_password())

    def test_policy_is_shown_to_user(self):
        self.start_and_verify()
        page = self.client.get(reverse("new_password"))
        for text in ["Mínimo 6 caracteres", "mayúscula", "minúscula", "número",
                     "carácter especial", "últimas 4 contraseñas", "una vez por día",
                     "palabras comunes", "nombre completo"]:
            self.assertContains(page, text)

    def test_minimum_length_is_six(self):
        self.assert_rejected("Ab1!x", "demasiado corta")
        self.assertRedirects(self.submit("Ab1!xz"), reverse("complete"))

    def test_requires_each_character_class(self):
        self.assert_rejected("azulverde7!", "mayúscula")
        self.assert_rejected("AZULVERDE7!", "minúscula")
        self.assert_rejected("AzulVerde!!", "número")
        self.assert_rejected("AzulVerde77", "carácter especial")

    def test_rejects_username_and_name_parts(self):
        self.assert_rejected("Empleado01#x", "nombre de usuario")
        self.assert_rejected("Andres#2026", "nombre de usuario")  # sin tilde también
        self.assert_rejected("x9!GOMEZ", "nombre de usuario")

    def test_rejects_common_words(self):
        self.assert_rejected("Password#91", "palabras comunes")
        self.assert_rejected("MiClave#2026", "palabras comunes")

    def test_cannot_reuse_last_four_passwords(self):
        from .models import PasswordHistory
        old = ["Azul#2020a", "Verde#2021b", "Rojo#2022c", "Negro#2023d", "Gris#2024e"]
        # Fechas crecientes: el último de la lista es el más reciente.
        for i, pwd in enumerate(old):
            h = PasswordHistory.objects.create(user=self.user, password_hash=make_password(pwd))
            PasswordHistory.objects.filter(pk=h.pk).update(
                created_at=timezone.now() - timedelta(days=30 - i)
            )
        self.assert_rejected("Gris#2024e", "últimas 4 contraseñas")
        self.assert_rejected("Verde#2021b", "últimas 4 contraseñas")
        # La quinta más antigua ya puede reutilizarse.
        self.assertRedirects(self.submit("Azul#2020a"), reverse("complete"))

    def test_current_password_counts_as_recent(self):
        self.user.set_password("Actual#2025z")
        self.user.save()
        self.start_and_verify()
        self.assertContains(self.submit("Actual#2025z"), "últimas 4 contraseñas")

    def test_successful_change_is_recorded_in_history(self):
        from .models import PasswordHistory
        self.start_and_verify()
        self.submit(NEW_PASSWORD)
        self.user.refresh_from_db()
        self.assertEqual(PasswordHistory.objects.get(user=self.user).password_hash, self.user.password)

    def test_only_one_change_per_day(self):
        self.start_and_verify()
        self.assertRedirects(self.submit(NEW_PASSWORD), reverse("complete"))
        self.start_and_verify()
        page = self.client.get(reverse("new_password"))
        self.assertContains(page, "una vez por día")
        self.assertContains(page, "Ya cambiaste tu contraseña hoy")
        # Tras el aviso la sesión se cierra; un envío directo con nueva verificación también se bloquea.
        self.start_and_verify()
        response = self.submit("OtraLlave#99x")
        self.assertContains(response, "Ya cambiaste tu contraseña hoy")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(NEW_PASSWORD))

    def test_change_allowed_again_after_24_hours(self):
        self.start_and_verify()
        self.submit(NEW_PASSWORD)
        PasswordEvent.objects.update(created_at=timezone.now() - timedelta(hours=24, minutes=1))
        self.start_and_verify()
        self.assertRedirects(self.submit("NuevaLlave#77"), reverse("complete"))


class SeedDemoTests(TestCase):
    def test_seed_demo_idempotent_and_uses_unusable_passwords(self):
        out = StringIO()
        call_command("seed_demo", stdout=out)
        call_command("seed_demo", stdout=out)
        User = get_user_model()
        self.assertEqual(User.objects.count(), 3)
        self.assertFalse(User.objects.get(username="empleado01").has_usable_password())
        self.assertNotIn("Clave temporal", out.getvalue())
