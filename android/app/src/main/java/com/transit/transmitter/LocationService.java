package com.transit.transmitter;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.location.Location;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.NetworkRequest;
import android.os.Build;
import android.os.IBinder;
import android.os.Looper;
import android.util.Log;

import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.core.app.NotificationCompat;

import com.google.android.gms.location.FusedLocationProviderClient;
import com.google.android.gms.location.LocationCallback;
import com.google.android.gms.location.LocationRequest;
import com.google.android.gms.location.LocationResult;
import com.google.android.gms.location.LocationServices;
import com.google.android.gms.location.Priority;

import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * LocationService — Foreground Service that continuously reads GPS coordinates
 * and sends them to the Django backend via PUT requests.
 *
 * Dead-zone handling: if the network is unavailable, coordinates are cached
 * in SQLite (via LocationCache) and batch-uploaded when connectivity resumes.
 */
public class LocationService extends Service {

    private static final String TAG = "LocationService";
    private static final String CHANNEL_ID = "transit_tracking_channel";

    // ---- Configuration ----
    private static final String API_BASE_URL = "http://YOUR_SERVER:8000/api";
    private static final String BUS_ID = "BUS001";
    private static final String ROUTE_ID = "ROUTE001";
    private static final String ROUTE_NAME = "Majestic → Electronic City";
    private static final long POLLING_INTERVAL_MS = 5000; // 5 seconds

    private FusedLocationProviderClient fusedLocationClient;
    private LocationCallback locationCallback;
    private LocationCache locationCache;
    private ExecutorService executorService;
    private boolean isNetworkAvailable = true;
    private ConnectivityManager.NetworkCallback networkCallback;

    @Override
    public void onCreate() {
        super.onCreate();
        fusedLocationClient = LocationServices.getFusedLocationProviderClient(this);
        locationCache = new LocationCache(this);
        executorService = Executors.newSingleThreadExecutor();

        createNotificationChannel();
        startForeground(1, buildNotification("Tracking active…"));
        registerNetworkCallback();
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        startLocationUpdates();
        return START_STICKY; // Restart if killed by OS
    }

    @Nullable
    @Override
    public IBinder onBind(Intent intent) {
        return null; // Not a bound service
    }

    @Override
    public void onDestroy() {
        super.onDestroy();
        if (locationCallback != null) {
            fusedLocationClient.removeLocationUpdates(locationCallback);
        }
        if (networkCallback != null) {
            ConnectivityManager cm = (ConnectivityManager) getSystemService(Context.CONNECTIVITY_SERVICE);
            cm.unregisterNetworkCallback(networkCallback);
        }
        executorService.shutdown();
    }

    // ---- Location Updates ----

    @SuppressWarnings("MissingPermission")
    private void startLocationUpdates() {
        LocationRequest request = new LocationRequest.Builder(POLLING_INTERVAL_MS)
                .setPriority(Priority.PRIORITY_HIGH_ACCURACY)
                .setMinUpdateIntervalMillis(POLLING_INTERVAL_MS / 2)
                .build();

        locationCallback = new LocationCallback() {
            @Override
            public void onLocationResult(@NonNull LocationResult result) {
                Location location = result.getLastLocation();
                if (location == null) return;

                double lat = location.getLatitude();
                double lng = location.getLongitude();
                long timestamp = System.currentTimeMillis();

                Log.d(TAG, String.format("GPS: %.6f, %.6f", lat, lng));

                if (isNetworkAvailable) {
                    executorService.execute(() -> sendLocation(lat, lng, timestamp));
                } else {
                    // Dead zone — cache locally
                    locationCache.insert(lat, lng, timestamp);
                    Log.w(TAG, "Dead zone — cached coordinate");
                }
            }
        };

        fusedLocationClient.requestLocationUpdates(request, locationCallback, Looper.getMainLooper());
    }

    // ---- Network Transmission ----

    private void sendLocation(double lat, double lng, long timestamp) {
        try {
            URL url = new URL(API_BASE_URL + "/bus/" + BUS_ID + "/location/");
            HttpURLConnection conn = (HttpURLConnection) url.openConnection();
            conn.setRequestMethod("PUT");
            conn.setRequestProperty("Content-Type", "application/json");
            conn.setDoOutput(true);
            conn.setConnectTimeout(5000);
            conn.setReadTimeout(5000);

            String json = String.format(
                    "{\"lat\":%.6f,\"lng\":%.6f,\"route_id\":\"%s\",\"route_name\":\"%s\"}",
                    lat, lng, ROUTE_ID, ROUTE_NAME
            );

            try (OutputStream os = conn.getOutputStream()) {
                os.write(json.getBytes(StandardCharsets.UTF_8));
            }

            int responseCode = conn.getResponseCode();
            if (responseCode == 200) {
                Log.d(TAG, "✓ Location sent successfully");
            } else {
                Log.w(TAG, "✗ Server responded: " + responseCode);
                // Cache on server error for retry
                locationCache.insert(lat, lng, timestamp);
            }

            conn.disconnect();
        } catch (Exception e) {
            Log.e(TAG, "✗ Send failed: " + e.getMessage());
            locationCache.insert(lat, lng, timestamp);
        }
    }

    // ---- Dead-Zone: Network Monitoring & Batch Upload ----

    private void registerNetworkCallback() {
        ConnectivityManager cm = (ConnectivityManager) getSystemService(Context.CONNECTIVITY_SERVICE);
        NetworkRequest request = new NetworkRequest.Builder()
                .addCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                .build();

        networkCallback = new ConnectivityManager.NetworkCallback() {
            @Override
            public void onAvailable(@NonNull Network network) {
                Log.d(TAG, "Network available — uploading cached coordinates");
                isNetworkAvailable = true;
                executorService.execute(() -> uploadCachedLocations());
            }

            @Override
            public void onLost(@NonNull Network network) {
                Log.w(TAG, "Network lost — entering dead-zone mode");
                isNetworkAvailable = false;
            }
        };

        cm.registerNetworkCallback(request, networkCallback);
    }

    private void uploadCachedLocations() {
        List<LocationCache.CachedLocation> cached = locationCache.getAll();
        if (cached.isEmpty()) return;

        Log.d(TAG, "Batch uploading " + cached.size() + " cached locations");

        for (LocationCache.CachedLocation loc : cached) {
            sendLocation(loc.lat, loc.lng, loc.timestamp);
            locationCache.delete(loc.id);
        }
    }

    // ---- Notification ----

    private void createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel channel = new NotificationChannel(
                    CHANNEL_ID,
                    "Transit Tracking",
                    NotificationManager.IMPORTANCE_LOW
            );
            channel.setDescription("Shows when bus location tracking is active");
            NotificationManager nm = getSystemService(NotificationManager.class);
            nm.createNotificationChannel(channel);
        }
    }

    private Notification buildNotification(String text) {
        return new NotificationCompat.Builder(this, CHANNEL_ID)
                .setContentTitle("TransitPulse Tracker")
                .setContentText(text)
                .setSmallIcon(android.R.drawable.ic_menu_mylocation)
                .setPriority(NotificationCompat.PRIORITY_LOW)
                .setOngoing(true)
                .build();
    }
}
