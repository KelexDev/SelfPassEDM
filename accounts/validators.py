"""Política de contraseñas de EDM aplicada en el laboratorio SelfPass.

Cada validador sigue la interfaz de Django (validate / get_help_text) y se
registra en AUTH_PASSWORD_VALIDATORS (config/settings.py). Los mensajes están
redactados para el empleado.
"""
import re
import unicodedata

from django.contrib.auth.hashers import check_password
from django.core.exceptions import ValidationError

# Palabras comunes o fácilmente reconocibles que no pueden aparecer dentro de la
# contraseña (se comparan sin tildes y sin distinguir mayúsculas). Ampliable.
RECOGNIZABLE_WORDS = [
    "password", "contrasena", "clave", "qwerty", "asdf", "admin", "usuario",
    "bienvenido", "welcome", "estudiodemoda", "estudio", "moda", "selfpass",
    "123456", "abcdef", "colombia",
]


def _normalize(text):
    """Minúsculas y sin tildes, para comparar 'Andrés' con 'andres'."""
    text = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in text if not unicodedata.combining(c)).lower()


class ComplexityValidator:
    """Exige mayúsculas, minúsculas, dígitos y caracteres no alfabéticos."""

    RULES = [
        (lambda c: "A" <= c <= "Z" or (c.isupper() and c.isalpha()),
         "una letra mayúscula (A-Z)"),
        (lambda c: "a" <= c <= "z" or (c.islower() and c.isalpha()),
         "una letra minúscula (a-z)"),
        (lambda c: "0" <= c <= "9", "un número (0-9)"),
        (lambda c: not c.isalnum(), "un carácter especial (por ejemplo: ! $ # %)"),
    ]

    def validate(self, password, user=None):
        missing = [label for test, label in self.RULES if not any(test(c) for c in password)]
        if missing:
            raise ValidationError(
                [ValidationError(f"Debe contener al menos {label}.", code="password_complexity")
                 for label in missing]
            )

    def get_help_text(self):
        return "Debe incluir mayúsculas, minúsculas, números y caracteres especiales."


class NoUserNameValidator:
    """Prohíbe el nombre de cuenta y las partes del nombre completo.

    Igual que la regla de complejidad de Active Directory: el nombre completo se
    divide por espacios, comas, puntos, guiones, guion bajo y #; se ignoran las
    partes de menos de 3 caracteres.
    """

    MIN_TOKEN = 3

    def _tokens(self, user):
        tokens = set()
        username = _normalize(getattr(user, "username", ""))
        if len(username) >= self.MIN_TOKEN:
            tokens.add(username)
        for value in (getattr(user, "first_name", ""), getattr(user, "last_name", ""), username):
            for part in re.split(r"[\s,.\-_#]+", _normalize(value)):
                if len(part) >= self.MIN_TOKEN:
                    tokens.add(part)
        return tokens

    def validate(self, password, user=None):
        if user is None:
            return
        normalized = _normalize(password)
        if any(token in normalized for token in self._tokens(user)):
            raise ValidationError(
                "No puede contener tu nombre de usuario ni partes de tu nombre completo.",
                code="password_contains_user_name",
            )

    def get_help_text(self):
        return "No puede contener tu usuario ni partes de tu nombre."


class RecognizableWordValidator:
    """Rechaza contraseñas que contengan palabras comunes o reconocibles."""

    def __init__(self, words=None):
        self.words = [_normalize(w) for w in (words or RECOGNIZABLE_WORDS)]

    def validate(self, password, user=None):
        normalized = _normalize(password)
        if any(word in normalized for word in self.words):
            raise ValidationError(
                "Evita palabras comunes o fáciles de adivinar "
                "(como «clave», «password», «123456» o el nombre de la empresa).",
                code="password_recognizable_word",
            )

    def get_help_text(self):
        return "Evita palabras comunes o reconocibles."


class PasswordHistoryValidator:
    """Impide reutilizar cualquiera de las últimas N contraseñas (por defecto 4)."""

    def __init__(self, history=4):
        self.history = history

    def recent_hashes(self, user):
        from .models import PasswordHistory  # evita import circular al cargar settings

        hashes = list(
            PasswordHistory.objects.filter(user=user)
            .order_by("-created_at")
            .values_list("password_hash", flat=True)[: self.history]
        )
        # La contraseña vigente cuenta siempre como una de las últimas, aunque
        # se haya creado antes de existir el historial.
        if user.has_usable_password() and user.password not in hashes:
            hashes = [user.password] + hashes[: self.history - 1]
        return hashes

    def validate(self, password, user=None):
        if user is None or user.pk is None:
            return
        if any(check_password(password, h) for h in self.recent_hashes(user)):
            raise ValidationError(
                f"No puedes reutilizar ninguna de tus últimas {self.history} contraseñas.",
                code="password_reused",
            )

    def get_help_text(self):
        return f"No puede ser igual a ninguna de tus últimas {self.history} contraseñas."
