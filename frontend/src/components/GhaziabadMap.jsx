import L from 'leaflet';
import { MapContainer, Marker, Popup, TileLayer } from 'react-leaflet';

const GHAZIABAD_COORDS = [28.6692, 77.4538];

const markerIcon = L.divIcon({
  className: 'airquant-map-pin',
  html: `<div style="width:18px;height:18px;border-radius:9999px;background:#0f172a;border:3px solid #ffffff;box-shadow:0 2px 6px rgba(0,0,0,0.35);"></div>`,
  iconSize: [18, 18],
  iconAnchor: [9, 9],
});

export default function GhaziabadMap({ current, heightClass = 'h-64' }) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h2 className="text-base font-bold text-slate-900">Ghaziabad Monitoring Map</h2>
          <p className="text-xs text-slate-500">28.6692° N, 77.4538° E</p>
        </div>
        <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600">
          OpenStreetMap
        </span>
      </div>

      <div className={`${heightClass} w-full overflow-hidden rounded-xl border border-slate-200`}>
        <MapContainer
          center={GHAZIABAD_COORDS}
          zoom={12}
          scrollWheelZoom={false}
          className="h-full w-full"
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <Marker position={GHAZIABAD_COORDS} icon={markerIcon}>
            <Popup>
              <div className="text-xs">
                <p className="font-bold text-slate-900">Ghaziabad, Uttar Pradesh</p>
                <p className="mt-1 text-slate-600">
                  Current AQI: <strong>{current?.aqi ?? 'Unavailable'}</strong> (
                  {current?.aqi_category || '—'})
                </p>
                <p className="text-slate-500">Source: {current?.source || 'open_meteo_cams'}</p>
              </div>
            </Popup>
          </Marker>
        </MapContainer>
      </div>
    </section>
  );
}
