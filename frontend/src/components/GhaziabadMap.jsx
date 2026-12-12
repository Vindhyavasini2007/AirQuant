import { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import {
  Crosshair,
  Eye,
  EyeOff,
  Layers,
  Maximize2,
  Minimize2,
  Minus,
  Plus,
} from 'lucide-react';
import { MapContainer, Marker, Popup, TileLayer, Tooltip, useMap } from 'react-leaflet';
import { useTheme } from '../context/ThemeContext';
import { formatUtcTimestamp } from '../utils/aqiHelpers';

export const STATION_COORDS = {
  Indirapuram: [28.646233, 77.358075],
  Loni: [28.757294, 77.278792],
  Vasundhara: [28.6603346, 77.3572563],
  'Sanjay Nagar': [28.685382, 77.453839],
};

export function getUsEpaCategory(aqi) {
  if (aqi == null || !Number.isFinite(Number(aqi))) {
    return { label: 'Unavailable', color: '#64748b', badge: 'bg-slate-100 text-slate-600' };
  }
  const v = Number(aqi);
  if (v <= 50) return { label: 'Good', color: '#10b981', badge: 'bg-emerald-50 text-emerald-700' };
  if (v <= 100) return { label: 'Moderate', color: '#eab308', badge: 'bg-yellow-50 text-yellow-800' };
  if (v <= 150) return { label: 'Unhealthy for Sensitive Groups', color: '#f97316', badge: 'bg-orange-50 text-orange-700' };
  if (v <= 200) return { label: 'Unhealthy', color: '#ef4444', badge: 'bg-red-50 text-red-700' };
  if (v <= 300) return { label: 'Very Unhealthy', color: '#9333ea', badge: 'bg-purple-50 text-purple-700' };
  return { label: 'Hazardous', color: '#881337', badge: 'bg-rose-100 text-rose-900' };
}

function createStationIcon(aqi, isSelected) {
  const cat = getUsEpaCategory(aqi);
  const text = aqi != null ? Math.round(aqi) : 'N/A';
  const size = isSelected ? 44 : 36;
  const ring = isSelected ? '0 0 0 4px rgba(56,189,248,0.45)' : '0 2px 8px rgba(0,0,0,0.35)';

  return L.divIcon({
    className: 'airquant-station-marker',
    html: `<div style="width:${size}px;height:${size}px;border-radius:9999px;background:${cat.color};color:#fff;font-weight:800;font-size:${aqi != null ? (isSelected ? 13 : 11) : 9}px;display:flex;align-items:center;justify-content:center;border:2.5px solid #ffffff;box-shadow:${ring};transition:all 0.2s ease;">${text}</div>`,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
  });
}

function MapController({ selectedArea, mapRef }) {
  const map = useMap();

  useEffect(() => {
    mapRef.current = map;
  }, [map, mapRef]);

  useEffect(() => {
    const coords = STATION_COORDS[selectedArea];
    if (coords) {
      map.flyTo(coords, 12, { duration: 0.6 });
    }
  }, [selectedArea, map]);

  return null;
}

export default function GhaziabadMap({
  stations = [],
  excluded = [],
  selectedArea = 'Indirapuram',
  onSelectArea,
  heightClass = 'h-[520px]',
}) {
  const { isDark } = useTheme();
  const mapRef = useRef(null);
  const containerRef = useRef(null);
  const [layerMode, setLayerMode] = useState('standard');
  const [tileFallback, setTileFallback] = useState(false);
  const [showStations, setShowStations] = useState(true);
  const [isFullscreen, setIsFullscreen] = useState(false);

  const osmUrl = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
  const tileUrl = tileFallback
    ? osmUrl
    : layerMode === 'satellite'
      ? 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
      : isDark
        ? 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png'
        : osmUrl;

  const toggleFullscreen = () => {
    if (!containerRef.current) return;
    if (!document.fullscreenElement) {
      containerRef.current.requestFullscreen?.();
      setIsFullscreen(true);
    } else {
      document.exitFullscreen?.();
      setIsFullscreen(false);
    }
  };

  return (
    <div
      ref={containerRef}
      className={`relative overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900 ${
        isFullscreen ? 'h-screen w-screen rounded-none' : heightClass
      }`}
    >
      <MapContainer
        center={STATION_COORDS[selectedArea] || [28.6692, 77.4538]}
        zoom={12}
        zoomControl={false}
        scrollWheelZoom
        className="h-full w-full z-0"
      >
        <MapController selectedArea={selectedArea} mapRef={mapRef} />
        <TileLayer
          attribution="&copy; OpenStreetMap contributors"
          url={tileUrl}
          eventHandlers={{ tileerror: () => setTileFallback(true) }}
        />

        {showStations &&
          Object.entries(STATION_COORDS).map(([area, coords]) => {
            const st = stations.find((s) => s.area_name === area);
            const ex = excluded.find((s) => s.area_name === area);
            const aqi = st?.aqi ?? null;
            const cat = getUsEpaCategory(aqi);
            const isSelected = selectedArea === area;
            const tooltipDir =
              area === 'Indirapuram' ? 'bottom' : area === 'Vasundhara' ? 'top' : 'right';

            return (
              <Marker
                key={area}
                position={coords}
                icon={createStationIcon(aqi, isSelected)}
                eventHandlers={{
                  click: () => onSelectArea?.(area),
                }}
              >
                <Tooltip direction={tooltipDir} offset={[0, 0]} permanent>
                  <span className="text-[11px] font-bold text-slate-800">{area}</span>
                </Tooltip>
                <Popup>
                  <div className="min-w-[200px] text-xs">
                    <p className="text-sm font-bold text-slate-900">{area}</p>
                    {st ? (
                      <>
                        <div className="mt-1.5 flex items-baseline gap-2">
                          <span className="text-lg font-extrabold text-slate-900">{st.aqi}</span>
                          <span className="font-semibold text-sky-700">
                            US EPA AQI ({cat.label})
                          </span>
                        </div>
                        <p className="mt-1 text-slate-600">
                          Dominant: <strong className="uppercase">{st.dominant_pollutant || '—'}</strong>
                        </p>
                        <p className="text-slate-500">
                          Observed: {formatUtcTimestamp(st.observation_timestamp)} IST
                        </p>
                        <p className="font-semibold text-emerald-700">
                          Freshness: Fresh (within 4h limit)
                        </p>
                        <p className="mt-1 text-[10px] text-slate-400">Source: WAQI (CPCB)</p>
                      </>
                    ) : (
                      <>
                        <p className="mt-1.5 font-semibold text-amber-700">
                          Status: Stale / Unavailable
                        </p>
                        <p className="mt-0.5 text-slate-600">
                          {ex?.reason || 'No fresh reading within the 4-hour WAQI limit.'}
                        </p>
                        <p className="mt-1 text-[10px] text-slate-400">Source: WAQI (CPCB)</p>
                      </>
                    )}
                  </div>
                </Popup>
              </Marker>
            );
          })}
      </MapContainer>

      {/* Floating Map Controls */}
      <div className="absolute right-3 top-3 z-[400] flex flex-col gap-1.5">
        <button
          type="button"
          onClick={() => mapRef.current?.zoomIn()}
          title="Zoom in"
          className="rounded-xl border border-slate-200 bg-white/95 p-2 text-slate-700 shadow-sm backdrop-blur hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900/95 dark:text-slate-200"
        >
          <Plus className="h-4 w-4" />
        </button>
        <button
          type="button"
          onClick={() => mapRef.current?.zoomOut()}
          title="Zoom out"
          className="rounded-xl border border-slate-200 bg-white/95 p-2 text-slate-700 shadow-sm backdrop-blur hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900/95 dark:text-slate-200"
        >
          <Minus className="h-4 w-4" />
        </button>
        <button
          type="button"
          onClick={() => {
            const c = STATION_COORDS[selectedArea];
            if (c) mapRef.current?.flyTo(c, 12, { duration: 0.6 });
          }}
          title="Locate selected area"
          className="rounded-xl border border-slate-200 bg-white/95 p-2 text-sky-600 shadow-sm backdrop-blur hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900/95 dark:text-sky-400"
        >
          <Crosshair className="h-4 w-4" />
        </button>
        <button
          type="button"
          onClick={() => setLayerMode((m) => (m === 'standard' ? 'satellite' : 'standard'))}
          title={layerMode === 'standard' ? 'Switch to Satellite' : 'Switch to Standard Map'}
          className="rounded-xl border border-slate-200 bg-white/95 p-2 text-slate-700 shadow-sm backdrop-blur hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900/95 dark:text-slate-200"
        >
          <Layers className="h-4 w-4" />
        </button>
        <button
          type="button"
          onClick={() => setShowStations((s) => !s)}
          title={showStations ? 'Hide stations' : 'Show stations'}
          className="rounded-xl border border-slate-200 bg-white/95 p-2 text-slate-700 shadow-sm backdrop-blur hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900/95 dark:text-slate-200"
        >
          {showStations ? <Eye className="h-4 w-4" /> : <EyeOff className="h-4 w-4" />}
        </button>
        <button
          type="button"
          onClick={toggleFullscreen}
          title={isFullscreen ? 'Exit fullscreen' : 'Fullscreen map'}
          className="rounded-xl border border-slate-200 bg-white/95 p-2 text-slate-700 shadow-sm backdrop-blur hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900/95 dark:text-slate-200"
        >
          {isFullscreen ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
        </button>
      </div>
    </div>
  );
}
