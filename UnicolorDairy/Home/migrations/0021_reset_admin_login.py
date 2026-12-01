"""One-time reset of the owner's login on the live site.

Sets the admin password from the DJANGO_SUPERUSER_* environment variables already saved on
Render (no password is stored in this code), clears any login pause for that account, and
asks for a new password on first login. Creates the admin if it is missing.

Runs only where DATABASE_URL is set (the live site). Django runs a migration once per
database, so later deploys never reset the password again.
"""
import os

from django.contrib.auth.hashers import make_password
from django.db import migrations


def reset_admin(apps, schema_editor):
    if not os.environ.get("DATABASE_URL"):
        return
    username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
    email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip()
    password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "").strip()
    if not username or not password:
        print("  admin reset skipped: DJANGO_SUPERUSER_USERNAME / PASSWORD not set")
        return

    db = schema_editor.connection.alias
    User = apps.get_model("Home", "User")
    LoginAttempt = apps.get_model("Home", "LoginAttempt")

    user = User.objects.using(db).filter(username__iexact=username).first()
    created = user is None
    if created:
        user = User(username=username)
    if email:
        user.email = email
    user.password = make_password(password)
    user.is_staff = True
    user.is_superuser = True
    user.is_active = True
    user.must_change_password = True
    user.save(using=db)

    keys = [f"u:{user.username.lower()}"]
    if user.email:
        keys.append(f"u:{user.email.lower()}")
    LoginAttempt.objects.using(db).filter(key__in=keys).delete()
    print(f"  admin '{user.username}' {'created' if created else 'password reset'}")


class Migration(migrations.Migration):
    dependencies = [
        ("Home", "0020_remove_leave_and_holidays"),
    ]

    operations = [
        migrations.RunPython(reset_admin, migrations.RunPython.noop),
    ]
