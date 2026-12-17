from django.core.management.base import BaseCommand
from django.db import connection, transaction


class Command(BaseCommand):
    help = "Finalize runtime grants as the migration role after each release."

    @transaction.atomic
    def handle(self, **options):
        with connection.cursor() as cursor:
            cursor.execute("""
                REVOKE UPDATE, DELETE ON transactions_posting, banking_statement,
                    accounts_securityevent FROM finora_api;
                REVOKE INSERT, UPDATE, DELETE ON django_migrations, auth_permission,
                    auth_group, auth_group_permissions, accounts_user_groups,
                    accounts_user_user_permissions, django_content_type FROM finora_api;
                REVOKE DELETE ON accounts_user FROM finora_api;
            """)

