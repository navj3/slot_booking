from django.db import models

class GoogleAccount(models.Model):
    access_token = models.TextField()
    refresh_token = models.TextField()
    token_expiry = models.DateTimeField()
    calendar_id = models.CharField(max_length=255, default='primary')
    created_at = models.DateTimeField(auto_now_add=True)

class SlotBooking(models.Model):
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    status = models.CharField(max_length=20, default='BOOKED')
    google_event_id = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

