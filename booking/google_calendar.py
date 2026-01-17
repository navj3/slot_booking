from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from django.utils import timezone
from .models import GoogleAccount
import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CREDENTIALS_FILE = os.path.join(BASE_DIR, "credentials.json")

def get_calendar_service():
    account = GoogleAccount.objects.first()
    if not account:
        raise Exception("Google account not connected")

    creds = Credentials(
        token=account.access_token,
        refresh_token=account.refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=json.load(open(CREDENTIALS_FILE))['web']['client_id'],
        client_secret=json.load(open(CREDENTIALS_FILE))['web']['client_secret']
    )

    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        account.access_token = creds.token
        account.token_expiry = timezone.now()
        account.save()

    return build('calendar', 'v3', credentials=creds)
