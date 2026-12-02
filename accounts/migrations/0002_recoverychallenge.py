# Generated for SelfPass local laboratory.
import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("accounts", "0001_initial"),
    ]
    operations = [
        migrations.CreateModel(
            name="RecoveryChallenge",
            fields=[
                ("id", models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, serialize=False)),
                ("username", models.CharField(max_length=64)),
                ("code_digest", models.CharField(max_length=64)),
                ("attempts", models.PositiveSmallIntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("expires_at", models.DateTimeField()),
                ("verified_at", models.DateTimeField(null=True, blank=True)),
                ("used_at", models.DateTimeField(null=True, blank=True)),
                ("source_digest", models.CharField(max_length=64, blank=True)),
                ("user", models.ForeignKey(
                    to=settings.AUTH_USER_MODEL, on_delete=django.db.models.deletion.CASCADE,
                    blank=True, null=True,
                )),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
