"""Crea cuentas ficticias sin claves iniciales y sin contacto con un AD."""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Crea empleados ficticios para practicar recuperación local con código de consola."

    def handle(self, *args, **options):
        User = get_user_model()
        for username, email, first_name in [
            ("empleado01", "empleado01@example.test", "Camila"),
            ("empleado02", "empleado02@example.test", "Andrés"),
            ("tienda03", "tienda03@example.test", "Valentina"),
        ]:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"email": email, "first_name": first_name, "is_active": True},
            )
            if created:
                user.set_unusable_password()
                user.save(update_fields=["password"])
                self.stdout.write(self.style.SUCCESS(f"Creado: {username}"))
            else:
                self.stdout.write(f"Ya existe: {username}; conservé su contraseña.")
        self.stdout.write("Abre http://127.0.0.1:8000/ y utiliza empleado01 o empleado02.")
        self.stdout.write("El código de verificación aparecerá en la terminal al solicitarlo.")
