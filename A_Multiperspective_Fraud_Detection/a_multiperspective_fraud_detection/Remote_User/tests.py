from django.test import TransactionTestCase
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.contrib.auth.hashers import check_password


class Legacy(TransactionTestCase):
    def test_password_upgrade(self):
        # Replay an old schema on a separate in-memory SQLite database.
        if connection.vendor != "sqlite":
            self.skipTest("SQLite replay only")
        from django.db import connections

        alias = "legacy_replay"
        from django.db.backends.sqlite3.base import DatabaseWrapper

        database = DatabaseWrapper(
            dict(connection.settings_dict, NAME=":memory:"), alias
        )
        connections[alias] = database
        try:
            before = [("Remote_User", "0007_clientposts_model_names")]
            executor = MigrationExecutor(database)
            executor.migrate(before)
            old = executor.loader.project_state(before).apps.get_model(
                "Remote_User", "ClientRegister_Model"
            )
            old.objects.using(alias).create(
                username="legacy",
                password="oldpass",
                phoneno=123,
                country="IN",
                city="x",
                state="x",
                email="x@example.org",
            )
            executor = MigrationExecutor(database)
            target = executor.loader.graph.leaf_nodes("Remote_User")
            executor.migrate(target)
            model = executor.loader.project_state(target).apps.get_model(
                "Remote_User", "ClientRegister_Model"
            )
            user = model.objects.using(alias).get()
            self.assertTrue(check_password("oldpass", user.password))
            self.assertEqual(user.phoneno, "123")
            self.assertIn(
                "Remote_User_clientposts_model", database.introspection.table_names()
            )
        finally:
            database.close()
            del connections[alias]


from django.test import TestCase
from django.core.cache import cache
from .models import ClientRegister_Model


class RegistrationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.data = dict(
            username="testuser",
            password="example-passphrase",
            email="a-long-registration-address@example.org",
            address="Apartment 101, Example Street, Example City",
            phoneno="0123456789",
            city="Example",
            state="State",
            country="IN",
        )

    def test_registration_and_login(self):
        result = self.client.post("/Register1/", self.data, follow=True)
        self.assertContains(result, "Registration successful")
        self.assertEqual(
            ClientRegister_Model.objects.get().address, self.data["address"]
        )
        self.assertRedirects(
            self.client.post("/login/", self.data), "/ViewYourProfile/"
        )
        result = self.client.post("/Register1/", dict(self.data, username="TESTUSER"))
        self.assertContains(result, "already registered")
        self.assertEqual(ClientRegister_Model.objects.count(), 1)

    def test_preserves_fields_except_password(self):
        result = self.client.post(
            "/Register1/", dict(self.data, password="short7", email="invalid")
        )
        self.assertContains(result, "at least 8 characters")
        self.assertContains(result, "Enter a valid email")
        self.assertContains(result, self.data["address"])
        self.assertNotContains(result, "short7")
        self.assertFalse(ClientRegister_Model.objects.exists())

    def test_optional_details(self):
        self.client.post("/Register1/", dict(self.data, address="", gender=""))
        self.assertEqual(ClientRegister_Model.objects.get().gender, "")
