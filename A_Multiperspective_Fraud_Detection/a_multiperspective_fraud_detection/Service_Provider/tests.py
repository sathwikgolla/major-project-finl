import csv, io, tempfile, json, time
from unittest.mock import patch
from django.test import TestCase, Client, override_settings
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password
from django.core.files import locks
from django.conf import settings
from Remote_User.models import ClientRegister_Model
from .features import *
from .lifecycle import train, load, activate, verified, path, cached, sign
from .models import Prediction, Version, Review
from .experiments import split
from .inference import score, alternative
from .monitor import drift
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.linear_model import LogisticRegression
import joblib


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class Workflow(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser(
            "reviewer", password="test-only-credential"
        )
        cls.staff = get_user_model().objects.create_user("staff", is_staff=True)
        d = dataset()
        cls.d = d
        cls.row = {k: str(d.iloc[1][k]) for k in FIELDS}
        cls.row.update(Order_ID="local-1", ship_postal_code="560085")
        cls.row = validate(cls.row)
        X = features(d.iloc[:300])
        enc = encoder().fit(X)
        z = enc.transform(X)
        y = d.Label.iloc[:300]
        cls.bundle = dict(
            model=RandomForestClassifier(n_estimators=6, random_state=42).fit(z, y),
            encoder=enc,
            peer=LogisticRegression(max_iter=500).fit(z, y),
            forest=IsolationForest(n_estimators=6, random_state=42).fit(z),
            known={k: list(X[k].unique()) for k in CAT},
            reference=X.assign(prediction=0),
            maximum=2224,
            maxqty=15,
            probe=cls.row,
            method="raw",
            calibrator=None,
            schema=SCHEMA,
            bands=[0.2, 0.5, 0.8],
            threshold=0.5,
            prices={},
        )

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        opt = override_settings(MODEL_DIR=Path(temp.name), RUN_DIR=Path(temp.name))
        opt.enable()
        self.addCleanup(opt.disable)
        cache.clear()
        cached.cache_clear()
        self.client.force_login(self.admin)
        self.v = self.candidate()
        activate(self.v.pk, "test")

    def candidate(self):
        v = Version.objects.create(
            state="candidate",
            schema=SCHEMA,
            report={
                "comparison": {"Selected": {"validation_AP": 1, "accuracy": 1}},
                "malformed": {"errors": 0, "rejected": 1, "attempts": 1},
                "shap_max_error": 0,
            },
        )
        joblib.dump(self.bundle, path(v.pk))
        v.digest = sign(path(v.pk).read_bytes(), v.pk)
        v.save()
        return v

    def post(self, row=None):
        return self.client.post(
            "/api/predict/",
            self.row if row is None else row,
            content_type="application/json",
        )

    def test_group_split(self):
        parts = split(self.d)
        self.assertEqual(sum(len(a) for a in parts), len(self.d))
        self.assertEqual(
            sum(a.Order_ID.nunique() for a in parts), self.d.Order_ID.nunique()
        )

    def test_auth_navigation(self):
        self.client.logout()
        for route in ["/", "/login/", "/Register1/", "/serviceproviderlogin/"]:
            self.assertEqual(self.client.get(route).status_code, 200)
        for route in [
            "/research/",
            "/View_Remote_Users/",
            "/ViewYourProfile/",
            "/train_model/",
            "/Download_Trained_DataSets/",
        ]:
            self.assertEqual(self.client.get(route).status_code, 302)
        self.assertEqual(self.post().status_code, 403)
        self.assertEqual(
            self.client.post(
                "/serviceproviderlogin/",
                dict(username="reviewer", password="test-only-credential"),
            ).status_code,
            302,
        )
        for route in [
            "/research/",
            "/View_Remote_Users/",
            "/charts/pie",
            "/charts1/line",
            "/likeschart/bar",
            "/train_model/",
            "/View_Fraud_Detection_Ratio/",
            "/View_Fraud_Detection_Status/",
            "/Download_Trained_DataSets/",
        ]:
            self.assertEqual(self.client.get(route).status_code, 200)

    def test_remote(self):
        self.client.logout()
        data = dict(
            username="student",
            email="a@example.org",
            password="testing123",
            phoneno="1234567890",
            country="IN",
            state="KA",
            city="Bengaluru",
            address="Local",
            gender="Other",
        )
        self.client.post("/Register1/", data)
        self.assertTrue(
            check_password(
                data["password"], ClientRegister_Model.objects.get().password
            )
        )
        self.assertEqual(self.client.post("/login/", data).status_code, 302)
        self.assertContains(self.client.get("/ViewYourProfile/"), "student")
        self.assertContains(
            self.client.post("/Predict_Fraud_Detection_Type/", self.row),
            "Experimental score",
        )
        self.assertEqual(self.post().json()["id"], Prediction.objects.get().pk)
        self.assertNotIn("explanation", self.post().json())
        self.assertEqual(self.client.get("/research/").status_code, 302)
        self.assertEqual(self.client.post("/api/csv/").status_code, 403)
        self.client.post("/logout/")
        self.assertEqual(self.post().status_code, 403)

    def test_api(self):
        self.assertTrue(self.client.get("/api/health/").json()["ready"])
        data = self.post().json()
        self.assertEqual(data, self.client.get("/api/status/%s/" % data["id"]).json())
        self.assertEqual(
            self.client.post(
                "/api/batch/", [self.row, self.row], content_type="application/json"
            ).json()["count"],
            2,
        )
        self.assertEqual(Prediction.objects.count(), 1)
        self.assertContains(self.client.get("/research/"), "Distribution changes")
        self.assertEqual(
            self.client.post(
                "/api/batch/",
                [dict(self.row, Order_ID="new"), {}],
                content_type="application/json",
            ).status_code,
            400,
        )
        self.assertEqual(Prediction.objects.count(), 1)

    def test_validation(self):
        for row in [
            {},
            dict(self.row, Amount="NaN"),
            dict(self.row, Qty="0"),
            dict(self.row, PDate="2022-02-29"),
            dict(self.row, Qty=True),
            dict(self.row, Label=1),
            dict(self.row, Amount=1e15),
        ]:
            self.assertEqual(self.post(row).status_code, 400)
        for item in ["{", '{"Qty":1,"Qty":2}', "null", "[]"]:
            self.assertEqual(
                self.client.post(
                    "/api/predict/", item, content_type="application/json"
                ).status_code,
                400,
            )
        self.assertEqual(
            self.post(dict(self.row, Status="", ASIN="", Style="")).status_code, 200
        )
        self.assertEqual(
            self.post(dict(self.row, Amount="10000000", Category="unfamiliar")).json()[
                "action"
            ],
            "Request review",
        )

    def test_csv(self):
        f = io.StringIO()
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerow(dict(self.row, Order_ID="=1+2"))

        def upload(data, name="test.csv"):
            return self.client.post(
                "/api/csv/", {"file": SimpleUploadedFile(name, data)}
            )

        r = upload(f.getvalue().encode())
        self.assertEqual(r["X-Processed"], "1")
        self.assertNotIn(b"=1+2", r.content)
        for file in [b"", b"Qty,Qty\n1,2", b"\xff", b"x" * 524289, b"wrong\nname"]:
            self.assertEqual(upload(file).status_code, 400)
        self.assertEqual(upload(b"x", "bad.exe").status_code, 400)

    def test_review(self):
        url = "/research/review/%s/" % self.post().json()["id"]
        p = Prediction.objects.get()
        self.assertContains(self.client.get(url), "SHAP")
        self.assertEqual(
            self.client.post(url, dict(decision="fraud", comments="note")).status_code,
            400,
        )
        for name in ["uncertain", "verify", "fraud", "legitimate"]:
            self.assertEqual(
                self.client.post(
                    url, dict(decision=name, comments="note", evidence="case ref")
                ).status_code,
                302,
            )
            self.assertEqual(len(verified()), int(name in ("fraud", "legitimate")))
        self.assertEqual(Review.objects.count(), 4)
        self.assertEqual(p.score, Prediction.objects.get().score)
        self.assertContains(
            self.client.post(url, dict(decision="alternative")),
            "No valid counterfactual",
        )
        self.client.force_login(self.staff)
        self.assertEqual(
            self.client.post(url, dict(decision="alternative")).status_code, 403
        )
        self.assertEqual(self.client.post("/research/manage/").status_code, 403)

    def test_lifecycle(self):
        v = self.candidate()
        activate(v.pk, "reviewer")
        activate(self.v.pk, "reviewer")
        self.assertEqual(Version.objects.get(active=True), self.v)
        with patch.dict("os.environ", {"MIN_AP": "1.1"}), self.assertRaises(ValueError):
            activate(v.pk, "test")
        v.schema = []
        v.save()
        with self.assertRaises(ValueError):
            activate(v.pk, "test")
        v.schema = SCHEMA
        v.save()
        path(v.pk).write_bytes(b"bad")
        with self.assertRaises(ValueError):
            activate(v.pk, "test")
        self.assertEqual(Version.objects.get(active=True), self.v)
        path(self.v.pk).unlink()
        self.assertEqual(self.post().status_code, 503)

    def test_retraining(self):
        with (settings.MODEL_DIR / "training.lock").open("a+b") as f:
            self.assertTrue(locks.lock(f, locks.LOCK_EX | locks.LOCK_NB))
            with self.assertRaises(ValueError):
                train("test")
            self.assertEqual(self.post().status_code, 200)
            locks.unlock(f)
        with self.assertRaises(ValueError):
            train("test", True)
        self.assertTrue(Version.objects.filter(state="failed").exists())
        self.assertEqual(Version.objects.get(active=True), self.v)

    def test_shap_anomaly_and_drift(self):
        b = load(self.v)
        r = score(b, self.row)
        e = r["explanation"]
        self.assertAlmostEqual(
            sum(e["effects"].values()) + e["base"], e["raw"], places=5
        )
        self.assertTrue(0 <= r["score"] <= 100)
        self.assertEqual(r["unusual"], r["anomaly"] > 0)
        ref = b["reference"]
        self.assertTrue(drift(ref, ref.assign(Amount=100000))["Amount"]["warning"])
        self.assertFalse(drift(ref, ref)["Amount"]["warning"])

    def test_limits_and_csrf(self):
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.admin)
        self.assertEqual(
            c.post(
                "/api/predict/", self.row, content_type="application/json"
            ).status_code,
            403,
        )
        with patch("Service_Provider.api.time.time", return_value=123456):
            for _ in range(60):
                self.client.get("/api/status/999/")
            self.assertEqual(self.post().status_code, 429)

    def test_snapshot_and_feedback_selection(self):
        from django.core.management import call_command
        from .models import Event

        url = "/research/review/%s/" % self.post().json()["id"]
        call_command("snapshot_drift", stdout=io.StringIO())
        self.assertEqual(
            Event.objects.get(action__startswith="Drift snapshot").details["count"], 1
        )
        self.client.post(
            url, dict(decision="fraud", comments="simulation", evidence="test evidence")
        )
        with patch(
            "Service_Provider.experiments.run",
            side_effect=RuntimeError("controlled failure"),
        ) as run:
            with self.assertRaises(RuntimeError):
                train("test", True)
            self.assertEqual(run.call_args.args[1][0]["Label"], 1)
        self.assertEqual(Version.objects.get(active=True), self.v)

    def test_owner_boundary(self):
        pk = self.post().json()["id"]
        self.client.logout()
        u = ClientRegister_Model.objects.create(username="other")
        session = self.client.session
        session["userid"] = u.pk
        session.save()
        self.assertEqual(self.client.get(f"/api/status/{pk}/").status_code, 404)
