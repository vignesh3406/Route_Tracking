"""
WebSocket consumer for real-time bus tracking.

Clients connect to  ws/tracking/<route_id>/  and receive live
position updates for every bus on that route.
"""

import json
from channels.generic.websocket import AsyncWebsocketConsumer


class BusTrackingConsumer(AsyncWebsocketConsumer):
    """
    Async WebSocket consumer.

    On connect  → join the channel group  route_<route_id>
    On disconnect → leave the group
    bus.location.update → push { bus_id, lat, lng, timestamp } to client
    """

    async def connect(self):
        self.route_id = self.scope["url_route"]["kwargs"]["route_id"]
        self.group_name = f"route_{self.route_id}"

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

        # Send acknowledgement to the client
        await self.send(text_data=json.dumps({
            "type": "connected",
            "route_id": self.route_id,
            "message": f"Subscribed to live updates for route {self.route_id}",
        }))

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        """
        Clients can send { "action": "ping" } for keep-alive.
        We don't require inbound data otherwise.
        """
        if text_data:
            data = json.loads(text_data)
            if data.get("action") == "ping":
                await self.send(text_data=json.dumps({"type": "pong"}))

    # ----- Channel-layer event handlers -----

    async def bus_location_update(self, event):
        """Called when group_send fires a bus.location.update message."""
        await self.send(text_data=json.dumps({
            "type": "bus_location_update",
            "bus_id": event["bus_id"],
            "lat": event["lat"],
            "lng": event["lng"],
            "route_id": event["route_id"],
            "route_name": event.get("route_name", ""),
            "timestamp": event["timestamp"],
        }))
