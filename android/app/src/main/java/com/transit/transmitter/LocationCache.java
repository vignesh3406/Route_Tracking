package com.transit.transmitter;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;

import java.util.ArrayList;
import java.util.List;

/**
 * LocationCache — SQLite helper for offline coordinate caching.
 *
 * When the bus enters a dead zone (no network), GPS coordinates
 * are stored here. On network reconnect, they are batch-uploaded
 * and then deleted from the cache.
 */
public class LocationCache extends SQLiteOpenHelper {

    private static final String DB_NAME = "transit_cache.db";
    private static final int DB_VERSION = 1;
    private static final String TABLE = "cached_locations";

    public LocationCache(Context context) {
        super(context, DB_NAME, null, DB_VERSION);
    }

    @Override
    public void onCreate(SQLiteDatabase db) {
        db.execSQL(
            "CREATE TABLE " + TABLE + " (" +
            "  id INTEGER PRIMARY KEY AUTOINCREMENT," +
            "  lat REAL NOT NULL," +
            "  lng REAL NOT NULL," +
            "  timestamp INTEGER NOT NULL" +
            ")"
        );
    }

    @Override
    public void onUpgrade(SQLiteDatabase db, int oldVersion, int newVersion) {
        db.execSQL("DROP TABLE IF EXISTS " + TABLE);
        onCreate(db);
    }

    /**
     * Store a coordinate for later upload.
     */
    public void insert(double lat, double lng, long timestamp) {
        SQLiteDatabase db = getWritableDatabase();
        ContentValues values = new ContentValues();
        values.put("lat", lat);
        values.put("lng", lng);
        values.put("timestamp", timestamp);
        db.insert(TABLE, null, values);
    }

    /**
     * Retrieve all cached coordinates (oldest first).
     */
    public List<CachedLocation> getAll() {
        List<CachedLocation> results = new ArrayList<>();
        SQLiteDatabase db = getReadableDatabase();
        Cursor cursor = db.query(TABLE, null, null, null, null, null, "timestamp ASC");

        while (cursor.moveToNext()) {
            CachedLocation loc = new CachedLocation();
            loc.id = cursor.getLong(cursor.getColumnIndexOrThrow("id"));
            loc.lat = cursor.getDouble(cursor.getColumnIndexOrThrow("lat"));
            loc.lng = cursor.getDouble(cursor.getColumnIndexOrThrow("lng"));
            loc.timestamp = cursor.getLong(cursor.getColumnIndexOrThrow("timestamp"));
            results.add(loc);
        }

        cursor.close();
        return results;
    }

    /**
     * Delete a single cached entry after successful upload.
     */
    public void delete(long id) {
        SQLiteDatabase db = getWritableDatabase();
        db.delete(TABLE, "id = ?", new String[]{String.valueOf(id)});
    }

    /**
     * Clear all cached locations.
     */
    public void clear() {
        SQLiteDatabase db = getWritableDatabase();
        db.delete(TABLE, null, null);
    }

    /**
     * Data class for a cached location entry.
     */
    public static class CachedLocation {
        public long id;
        public double lat;
        public double lng;
        public long timestamp;
    }
}
