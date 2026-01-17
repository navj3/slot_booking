from datetime import datetime, timedelta, time
import pytz

IST = pytz.timezone("Asia/Kolkata")

def generate_slots(date):
    slots = []
    start = datetime.combine(date, time(10, 0))
    end = datetime.combine(date, time(18, 0))

    while start < end:
        slot_end = start + timedelta(minutes=30)
        slots.append((start, slot_end))
        start = slot_end

    return slots

def overlaps(slot_start, slot_end, event_start, event_end):
    return slot_start < event_end and slot_end > event_start
