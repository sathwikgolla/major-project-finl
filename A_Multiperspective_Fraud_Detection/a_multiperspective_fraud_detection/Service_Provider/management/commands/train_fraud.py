from django.core.management.base import BaseCommand
from Service_Provider.lifecycle import train, activate


class Command(BaseCommand):
    def add_arguments(self, p):
        p.add_argument("--feedback", action="store_true")
        p.add_argument("--activate", type=int)

    def handle(self, *a, **o):
        if o["activate"]:
            activate(o["activate"], "CLI")
            self.stdout.write("Activated")
        else:
            self.stdout.write(f"Candidate {train('CLI',o['feedback']).pk}")
