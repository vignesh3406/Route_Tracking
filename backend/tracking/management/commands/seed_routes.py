"""
Management command: seed_routes

Seeds the MongoDB `routes` collection with sample routes
(Bangalore city bus routes as example data).
"""

from django.core.management.base import BaseCommand
from tracking.db import get_db


SAMPLE_ROUTES = [
    {
        "route_id": "ROUTE001",
        "route_name": "Majestic → Electronic City",
        "color": "#FF6B35",
        "stops": [
            {"name": "Majestic Bus Station", "lat": 12.9767, "lng": 77.5713},
            {"name": "Town Hall", "lat": 12.9656, "lng": 77.5751},
            {"name": "Lalbagh", "lat": 12.9507, "lng": 77.5848},
            {"name": "Jayanagar 4th Block", "lat": 12.9254, "lng": 77.5835},
            {"name": "BTM Layout", "lat": 12.9166, "lng": 77.6101},
            {"name": "Silk Board Junction", "lat": 12.9172, "lng": 77.6227},
            {"name": "Bommanahalli", "lat": 12.9047, "lng": 77.6246},
            {"name": "Electronic City Phase 1", "lat": 12.8456, "lng": 77.6603},
        ],
        "path": {
            "type": "LineString",
            "coordinates": [
                [77.5713, 12.9767],
                [77.5751, 12.9656],
                [77.5848, 12.9507],
                [77.5835, 12.9254],
                [77.6101, 12.9166],
                [77.6227, 12.9172],
                [77.6246, 12.9047],
                [77.6603, 12.8456],
            ],
        },
    },
    {
        "route_id": "ROUTE002",
        "route_name": "Whitefield → Koramangala",
        "color": "#4ECDC4",
        "stops": [
            {"name": "Whitefield Bus Stop", "lat": 12.9698, "lng": 77.7500},
            {"name": "ITPL", "lat": 12.9857, "lng": 77.7315},
            {"name": "Marathahalli", "lat": 12.9567, "lng": 77.7009},
            {"name": "Indiranagar", "lat": 12.9719, "lng": 77.6412},
            {"name": "Domlur", "lat": 12.9611, "lng": 77.6387},
            {"name": "Koramangala", "lat": 12.9352, "lng": 77.6245},
        ],
        "path": {
            "type": "LineString",
            "coordinates": [
                [77.7500, 12.9698],
                [77.7315, 12.9857],
                [77.7009, 12.9567],
                [77.6412, 12.9719],
                [77.6387, 12.9611],
                [77.6245, 12.9352],
            ],
        },
    },
    {
        "route_id": "ROUTE003",
        "route_name": "Hebbal → Banashankari",
        "color": "#A855F7",
        "stops": [
            {"name": "Hebbal Flyover", "lat": 13.0358, "lng": 77.5970},
            {"name": "Mekhri Circle", "lat": 13.0067, "lng": 77.5823},
            {"name": "Sadashivanagar", "lat": 13.0025, "lng": 77.5747},
            {"name": "Majestic", "lat": 12.9767, "lng": 77.5713},
            {"name": "Basavanagudi", "lat": 12.9421, "lng": 77.5740},
            {"name": "Banashankari", "lat": 12.9255, "lng": 77.5468},
        ],
        "path": {
            "type": "LineString",
            "coordinates": [
                [77.5970, 13.0358],
                [77.5823, 13.0067],
                [77.5747, 13.0025],
                [77.5713, 12.9767],
                [77.5740, 12.9421],
                [77.5468, 12.9255],
            ],
        },
    },
]


class Command(BaseCommand):
    help = "Seed sample bus routes into MongoDB"

    def handle(self, *args, **options):
        db = get_db()
        for route in SAMPLE_ROUTES:
            db.routes.update_one(
                {"route_id": route["route_id"]},
                {"$set": route},
                upsert=True,
            )
            self.stdout.write(
                self.style.SUCCESS(f"  ✓ {route['route_id']}: {route['route_name']}")
            )
        self.stdout.write(self.style.SUCCESS(f"\nSeeded {len(SAMPLE_ROUTES)} routes."))
