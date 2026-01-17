from django.urls import path
from .views import availability, book_slot, google_login, oauth2callback

urlpatterns = [
    path('availability/', availability),
    path('book/', book_slot),
    path('google/login/', google_login),
    path('oauth2callback/', oauth2callback),
]
