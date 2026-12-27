"""Test database = fresh `test_<DB_NAME>` + the unchanged SQL file + Django tables."""
from django.db import connections
from django.db.models.signals import pre_migrate
from django.test.runner import DiscoverRunner

from core.sample_sql import load_sample_data


class SampleDataTestRunner(DiscoverRunner):
    def setup_databases(self, **kwargs):
        loaded = set()

        def load_once(sender, using, **signal_kwargs):
            if using not in loaded:
                load_sample_data(connections[using])
                loaded.add(using)

        pre_migrate.connect(load_once, weak=False)
        try:
            return super().setup_databases(**kwargs)
        finally:
            pre_migrate.disconnect(load_once)
