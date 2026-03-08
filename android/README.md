# Android Transmitter — Pine Lab Device

## Architecture

The Android transmitter runs as a **Foreground Service** on the Pine Lab device, ensuring the OS does not kill the GPS process. It sends the bus's GPS coordinates to the Django backend via PUT requests every 5 seconds.

### Key Components

| File | Purpose |
|------|---------|
| `LocationService.java` | Foreground Service with `FusedLocationProviderClient` |
| `LocationCache.java` | SQLite helper for offline coordinate caching (dead-zone handling) |

### Flow

```
GPS Fix → LocationService.onLocationChanged()
  ├─ Network available? → PUT /api/bus/{bus_id}/location/
  └─ No network (dead zone)?
       └─ Cache to SQLite → On reconnect, batch-upload all cached entries
```

### Setup

1. **Requirements**: Android 8.0+, Google Play Services (for Fused Location).
2. **Permissions**: `ACCESS_FINE_LOCATION`, `ACCESS_COARSE_LOCATION`, `FOREGROUND_SERVICE`, `INTERNET`.
3. **Configuration**: Set `API_BASE_URL` in `LocationService.java` to point to your Django backend.
4. **Build**: Open in Android Studio, build APK, deploy to Pine Lab device.

### Dead-Zone Handling

When the device loses network connectivity:
- Coordinates are stored in a local SQLite database with timestamps.
- A `ConnectivityManager` callback monitors network state.
- On reconnect, all cached coordinates are batch-uploaded as sequential PUT requests.
- Successfully uploaded entries are deleted from the cache.
