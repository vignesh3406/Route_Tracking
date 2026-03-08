/**
 * RouteList — Sidebar component displaying available routes.
 *
 * Fetches routes from the REST API via React Query and allows
 * the user to select one to subscribe to live updates.
 */

import { useQuery } from '@tanstack/react-query';

const API_BASE = import.meta.env.VITE_API_URL || '/api';

async function fetchRoutes() {
    const res = await fetch(`${API_BASE}/routes/`);
    if (!res.ok) throw new Error('Failed to fetch routes');
    return res.json();
}

export default function RouteList({ selectedRouteId, onSelectRoute, busCountMap }) {
    const { data: routes, isLoading, error } = useQuery({
        queryKey: ['routes'],
        queryFn: fetchRoutes,
        staleTime: 60_000,
        retry: 3,
    });

    if (isLoading) {
        return (
            <div className="route-list-section">
                <div className="section-label">Routes</div>
                <div className="loading-container" style={{ height: 120 }}>
                    <div className="loading-spinner" />
                    <span className="loading-text">Loading routes…</span>
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="route-list-section">
                <div className="section-label">Routes</div>
                <div style={{ padding: '16px', color: 'var(--accent-rose)', fontSize: 13 }}>
                    ⚠ Unable to load routes. Is the backend running?
                </div>
            </div>
        );
    }

    return (
        <div className="route-list-section">
            <div className="section-label">Available Routes</div>
            {routes?.map((route) => {
                const busCount = busCountMap?.[route.route_id] || 0;
                return (
                    <div
                        key={route.route_id}
                        className={`route-card ${selectedRouteId === route.route_id ? 'active' : ''}`}
                        style={{ '--route-color': route.color || 'var(--accent-indigo)' }}
                        onClick={() => onSelectRoute(route)}
                        id={`route-card-${route.route_id}`}
                    >
                        <div className="route-card-header">
                            <span className="route-card-name">{route.route_name}</span>
                            <span className="route-card-id">{route.route_id}</span>
                        </div>
                        <div className="route-card-stops">
                            📍 {route.stops?.length || 0} stops
                        </div>
                        {selectedRouteId === route.route_id && busCount > 0 && (
                            <div className="bus-count-badge">
                                <span className="dot" />
                                {busCount} bus{busCount > 1 ? 'es' : ''} active
                            </div>
                        )}
                    </div>
                );
            })}
        </div>
    );
}
