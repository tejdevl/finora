import time

from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections

from accounts.jobs import healthy, tick


class Command(BaseCommand):
    help = "Run scheduled maintenance or durable mail delivery."

    def add_arguments(self, parser):
        parser.add_argument("queue", choices=("schedule", "mail"))
        parser.add_argument("--health", action="store_true")
        parser.add_argument("--once", action="store_true")

    def handle(self, queue, health, once, **options):
        names = ("alerts", "cleanup") if queue == "schedule" else ("mail",)
        if health:
            if not all(healthy(name) for name in names):
                raise CommandError("Worker heartbeat stale or job failed.")
            return
        while True:
            for name in names:
                try:
                    close_old_connections()
                    tick(name)
                except Exception:
                    self.stderr.write(f"{name} unavailable")
            if once:
                if not all(healthy(name) for name in names):
                    raise CommandError("Job failure or missing heartbeat.")
                return
            time.sleep(60 if queue == "schedule" else 5)

