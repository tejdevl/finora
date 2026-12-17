import json
import secrets
from pathlib import Path

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from accounts.demo import populate, samples
from accounts.models import Profile, User
from banking.models import BankAccount, Statement
from budgets.models import Budget
from goals.models import Allocation, Goal
from intelligence.models import Income
from notifications.models import Notification
from recurring.models import Bill, Payment
from transactions.models import Posting

EMAIL = "maya.demo@example.invalid"
ROOT = settings.BASE_DIR.parent / ".local" / "demo"


class Command(BaseCommand):
    help = "Create an isolated fictional local user or remove only that verified fixture."

    def add_arguments(self, parser):
        parser.add_argument("--local", action="store_true")
        parser.add_argument("--cleanup", action="store_true")
        parser.add_argument("--confirm")

    @transaction.atomic
    def handle(self, local, cleanup, confirm, **kwargs):
        if (not local or settings.PRODUCTION or settings.SETTINGS_MODULE != "config.settings"
                or connection.settings_dict["HOST"] not in ("127.0.0.1", "localhost", "::1")):
            raise CommandError("Only supported with --local on loopback development settings.")
        if cleanup and confirm != "DELETE-FINORA-DEMO":
            raise CommandError("Cleanup requires --confirm DELETE-FINORA-DEMO.")
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", [EMAIL])
        user = User.objects.select_for_update().filter(email__iexact=EMAIL).first()
        path = ROOT / "credentials.json"
        if user:
            if not path.is_file() or user.is_staff or user.is_superuser:
                raise CommandError("Unverified demo identity. No changes made.")
            try:
                identity = json.loads(path.read_text(encoding="utf8"))
                valid = (user.username.startswith("finora-demo-") and user.pk == identity["id"]
                         and user.username == identity["marker"] and user.check_password(identity["password"]))
            except (ValueError, KeyError, TypeError):
                valid = False
            if not valid:
                raise CommandError("Local credentials do not match. No changes made.")
            if cleanup:
                for model in (Payment, Bill, Allocation, Income, Posting, Statement):
                    model.objects.for_user(user).delete()
                user.delete()
                transaction.on_commit(lambda: retire(path))
                return "Demo user and owned records removed."
            return "Demo already exists. Preserved all decisions and local files."
        if cleanup:
            raise CommandError("Demo account not found.")
        if ROOT.exists():
            raise CommandError("Existing demo directory. Refusing to overwrite local files.")
        password = secrets.token_urlsafe(24)
        pdf = secrets.token_hex(8)
        today = timezone.localdate()
        user = User(username="finora-demo-" + secrets.token_hex(16), email=EMAIL,
                    first_name="Maya · Demo", email_verified=True)
        validate_password(password, user)
        user.set_password(password)
        user.save()
        Profile.objects.create(owner=user, completed=True, occupation="salaried",
                               salary=50000, savings_target=13000)
        balances = populate(user, today)
        ROOT.mkdir(mode=0o700, parents=True)
        samples(ROOT / "samples", today, balances, pdf)
        path.touch(mode=0o600, exist_ok=False)
        path.write_text(json.dumps(dict(id=user.pk, marker=user.username, email=EMAIL,
                                        password=password, pdf_password=pdf, as_of=str(today)),
                                   indent=2), encoding="utf8")
        models = (BankAccount, Statement, Posting, Income, Budget, Goal, Allocation, Bill, Payment, Notification)
        counts = ", ".join(f"{m.__name__}={m.objects.for_user(user).count()}" for m in models)
        return f"Demo created for {today}. {counts}. See .local/demo/credentials.json"


def retire(path: Path):
    path.unlink()
    # Preserve samples and any unrelated files without blocking a fresh seed.
    ROOT.rename(ROOT.with_name("demo-retired-" + secrets.token_hex(8)))
