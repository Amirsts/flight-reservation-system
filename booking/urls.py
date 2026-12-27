from django.urls import path

from . import views

app_name = "booking"
urlpatterns = [
    path("", views.search, name="search"),
    path("flights/<int:pk>/", views.flight_detail, name="flight"),
    path("flights/<int:pk>/book/", views.book, name="book"),
    path("bookings/", views.my_bookings, name="mine"),
    path("bookings/<int:pk>/", views.booking_detail, name="detail"),
    path("bookings/<int:pk>/pay/", views.pay, name="pay"),
    path("bookings/<int:pk>/cancel/", views.cancel, name="cancel"),
]
