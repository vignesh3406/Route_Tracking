/**
 * useBusTracking — Custom hook for WebSocket-based live bus tracking.
 *
 * Connects to  ws://<host>/ws/tracking/<routeId>/
 * Manages bus positions and provides interpolated coordinates
 * via requestAnimationFrame for smooth marker movement.
 */

import { useState, useEffect, useRef, useCallback } from 'react';

const WS_BASE = import.meta.env.VITE_WS_URL || `ws://${window.location.host}`;

/**
 * Linear interpolation between two [lat, lng] positions.
 */
function lerp(a, b, t) {
    return a + (b - a) * t;
}

export default function useBusTracking(routeId) {
    const [buses, setBuses] = useState({});            // { busId: { lat, lng, ... } }
    const [connectionStatus, setConnectionStatus] = useState('disconnected');
    const wsRef = useRef(null);
    const busTargetsRef = useRef({});                   // target positions for interpolation
    const busCurrentRef = useRef({});                   // current rendered positions
    const rafRef = useRef(null);
    const lastFrameRef = useRef(performance.now());

    // --------------- Interpolation loop ---------------
    const animate = useCallback((timestamp) => {
        const delta = timestamp - lastFrameRef.current;
        lastFrameRef.current = timestamp;

        // Interpolation speed: reach target in ~1s
        const speed = Math.min(delta / 1000, 1);
        let changed = false;

        const targets = busTargetsRef.current;
        const currents = busCurrentRef.current;

        for (const busId of Object.keys(targets)) {
            if (!currents[busId]) {
                currents[busId] = { ...targets[busId] };
                changed = true;
                continue;
            }

            const cur = currents[busId];
            const tgt = targets[busId];
            const newLat = lerp(cur.lat, tgt.lat, speed * 3);
            const newLng = lerp(cur.lng, tgt.lng, speed * 3);

            if (Math.abs(newLat - cur.lat) > 0.000001 || Math.abs(newLng - cur.lng) > 0.000001) {
                currents[busId] = {
                    ...tgt,
                    lat: newLat,
                    lng: newLng,
                };
                changed = true;
            }
        }

        if (changed) {
            setBuses({ ...currents });
        }

        rafRef.current = requestAnimationFrame(animate);
    }, []);

    // --------------- WebSocket lifecycle ---------------
    useEffect(() => {
        if (!routeId) {
            setConnectionStatus('disconnected');
            return;
        }

        setConnectionStatus('connecting');
        const url = `${WS_BASE}/ws/tracking/${routeId}/`;
        const ws = new WebSocket(url);
        wsRef.current = ws;

        ws.onopen = () => {
            setConnectionStatus('connected');
        };

        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            if (data.type === 'bus_location_update') {
                busTargetsRef.current[data.bus_id] = {
                    lat: data.lat,
                    lng: data.lng,
                    bus_id: data.bus_id,
                    route_id: data.route_id,
                    route_name: data.route_name,
                    timestamp: data.timestamp,
                };
            }
        };

        ws.onclose = () => {
            setConnectionStatus('disconnected');
        };

        ws.onerror = () => {
            setConnectionStatus('disconnected');
        };

        // Start RAF loop
        lastFrameRef.current = performance.now();
        rafRef.current = requestAnimationFrame(animate);

        return () => {
            ws.close();
            if (rafRef.current) cancelAnimationFrame(rafRef.current);
            busTargetsRef.current = {};
            busCurrentRef.current = {};
            setBuses({});
        };
    }, [routeId, animate]);

    // --------------- Keep-alive ping every 30s ---------------
    useEffect(() => {
        if (connectionStatus !== 'connected') return;
        const interval = setInterval(() => {
            if (wsRef.current?.readyState === WebSocket.OPEN) {
                wsRef.current.send(JSON.stringify({ action: 'ping' }));
            }
        }, 30000);
        return () => clearInterval(interval);
    }, [connectionStatus]);

    return { buses, connectionStatus };
}
