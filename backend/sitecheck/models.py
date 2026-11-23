from django.db import models
from django.contrib.postgres.fields import ArrayField

# Create your models here.


class SiteVisit(models.Model):
    domain = models.CharField(max_length=255)
    checked_at = models.DateTimeField(auto_now_add=True)
    http_status = models.IntegerField(null=True)
    error = models.CharField(max_length=100, null=True)
    phone_hint = models.CharField(max_length=20, null=True)
    postcode = models.CharField(max_length=4, null=True)
    technologies = ArrayField(models.CharField(max_length=50), default=list)
    robots_allow = models.BooleanField(null=True)