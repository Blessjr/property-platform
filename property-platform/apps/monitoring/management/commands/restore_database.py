from django.core.management.base import BaseCommand, CommandError

from apps.monitoring.services import restore_backup


class Command(BaseCommand):
    help = "Restore the SQLite database from a backup file (creates a safety backup first)."

    def add_arguments(self, parser):
        parser.add_argument("backup_path")

    def handle(self, *args, **options):
        try:
            safety = restore_backup(options["backup_path"])
        except (FileNotFoundError, OSError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(self.style.SUCCESS(f"Restored from {options['backup_path']}; safety backup {safety.name}"))
