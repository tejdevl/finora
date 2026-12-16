from uuid import uuid4
from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend


class Outbox(BaseEmailBackend):
    def send_messages(self, email_messages):
        folder = settings.MEDIA_ROOT / "outbox"
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        for email in email_messages:
            path = folder / (uuid4().hex + ".eml")
            path.write_bytes(email.message().as_bytes())
        return len(email_messages)
