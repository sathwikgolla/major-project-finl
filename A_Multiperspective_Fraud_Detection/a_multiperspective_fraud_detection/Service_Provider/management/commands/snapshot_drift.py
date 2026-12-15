from django.core.management.base import BaseCommand, CommandError
from Service_Provider.models import Version, Prediction, Event
from Service_Provider.desk import raw
from Service_Provider.lifecycle import load
from Service_Provider.monitor import drift
from Service_Provider.features import features, pd


class Command(BaseCommand):
    help = "Store a distribution snapshot of up to 500 recent predictions"

    def handle(self, **kwargs):
        version = Version.objects.filter(active=True).first()
        if not version:
            raise CommandError("No active model")
        rows = list(
            Prediction.objects.filter(version=version)
            .select_related("record")
            .order_by("-pk")[:500]
        )
        if not rows:
            self.stdout.write("No incoming records")
            return
        current = features(pd.DataFrame([raw(p) for p in rows])).assign(
            prediction=[int(p.flag) for p in rows]
        )
        values = drift(load(version)["reference"], current)
        Event.objects.create(
            actor="CLI",
            action=f"Drift snapshot {version.pk}",
            details=dict(count=len(rows), statistics=values),
        )
        self.stdout.write(str(values))
