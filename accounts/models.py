"""Modelos exclusivos de la demostración local, sin conexión con Active Directory."""
import uuid
from django.conf import settings
from django.db import models


class PasswordEvent(models.Model):
    TYPES = [
        ("changed", "Cambio con contraseña actual"),
        ("recovered", "Recuperación de cuenta de prueba"),
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    event_type = models.CharField(max_length=20, choices=TYPES)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} · {self.event_type} · {self.created_at}"


class PasswordHistory(models.Model):
    """Hashes de contraseñas anteriores para impedir su reutilización.

    Solo se guarda el hash (nunca la contraseña en texto plano).
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    password_hash = models.CharField(max_length=256)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Historial de {self.user.username} · {self.created_at}"


class RecoveryChallenge(models.Model):
    """Desafío de laboratorio de un solo uso, ligado a una sesión de navegador."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = models.CharField(max_length=64)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True
    )
    code_digest = models.CharField(max_length=64)
    attempts = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    verified_at = models.DateTimeField(null=True, blank=True)
    used_at = models.DateTimeField(null=True, blank=True)
    source_digest = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Solicitud {str(self.id)[:8]} · cuenta local de prueba"
