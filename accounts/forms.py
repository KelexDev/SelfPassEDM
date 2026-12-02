"""Formularios de recuperación sin solicitar la contraseña anterior."""
from django import forms
from django.contrib.auth.forms import SetPasswordForm


class UsernameForm(forms.Form):
    username = forms.RegexField(
        regex=r"^[a-zA-Z0-9._-]{3,64}$",
        max_length=64,
        label="Usuario corporativo",
        error_messages={
            "invalid": "Escribe un usuario válido, sin espacios ni dominio de correo.",
            "required": "Escribe tu usuario para continuar.",
        },
        widget=forms.TextInput(attrs={
            "class": "input", "placeholder": "Ejemplo: empleado01",
            "autocomplete": "username", "autocapitalize": "none", "spellcheck": "false",
            "autofocus": True,
        }),
    )

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()


class VerificationForm(forms.Form):
    code = forms.RegexField(
        regex=r"^[0-9]{6}$",
        max_length=6,
        label="Código de seis dígitos",
        error_messages={
            "invalid": "Ingresa los seis números del código.",
            "required": "Escribe el código para continuar.",
        },
        widget=forms.TextInput(attrs={
            "class": "input code-input", "placeholder": "000000", "inputmode": "numeric",
            "autocomplete": "one-time-code", "maxlength": "6", "pattern": "[0-9]{6}",
            "autofocus": True,
        }),
    )


class NewPasswordForm(SetPasswordForm):
    def __init__(self, user, *args, **kwargs):
        super().__init__(user, *args, **kwargs)
        self.fields["new_password1"].widget.attrs.update({
            "class": "input", "placeholder": "Escribe tu nueva contraseña",
            "autocomplete": "new-password", "autofocus": True,
        })
        self.fields["new_password2"].widget.attrs.update({
            "class": "input", "placeholder": "Repite la nueva contraseña",
            "autocomplete": "new-password",
        })
