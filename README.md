# 🚍 TransitPulse — Real-Time IoT Bus Tracking System

A full-stack real-time IoT transit tracking platform. Android devices on buses push GPS coordinates to a Django backend, which persists them in MongoDB (geospatially indexed), broadcasts live updates over Redis pub/sub → Django Channels WebSocket, and a React frontend renders smooth bus movement on an interactive dark-mode map.

---

## Architecture

```
┌──────────────────┐     PUT /api/bus/{id}/location/
│  Pine Lab Device  │ ──────────────────────────────────┐
│  (Android FGS)   │                                    │
└──────────────────┘                                    ▼
                                              ┌──────────────────┐
                                              │   Django + DRF    │
                                              │  (Daphne ASGI)    │
                                              │                   │
                                              │  REST Ingestion   │
                                              │  + Channels WS    │
                                              └────────┬──────────┘
                                                       │
                                    ┌──────────────────┼──────────────────┐
                                    ▼                  ▼                  ▼
                             ┌────────────┐   ┌──────────────┐   ┌──────────────┐
                             │   MongoDB   │   │    Redis      │   │   React.js   │
                             │  (GeoJSON   │   │ (Channel Pub/ │   │  (Leaflet +  │
                             │  2dsphere)  │   │   Sub Layer)  │   │  WebSocket)  │
                             └────────────┘   └──────────────┘   └──────────────┘
```

## Quick Start (Docker)

```bash
# 1. Build and start all services
docker-compose up --build -d

# 2. Seed sample routes into MongoDB
docker-compose exec web python manage.py seed_routes

# 3. Simulate a bus transmitter (walks along Route 1)
docker-compose exec web python manage.py simulate_bus --bus-id BUS001 --route-id ROUTE001

# 4. Open the frontend
#    http://localhost:5173
```

## Quick Start (Local Dev — no Docker)

**Prerequisites**: Python 3.11+, Node 18+, MongoDB running on `localhost:27017`, Redis on `localhost:6379`.

```bash
# Backend
cd backend
pip install -r requirements.txt
python manage.py migrate            # Django auth tables (SQLite)
python manage.py seed_routes         # Seed MongoDB with sample routes
daphne -b 0.0.0.0 -p 8000 config.asgi:application

# Frontend (new terminal)
cd frontend
npm install
npm run dev                          # http://localhost:5173

# Simulator (new terminal)
cd backend
python manage.py simulate_bus --bus-id BUS001 --route-id ROUTE001
```

## Project Structure

```
proj/
├── docker-compose.yml          # Docker orchestration
├── Dockerfile                  # Django/Daphne container
├── backend/
│   ├── config/                 # Django project settings
│   │   ├── settings.py         # ASGI, Channels, MongoDB, Redis config
│   │   ├── asgi.py             # ProtocolTypeRouter (HTTP + WS)
│   │   ├── wsgi.py             # WSGI for Gunicorn
│   │   └── urls.py             # Root URL routing
│   ├── tracking/               # Core tracking app
│   │   ├── db.py               # pymongo helpers + 2dsphere indexes
│   │   ├── views.py            # REST API (ingestion, routes, nearby)
│   │   ├── consumers.py        # WebSocket consumer (live updates)
│   │   ├── routing.py          # WS URL patterns
│   │   └── management/commands/
│   │       ├── seed_routes.py  # Seed sample Bangalore routes
│   │       └── simulate_bus.py # Bus transmitter simulator
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx             # Root layout (sidebar + map)
│   │   ├── index.css           # Dark-mode design system
│   │   ├── components/
│   │   │   ├── MapView.jsx     # Leaflet map + route + bus markers
│   │   │   ├── BusMarker.jsx   # Animated bus icon + popup
│   │   │   └── RouteList.jsx   # Sidebar route list
│   │   └── hooks/
│   │       └── useBusTracking.js   # WebSocket + RAF interpolation
│   ├── vite.config.js          # Dev proxy for /api and /ws
│   └── Dockerfile
├── android/                    # Pine Lab transmitter reference
│   ├── README.md
│   └── app/src/main/java/com/transit/transmitter/
│       ├── LocationService.java    # Foreground GPS service
│       └── LocationCache.java      # SQLite dead-zone cache
└── deploy/                     # Production configs
    ├── nginx.conf              # SSL, WS routing, static files
    └── supervisord.conf        # Gunicorn + Daphne + Redis
```

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `PUT` | `/api/bus/{bus_id}/location/` | Ingest GPS `{ lat, lng, route_id }` |
| `GET` | `/api/routes/` | List all routes |
| `GET` | `/api/buses/?route_id=X` | List active buses (optional filter) |
| `GET` | `/api/buses/nearby/?lat=X&lng=Y&radius=Z` | Geospatial proximity search |

## WebSocket

Connect to `ws://host/ws/tracking/{route_id}/` to receive live bus position updates:

```json
{
  "type": "bus_location_update",
  "bus_id": "BUS001",
  "lat": 12.9567,
  "lng": 77.7009,
  "route_id": "ROUTE001",
  "route_name": "Majestic → Electronic City",
  "timestamp": "2026-03-03T17:30:00.000000"
}
```

## Key Design Decisions

- **pymongo over djongo**: Direct MongoDB access gives full control over GeoJSON and `$near` queries.
- **RAF marker interpolation**: Bus icons glide smoothly between GPS updates instead of teleporting.
- **CartoDB Dark Matter tiles**: Matches the premium dark-mode UI.
- **Dead-zone SQLite cache** (Android): Coordinates are never lost even without network.
- **Redis channel layer**: Ensures WebSocket broadcasts scale horizontally.

## License

MIT
