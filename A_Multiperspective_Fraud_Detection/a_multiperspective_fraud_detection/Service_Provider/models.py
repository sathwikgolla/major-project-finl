from django.db import models
from django.conf import settings


class Version(models.Model):
    created = models.DateTimeField(auto_now_add=True)
    state = models.CharField(max_length=20, default="training")
    report = models.JSONField(default=dict)
    schema = models.JSONField(default=list)
    digest = models.CharField(max_length=64, blank=True)
    error = models.CharField(max_length=100, blank=True)
    active = models.BooleanField(default=False)


class Event(models.Model):
    actor = models.CharField(max_length=160)
    action = models.CharField(max_length=120)
    created = models.DateTimeField(auto_now_add=True)
    details = models.JSONField(default=dict)


class Prediction(models.Model):
    record = models.OneToOneField(
        "Remote_User.fraud_detection", on_delete=models.PROTECT
    )
    owner = models.ForeignKey(
        "Remote_User.ClientRegister_Model", null=True, on_delete=models.PROTECT
    )
    version = models.ForeignKey(Version, on_delete=models.PROTECT)
    token = models.CharField(max_length=64, unique=True)
    created = models.DateTimeField(auto_now_add=True)
    score = models.FloatField()
    band = models.CharField(max_length=16)
    flag = models.BooleanField()
    anomaly = models.FloatField()
    unusual = models.BooleanField()
    reasons = models.JSONField()
    priority = models.IntegerField()
    explanation = models.JSONField()
    status = models.CharField(max_length=20)
    predict_ms = models.FloatField()
    explain_ms = models.FloatField()
    load_ms = models.FloatField()
    total_ms = models.FloatField(default=0)


class Review(models.Model):
    prediction = models.ForeignKey(Prediction, on_delete=models.PROTECT)
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    decision = models.CharField(max_length=20)
    comments = models.TextField()
    evidence = models.CharField(max_length=300)
    label = models.BooleanField(null=True)
