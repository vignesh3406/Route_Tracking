"""
REST API views for the tracking system.

Endpoints:
  PUT  /api/bus/<bus_id>/location/   — Ingest coordinates from transmitter
  GET  /api/routes/                  — List all routes
  GET  /api/buses/                   — List active buses (optional ?route_id=)
  GET  /api/buses/nearby/            — Geospatial proximity search
"""

import datetime
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

from tracking.db import get_db


@api_view(["PUT"])
def update_bus_location(request, bus_id):
    """
    Receive { lat, lng, route_id?, route_name? } from a transmitter,
    upsert the bus document, and broadcast via Channels.
    """
    data = request.data
    lat = data.get("lat")
    lng = data.get("lng")

    if lat is None or lng is None:
        return Response(
            {"error": "lat and lng are required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    lat = float(lat)
    lng = float(lng)
    route_id = data.get("route_id", "UNKNOWN")
    route_name = data.get("route_name", "")
    now = datetime.datetime.utcnow()

    db = get_db()
    db.buses.update_one(
        {"bus_id": bus_id},
        {
            "$set": {
                "bus_id": bus_id,
                "route_id": route_id,
                "route_name": route_name,
                "is_active": True,
                "current_location": {
                    "type": "Point",
                    "coordinates": [lng, lat],  # GeoJSON is [lng, lat]
                },
                "last_updated": now,
            }
        },
        upsert=True,
    )

    # Broadcast to all WebSocket subscribers of this route
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f"route_{route_id}",
        {
            "type": "bus.location.update",
            "bus_id": bus_id,
            "lat": lat,
            "lng": lng,
            "route_id": route_id,
            "route_name": route_name,
            "timestamp": now.isoformat(),
        },
    )

    return Response({"status": "ok", "bus_id": bus_id})


@api_view(["GET"])
def list_routes(request):
    """Return all routes."""
    db = get_db()
    routes = list(db.routes.find({}, {"_id": 0}))
    return Response(routes)


@api_view(["GET"])
def list_buses(request):
    """
    Return active buses.  Optional query param: ?route_id=ROUTE001
    """
    db = get_db()
    query = {"is_active": True}
    route_id = request.query_params.get("route_id")
    if route_id:
        query["route_id"] = route_id

    buses = list(db.buses.find(query, {"_id": 0}))
    # Convert datetime for JSON serialization
    for bus in buses:
        if "last_updated" in bus:
            bus["last_updated"] = bus["last_updated"].isoformat()
    return Response(buses)


@api_view(["GET"])
def buses_nearby(request):
    """
    Proximity search.
    Query params: lat, lng, radius (metres, default 5000).
    """
    lat = request.query_params.get("lat")
    lng = request.query_params.get("lng")
    radius = int(request.query_params.get("radius", 5000))

    if lat is None or lng is None:
        return Response(
            {"error": "lat and lng query params are required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    db = get_db()
    buses = list(
        db.buses.find(
            {
                "current_location": {
                    "$near": {
                        "$geometry": {
                            "type": "Point",
                            "coordinates": [float(lng), float(lat)],
                        },
                        "$maxDistance": radius,
                    }
                },
                "is_active": True,
            },
            {"_id": 0},
        )
    )
    for bus in buses:
        if "last_updated" in bus:
            bus["last_updated"] = bus["last_updated"].isoformat()
    return Response(buses)
