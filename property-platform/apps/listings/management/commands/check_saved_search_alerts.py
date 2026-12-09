"""Run saved-search matching + notifications. Schedule via cron / automation."""

from django.core.management.base import BaseCommand

from apps.listings.services.matching import check_matching_alerts


class Command(BaseCommand):
    help = "Check saved searches for new matching listings and notify users."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true", help="Include matches not only created since last check.")
        parser.add_argument("--email", action="store_true", help="Also email matching users.")

    def handle(self, *args, **options):
        sent = check_matching_alerts(only_new=not options.get("all"), send_email=options.get("email"))
        self.stdout.write(self.style.SUCCESS(f"Sent {sent} matching alert(s)."))
