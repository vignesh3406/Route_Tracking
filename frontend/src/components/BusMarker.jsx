/**
 * BusMarker — Renders a single bus on the Leaflet map.
 *
 * Uses a custom DivIcon styled via CSS for a premium look,
 * and a Popup showing bus metadata.
 */

import { Marker, Popup } from 'react-leaflet';
import L from 'leaflet';

function createBusIcon() {
    return L.divIcon({
        className: '',
        html: `
      <div style="position:relative;width:40px;height:40px;">
        <div class="bus-marker-ripple"></div>
        <div class="bus-marker-icon">🚌</div>
      </div>
    `,
        iconSize: [40, 40],
        iconAnchor: [20, 20],
        popupAnchor: [0, -24],
    });
}

const busIcon = createBusIcon();

export default function BusMarker({ bus }) {
    if (!bus || bus.lat == null || bus.lng == null) return null;

    const timeSince = bus.timestamp
        ? new Date(bus.timestamp).toLocaleTimeString()
        : '—';

    return (
        <Marker position={[bus.lat, bus.lng]} icon={busIcon}>
            <Popup className="bus-popup">
                <div className="bus-popup-content">
                    <h3>🚌 {bus.bus_id}</h3>
                    <p><strong>Route:</strong> {bus.route_name || bus.route_id}</p>
                    <p><strong>Position:</strong> {bus.lat.toFixed(5)}, {bus.lng.toFixed(5)}</p>
                    <p><strong>Last update:</strong> {timeSince}</p>
                </div>
            </Popup>
        </Marker>
    );
}
