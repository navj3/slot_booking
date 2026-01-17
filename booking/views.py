from rest_framework.decorators import api_view
from rest_framework.response import Response
from datetime import datetime
from django.db import transaction
from django.shortcuts import redirect, HttpResponse
from google_auth_oauthlib.flow import Flow
from django.conf import settings
from django.utils import timezone
import os

from .models import SlotBooking, GoogleAccount
from .google_calendar import get_calendar_service
from .utils import generate_slots, overlaps

CREDENTIALS_FILE = os.path.join(settings.BASE_DIR, 'slot_booking', 'credentials.json')

# Use a single redirect URI everywhere
REDIRECT_URI = 'http://127.0.0.1:8000/booking/oauth2callback/'



def google_login(request):
    flow = Flow.from_client_secrets_file(
    CREDENTIALS_FILE,
    scopes=['https://www.googleapis.com/auth/calendar'],
    redirect_uri=REDIRECT_URI
)
    auth_url, _ = flow.authorization_url(prompt='consent')
    return redirect(auth_url)


def oauth2callback(request):
    flow = Flow.from_client_secrets_file(  
    CREDENTIALS_FILE,
    scopes=['https://www.googleapis.com/auth/calendar'],
    redirect_uri=REDIRECT_URI
)

    flow.fetch_token(authorization_response=request.build_absolute_uri())
    creds = flow.credentials

    # Save credentials in DB
    GoogleAccount.objects.update_or_create(
        id=1,  # assume single Google account for now
        defaults={
            'access_token': creds.token,
            'refresh_token': creds.refresh_token,
            'token_expiry': timezone.now() + timezone.timedelta(seconds=creds.expiry),
            'calendar_id': 'primary',
        }
    )

    return HttpResponse("Google account connected successfully!")


@api_view(['GET'])
def availability(request):
    date_str = request.GET.get('date')
    if not date_str:
        return Response({"error": "date is required"}, status=400)

    date = datetime.strptime(date_str, "%Y-%m-%d").date()
    try:
        service = get_calendar_service()
    except Exception as e:
        return Response({"error": str(e)}, status=400)

    events = service.events().list(
        calendarId='primary',
        timeMin=f"{date}T00:00:00+05:30",
        timeMax=f"{date}T23:59:59+05:30"
    ).execute().get('items', [])

    busy = []
    for e in events:
        if 'dateTime' in e['start']:
            start = datetime.fromisoformat(e['start']['dateTime'])
            end = datetime.fromisoformat(e['end']['dateTime'])
            busy.append((start, end))

    available = []
    for slot_start, slot_end in generate_slots(date):
        if not any(overlaps(slot_start, slot_end, b_start, b_end) for b_start, b_end in busy):
            available.append({
                "start": slot_start.strftime("%H:%M"),
                "end": slot_end.strftime("%H:%M")
            })

    return Response(available)


@api_view(['POST'])
def book_slot(request):
    data = request.data
    date = datetime.strptime(data['date'], "%Y-%m-%d").date()
    start_dt = datetime.combine(date, datetime.strptime(data['start_time'], "%H:%M").time())
    end_dt = datetime.combine(date, datetime.strptime(data['end_time'], "%H:%M").time())

    if SlotBooking.objects.filter(start_datetime=start_dt, end_datetime=end_dt, status="BOOKED").exists():
        return Response({"error": "Slot already booked"}, status=400)

    service = get_calendar_service()

    event = {
        'summary': data['title'],
        'description': data['description'],
        'start': {'dateTime': start_dt.isoformat(), 'timeZone': 'Asia/Kolkata'},
        'end': {'dateTime': end_dt.isoformat(), 'timeZone': 'Asia/Kolkata'},
    }

    with transaction.atomic():
        created_event = service.events().insert(calendarId='primary', body=event).execute()
        SlotBooking.objects.create(
            start_datetime=start_dt,
            end_datetime=end_dt,
            google_event_id=created_event['id'],
            status="BOOKED"
        )

    return Response({"message": "Booked successfully"})
