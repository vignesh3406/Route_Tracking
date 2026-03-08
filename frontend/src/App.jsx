/**
 * App — Root application component.
 *
 * Layout: Glassmorphism sidebar (RouteList) + full-bleed interactive map.
 * State: selected route triggers WebSocket subscription via useBusTracking.
 */

import { useState, useMemo } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import RouteList from './components/RouteList';
import MapView from './components/MapView';
import useBusTracking from './hooks/useBusTracking';
import './index.css';

const queryClient = new QueryClient();

function TransitApp() {
  const [selectedRoute, setSelectedRoute] = useState(null);
  const { buses, connectionStatus } = useBusTracking(selectedRoute?.route_id);

  // Count buses per route for the sidebar badge
  const busCountMap = useMemo(() => {
    const map = {};
    for (const bus of Object.values(buses)) {
      const rid = bus.route_id;
      map[rid] = (map[rid] || 0) + 1;
    }
    return map;
  }, [buses]);

  const statusLabel = {
    connected: 'Live • Streaming',
    connecting: 'Connecting…',
    disconnected: 'Disconnected',
  }[connectionStatus];

  return (
    <div className="app-layout">
      {/* ---- Sidebar ---- */}
      <aside className="sidebar" id="sidebar">
        <div className="sidebar-header">
          <div className="sidebar-logo">
            <div className="sidebar-logo-icon">🚍</div>
            <h1>TransitPulse</h1>
          </div>
          <div className="sidebar-subtitle">Real-Time IoT Bus Tracker</div>
        </div>

        {/* Connection status */}
        <div className={`connection-status ${connectionStatus}`} id="connection-status">
          <span className="status-dot" />
          <span>{statusLabel}</span>
          {selectedRoute && (
            <span style={{ marginLeft: 'auto', opacity: 0.7, fontSize: 11 }}>
              {selectedRoute.route_id}
            </span>
          )}
        </div>

        {/* Route list */}
        <RouteList
          selectedRouteId={selectedRoute?.route_id}
          onSelectRoute={setSelectedRoute}
          busCountMap={busCountMap}
        />

        {/* Active buses panel */}
        {Object.keys(buses).length > 0 && (
          <div className="active-buses-panel" id="active-buses-panel">
            <div className="section-label">Live Buses</div>
            {Object.values(buses).map((bus) => (
              <div className="bus-item" key={bus.bus_id}>
                <div className="bus-item-info">
                  <span className="bus-icon">🚌</span>
                  <span className="bus-item-id">{bus.bus_id}</span>
                </div>
                <span className="bus-item-time">
                  {bus.timestamp ? new Date(bus.timestamp).toLocaleTimeString() : '—'}
                </span>
              </div>
            ))}
          </div>
        )}
      </aside>

      {/* ---- Map ---- */}
      <MapView selectedRoute={selectedRoute} buses={buses} />
    </div>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <TransitApp />
    </QueryClientProvider>
  );
}
