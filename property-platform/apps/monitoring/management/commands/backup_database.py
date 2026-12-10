from django.core.management.base import BaseCommand

from apps.monitoring.services import backup_database, cleanup_retention


class Command(BaseCommand):
    help = "Create a database backup; optionally run retention cleanup."

    def add_arguments(self, parser):
        parser.add_argument("--dest", help="Destination path.")
        parser.add_argument("--note", default="management command backup")
        parser.add_argument("--retention-days", type=int, default=None, help="If set, run retention cleanup.")

    def handle(self, *args, **options):
        backup = backup_database(dest=options.get("dest"), note=options.get("note") or "")
        if backup.status == "OK":
            self.stdout.write(self.style.SUCCESS(f"Backup created: {backup.path} ({backup.size_bytes} bytes)"))
        else:
            self.stderr.write(f"Backup failed: {backup.note}")
        if options.get("retention_days"):
            result = cleanup_retention(days=options["retention_days"])
            self.stdout.write(f"Retention cleanup: {result}")
