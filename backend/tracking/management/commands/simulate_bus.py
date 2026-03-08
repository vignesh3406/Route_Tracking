"""
Management command: simulate_bus

Simulates a bus transmitter by walking along a route's path coordinates
and sending PUT requests to the ingestion API every N seconds.

Usage:
    python manage.py simulate_bus --bus-id BUS001 --route-id ROUTE001

This replaces the need for a physical Pine Lab device during development.
"""

import time
import math
import requests as http_requests
from django.core.management.base import BaseCommand
from tracking.db import get_db


def interpolate_points(coords, num_points=50):
    """
    Given a list of [lng, lat] coordinates, generate `num_points`
    evenly spaced intermediate positions along the path.
    """
    if len(coords) < 2:
        return coords

    # Calculate total path length
    segments = []
    total_length = 0
    for i in range(len(coords) - 1):
        dx = coords[i + 1][0] - coords[i][0]
        dy = coords[i + 1][1] - coords[i][1]
        seg_len = math.sqrt(dx * dx + dy * dy)
        segments.append(seg_len)
        total_length += seg_len

    if total_length == 0:
        return coords

    step = total_length / num_points
    result = []
    current_dist = 0
    seg_idx = 0
    seg_progress = 0

    for _ in range(num_points):
        # Find which segment we're on
        while seg_idx < len(segments) - 1 and seg_progress > segments[seg_idx]:
            seg_progress -= segments[seg_idx]
            seg_idx += 1

        if segments[seg_idx] == 0:
            t = 0
        else:
            t = seg_progress / segments[seg_idx]

        lng = coords[seg_idx][0] + t * (coords[seg_idx + 1][0] - coords[seg_idx][0])
        lat = coords[seg_idx][1] + t * (coords[seg_idx + 1][1] - coords[seg_idx][1])
        result.append([lng, lat])

        seg_progress += step
        current_dist += step

    return result


class Command(BaseCommand):
    help = "Simulate a bus transmitter sending GPS coordinates"

    def add_arguments(self, parser):
        parser.add_argument("--bus-id", type=str, default="BUS001")
        parser.add_argument("--route-id", type=str, default="ROUTE001")
        parser.add_argument("--interval", type=float, default=2.0,
                            help="Seconds between updates")
        parser.add_argument("--api-url", type=str,
                            default="http://localhost:8000/api",
                            help="Base API URL")
        parser.add_argument("--loops", type=int, default=0,
                            help="Number of loops (0 = infinite)")

    def handle(self, *args, **options):
        bus_id = options["bus_id"]
        route_id = options["route_id"]
        interval = options["interval"]
        api_url = options["api_url"].rstrip("/")
        max_loops = options["loops"]

        db = get_db()
        route = db.routes.find_one({"route_id": route_id})
        if not route:
            self.stderr.write(self.style.ERROR(f"Route {route_id} not found. Run seed_routes first."))
            return

        path_coords = route["path"]["coordinates"]
        points = interpolate_points(path_coords, num_points=80)
        url = f"{api_url}/bus/{bus_id}/location/"

        self.stdout.write(self.style.SUCCESS(
            f"\n🚌 Simulating {bus_id} on {route['route_name']}\n"
            f"   {len(points)} waypoints, {interval}s interval\n"
            f"   API: {url}\n"
        ))

        loop_count = 0
        try:
            while True:
                # Forward pass
                for i, point in enumerate(points):
                    lng, lat = point
                    payload = {
                        "lat": lat,
                        "lng": lng,
                        "route_id": route_id,
                        "route_name": route["route_name"],
                    }
                    try:
                        resp = http_requests.put(url, json=payload, timeout=5)
                        status_str = "✓" if resp.status_code == 200 else f"✗ {resp.status_code}"
                    except http_requests.ConnectionError:
                        status_str = "✗ connection failed"

                    self.stdout.write(
                        f"  [{i+1}/{len(points)}] {status_str}  "
                        f"lat={lat:.5f}  lng={lng:.5f}"
                    )
                    time.sleep(interval)

                # Reverse pass (bus goes back along the route)
                for i, point in enumerate(reversed(points)):
                    lng, lat = point
                    payload = {
                        "lat": lat,
                        "lng": lng,
                        "route_id": route_id,
                        "route_name": route["route_name"],
                    }
                    try:
                        resp = http_requests.put(url, json=payload, timeout=5)
                        status_str = "✓" if resp.status_code == 200 else f"✗ {resp.status_code}"
                    except http_requests.ConnectionError:
                        status_str = "✗ connection failed"

                    self.stdout.write(
                        f"  [R {i+1}/{len(points)}] {status_str}  "
                        f"lat={lat:.5f}  lng={lng:.5f}"
                    )
                    time.sleep(interval)

                loop_count += 1
                if max_loops > 0 and loop_count >= max_loops:
                    break

        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING("\n\nSimulation stopped."))
