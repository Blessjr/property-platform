"""Create or promote the single platform owner's admin + superadmin account.

Single-owner mode: one person operates the platform as both Website Admin
and Superadmin. Public registration always creates ordinary client accounts.

Usage:
    python manage.py setup_admin --username you --email you@example.com
    python manage.py setup_admin --username you --email you@example.com --password 'S3cret!'
"""

from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import User


class Command(BaseCommand):
    help = "Create or update an administrator who is both Website Admin and Superadmin."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--email", required=True)
        parser.add_argument("--password", help="If omitted and creating, you will be prompted.")
        parser.add_argument("--first-name", default="")
        parser.add_argument("--last-name", default="")

    def handle(self, *args, **options):
        username = options["username"].strip()
        if not username:
            raise CommandError("A username is required.")
        email = options["email"].strip()
        user = User.objects.filter(username=username).first()
        creating = user is None
        if creating:
            user = User(username=username)
            password = options.get("password")
            if not password:
                password = self._prompt_password()
            user.set_password(password)
        elif options.get("password"):
            user.set_password(options["password"])
        user.email = email
        user.first_name = options.get("first_name") or user.first_name
        user.last_name = options.get("last_name") or user.last_name
        user.is_active = True
        user.is_staff = True
        user.is_superuser = True
        user.role = User.Role.SUPERADMIN
        user.save()
        verb = "Created" if creating else "Updated"
        self.stdout.write(self.style.SUCCESS(f"{verb} administrator '{username}'."))
        self.stdout.write("You are Website Admin + Superadmin.")
        self.stdout.write(" - Client/Owner workspace: /dashboard/")
        self.stdout.write(" - Website Admin workspace: /admin/")
        self.stdout.write(" - Superadmin (Django administration): /django-admin/")

    def _prompt_password(self):
        import getpass

        while True:
            password = getpass.getpass("Password: ")
            if len(password) < 8:
                self.stderr.write("Password must be at least 8 characters.")
                continue
            confirm = getpass.getpass("Confirm password: ")
            if password != confirm:
                self.stderr.write("Passwords do not match.")
                continue
            return password
