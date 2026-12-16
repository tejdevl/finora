from django.core.management.base import BaseCommand, CommandError

from accounts.models import User
from notifications.checks import check


class Command(BaseCommand):
    help = "Generate private in-app alerts for active accounts."

    def handle(self, **options):
        added = failed = 0
        for user in User.objects.filter(is_active=True).only("pk").order_by("pk").iterator():
            try:
                added += check(user)
            except Exception:
                # Keep one owner's failure isolated. Never log financial details.
                failed += 1
        self.stdout.write(f"Created {added} alerts.")
        if failed:
            raise CommandError(f"{failed} checks failed. Retry after investigating locally.")
