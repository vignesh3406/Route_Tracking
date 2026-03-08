"""
MongoDB connection helper — provides a single shared MongoClient
and ensures geospatial indexes.
"""

import pymongo
from django.conf import settings

_client = None
_db = None


def get_db():
    """Return the pymongo Database handle (lazy singleton)."""
    global _client, _db
    if _db is None:
        _client = pymongo.MongoClient(settings.MONGO_URI)
        _db = _client[settings.MONGO_DB_NAME]
    return _db


def ensure_indexes():
    """Create 2dsphere index on buses.current_location for $near queries."""
    db = get_db()
    db.buses.create_index([("current_location", pymongo.GEOSPHERE)])
    db.buses.create_index("bus_id", unique=True)
    db.buses.create_index("route_id")
    db.routes.create_index("route_id", unique=True)
