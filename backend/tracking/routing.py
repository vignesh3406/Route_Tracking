"""
WebSocket URL routing for Django Channels.
"""

from django.urls import re_path
from tracking.consumers import BusTrackingConsumer

websocket_urlpatterns = [
    re_path(r"ws/tracking/(?P<route_id>\w+)/$", BusTrackingConsumer.as_asgi()),
]
