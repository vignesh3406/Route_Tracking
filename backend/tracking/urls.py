"""
URL patterns for the tracking API.
"""

from django.urls import path
from tracking import views

urlpatterns = [
    path("bus/<str:bus_id>/location/", views.update_bus_location, name="update_bus_location"),
    path("routes/", views.list_routes, name="list_routes"),
    path("buses/", views.list_buses, name="list_buses"),
    path("buses/nearby/", views.buses_nearby, name="buses_nearby"),
]
