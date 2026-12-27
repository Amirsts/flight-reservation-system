from django.urls import path

from . import views

app_name = "staff"
urlpatterns = [
    path("flights/", views.flights, name="flights"),
    path("flights/new/", views.flight_form, name="flight_new"),
    path("flights/<int:pk>/", views.flight_form, name="flight_edit"),
    path("bookings/", views.bookings, name="bookings"),
    path("bookings/<int:pk>/", views.booking_detail, name="booking"),
    path("bookings/<int:pk>/cancel/", views.cancel, name="cancel"),
]
