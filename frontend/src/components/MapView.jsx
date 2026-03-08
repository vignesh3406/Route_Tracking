/**
 * MapView — Main map component.
 *
 * Renders the Leaflet map, route polyline, stop markers,
 * and live BusMarker components.
 */

import { MapContainer, TileLayer, Polyline, CircleMarker, Tooltip, useMap } from 'react-leaflet';
import BusMarker from './BusMarker';
import { useEffect } from 'react';
import 'leaflet/dist/leaflet.css';

// Dark tile layer (CartoDB Dark Matter)
const TILE_URL = 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png';
const TILE_ATTR = '&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a> &copy; <a href="https://carto.com/">CARTO</a>';

// Default center: Bangalore
const DEFAULT_CENTER = [12.9716, 77.5946];
const DEFAULT_ZOOM = 13;

/**
 * FitBounds — auto-fits the map to the selected route.
 */
function FitBounds({ route }) {
    const map = useMap();

    useEffect(() => {
        if (!route?.path?.coordinates?.length) return;
        const bounds = route.path.coordinates.map(([lng, lat]) => [lat, lng]);
        if (bounds.length > 0) {
            map.fitBounds(bounds, { padding: [60, 60], maxZoom: 15 });
        }
    }, [route, map]);

    return null;
}

export default function MapView({ selectedRoute, buses }) {
    const busArray = Object.values(buses || {});

    // Route path as [lat, lng] for Leaflet
    const routePath = selectedRoute?.path?.coordinates?.map(([lng, lat]) => [lat, lng]) || [];

    return (
        <div className="map-container">
            <MapContainer
                center={DEFAULT_CENTER}
                zoom={DEFAULT_ZOOM}
                zoomControl={true}
                style={{ width: '100%', height: '100%' }}
            >
                <TileLayer url={TILE_URL} attribution={TILE_ATTR} />

                <FitBounds route={selectedRoute} />

                {/* Route polyline */}
                {routePath.length > 1 && (
                    <Polyline
                        positions={routePath}
                        pathOptions={{
                            color: selectedRoute?.color || '#6366f1',
                            weight: 4,
                            opacity: 0.7,
                            dashArray: '8 4',
                            lineCap: 'round',
                        }}
                    />
                )}

                {/* Stop markers */}
                {selectedRoute?.stops?.map((stop, idx) => (
                    <CircleMarker
                        key={`stop-${idx}`}
                        center={[stop.lat, stop.lng]}
                        radius={6}
                        pathOptions={{
                            color: selectedRoute?.color || '#6366f1',
                            fillColor: '#0a0e1a',
                            fillOpacity: 1,
                            weight: 2,
                        }}
                    >
                        <Tooltip
                            direction="top"
                            offset={[0, -8]}
                            permanent={false}
                        >
                            <span style={{
                                fontFamily: 'Inter, sans-serif',
                                fontWeight: 600,
                                fontSize: 12,
                            }}>
                                {stop.name}
                            </span>
                        </Tooltip>
                    </CircleMarker>
                ))}

                {/* Live bus markers */}
                {busArray.map((bus) => (
                    <BusMarker key={bus.bus_id} bus={bus} />
                ))}
            </MapContainer>

            {/* Floating info panel */}
            {selectedRoute && (
                <div className="info-overlay" id="route-info-overlay">
                    <h3>📡 {selectedRoute.route_name}</h3>
                    <div className="info-stat">
                        <span className="info-stat-label">Active Buses</span>
                        <span className="info-stat-value">{busArray.length}</span>
                    </div>
                    <div className="info-stat">
                        <span className="info-stat-label">Stops</span>
                        <span className="info-stat-value">{selectedRoute.stops?.length || 0}</span>
                    </div>
                    <div className="info-stat">
                        <span className="info-stat-label">Route ID</span>
                        <span className="info-stat-value">{selectedRoute.route_id}</span>
                    </div>
                </div>
            )}

            {/* No route selected */}
            {!selectedRoute && (
                <div className="no-selection">
                    <div className="no-selection-icon">🗺️</div>
                    <h2>Select a Route</h2>
                    <p>Choose a route from the sidebar to start tracking buses in real time.</p>
                </div>
            )}
        </div>
    );
}
