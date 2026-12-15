from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.migrations.recorder import MigrationRecorder


class Command(BaseCommand):
    help = "Align only the spelling of the legacy dump migration record"
    requires_system_checks = []

    @transaction.atomic
    def handle(self, **options):
        recorder = MigrationRecorder(connection)
        if not recorder.has_table():
            return
        qs = recorder.migration_qs.filter(app="Remote_User")
        names = set(qs.values_list("name", flat=True))
        if "0006_Review_model" in names and "0006_review_model" not in names:
            if "0007_clientposts_model_names" not in names:
                raise CommandError("Check incomplete legacy history")
            qs.filter(name="0006_Review_model").update(name="0006_review_model")
            self.stdout.write("Aligned 0006 migration spelling")
