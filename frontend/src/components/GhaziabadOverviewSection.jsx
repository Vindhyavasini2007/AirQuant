import {
  Activity,
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Cloud,
  Droplets,
  Flame,
  Globe,
  MapPin,
  Radio,
  Sparkles,
  Wind,
} from 'lucide-react';
import { GHAZIABAD_AREAS, useLocationContext } from '../context/LocationContext';
import { formatUtcTimestamp, getCategoryMeta } from '../utils/aqiHelpers';

const AREA_OPTIONS = GHAZIABAD_AREAS;
const GOOGLE_POLLUTANT_ORDER = ['pm25', 'pm10', 'no2', 'so2', 'co', 'o3', 'nh3'];

const POLLUTANT_ICONS = {
  pm25: Droplets,
  pm10: Cloud,
  no2: Activity,
  so2: Flame,
  co: Wind,
  o3: Sparkles,
  nh3: Radio,
};

function formatGoogleUnit(units) {
  if (units === 'MICROGRAMS_PER_CUBIC_METER') return 'µg/m³';
  if (units === 'PARTS_PER_BILLION') return 'ppb';
  return units || '';
}

function formatFreshness(freshness) {
  if (!freshness || freshness.age_minutes == null) return 'Freshness unknown';
  const mins = Math.round(freshness.age_minutes);
  if (mins < 60) return `Fresh (${mins}m ago, ≤${freshness.freshness_limit_hours}h limit)`;
  return `Fresh (${(mins / 60).toFixed(1)}h ago, ≤${freshness.freshness_limit_hours}h limit)`;
}

function PredictionCard({ title, horizonLabel, forecast, accentClass }) {
  if (!forecast || !forecast.available) {
    return (
      <section className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <div>
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700">
              <Sparkles className="h-3.5 w-3.5" />
              ML Prediction
            </span>
            <span className="text-xs font-semibold text-slate-400">{horizonLabel}</span>
          </div>
          <h3 className="mt-4 text-base font-bold text-slate-900">{title}</h3>
        </div>
        <p className="mt-4 text-sm text-slate-500">
          {forecast?.detail || 'Prediction unavailable.'}
        </p>
      </section>
    );
  }

  const meta = getCategoryMeta(forecast.aqi_category);
  const targetIso = forecast.target_timestamp
    ? forecast.target_timestamp.replace(' ', 'T') + (forecast.target_timestamp.endsWith('Z') ? '' : 'Z')
    : null;
  const isStaleTarget = targetIso ? new Date(targetIso).getTime() < Date.now() : false;

  return (
    <section className={`flex flex-col justify-between rounded-2xl border p-6 shadow-sm transition-all hover:shadow-md ${accentClass}`}>
      <div>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-100/80 px-3 py-1 text-xs font-semibold text-indigo-800">
            <Sparkles className="h-3.5 w-3.5" />
            ML Prediction ({horizonLabel})
          </span>
          <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${meta.badgeClass}`}>
            <span className={`h-1.5 w-1.5 rounded-full ${meta.dotClass}`} />
            {meta.name}
          </span>
        </div>

        <div className="mt-5 flex items-baseline gap-3">
          <span className={`text-5xl font-extrabold tracking-tight sm:text-6xl ${meta.accentText}`}>
            {forecast.predicted_aqi}
          </span>
          <span className="text-base font-semibold text-slate-600">{title}</span>
        </div>
      </div>

      <div className="mt-5 space-y-2">
        <div className="flex items-center justify-between rounded-xl bg-slate-50 px-3.5 py-2.5 text-xs">
          <span className="text-slate-400">Target (IST)</span>
          <span className="font-semibold text-slate-700">
            {formatUtcTimestamp(forecast.target_timestamp)}
          </span>
        </div>
        {isStaleTarget && (
          <p className="flex items-center gap-1.5 rounded-lg bg-amber-50 px-2.5 py-1.5 text-[11px] font-medium text-amber-800">
            <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-amber-600" />
            Stale ML input ({formatUtcTimestamp(forecast.forecast_origin)} IST)
          </p>
        )}
      </div>
    </section>
  );
}

export default function GhaziabadOverviewSection({ overview, nextHour, next24Hours, showForecastRow = false }) {
  const { selectedArea, setSelectedArea } = useLocationContext();

  if (!overview) return null;

  if (overview.error) {
    return (
      <div className="flex items-start gap-3 rounded-2xl border border-red-200 bg-red-50 p-5 text-sm text-red-800">
        <AlertCircle className="mt-0.5 h-5 w-5 shrink-0" />
        <div>
          <p className="font-bold">Ghaziabad AQI Overview Unavailable</p>
          <p className="mt-1">{overview.error}</p>
        </div>
      </div>
    );
  }

  const google = overview.google_air_quality;
  const areaData = overview.individual_area_stations;

  const selectedStation = (areaData?.stations || []).find((s) => s.area_name === selectedArea);
  const excludedStation = (areaData?.excluded_stations || []).find((s) => s.area_name === selectedArea);

  return (
    <div className="space-y-7">
      {/* Main AQI Row: Current (Google NAQI IN) + Next 1h + Next 24h */}
      <div className={showForecastRow ? 'grid grid-cols-1 gap-6 lg:grid-cols-3' : ''}>
        <section className="flex flex-col justify-between rounded-2xl border border-sky-200/80 bg-gradient-to-br from-white to-sky-50/70 p-6 shadow-sm transition-all hover:shadow-md">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-sky-100/80 px-3 py-1 text-xs font-semibold text-sky-800">
                <Globe className="h-3.5 w-3.5 text-sky-600" />
                Google NAQI (IN)
              </span>
              {google?.observation_timestamp && (
                <span className="flex items-center gap-1 text-xs text-slate-500">
                  <Clock className="h-3.5 w-3.5 text-slate-400" />
                  {formatUtcTimestamp(google.observation_timestamp)}
                </span>
              )}
            </div>

            {google?.status === 'available' ? (
              <div className="mt-5 flex items-baseline gap-3">
                <span className="text-5xl font-extrabold tracking-tight text-slate-900 sm:text-6xl">
                  {google.naqi_in?.aqi ?? '—'}
                </span>
                <span className="text-base font-semibold text-slate-600">
                  {google.naqi_in?.category || 'NAQI (IN)'}
                </span>
              </div>
            ) : (
              <div className="mt-4 flex items-center gap-2 text-sm text-slate-500">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{google?.reason || 'Google Air Quality API unavailable.'}</span>
              </div>
            )}
          </div>

          {google?.status === 'available' && (
            <div className="mt-5 grid grid-cols-2 gap-3 rounded-xl bg-white/80 px-3.5 py-2.5 text-xs ring-1 ring-sky-100">
              <div>
                <p className="text-slate-400">Dominant</p>
                <p className="mt-0.5 text-sm font-bold uppercase text-slate-900">
                  {google.naqi_in?.dominant_pollutant || '—'}
                </p>
              </div>
              <div>
                <p className="text-slate-400">Universal AQI</p>
                <p className="mt-0.5 text-sm font-bold text-slate-900">
                  {google.universal_aqi?.aqi ?? '—'}
                </p>
              </div>
            </div>
          )}
        </section>

        {showForecastRow && (
          <>
            <PredictionCard
              title="Next 1-Hour"
              horizonLabel="+1h"
              forecast={nextHour}
              accentClass="border-indigo-200/80 bg-gradient-to-br from-white to-indigo-50/70"
            />
            <PredictionCard
              title="Next 24-Hour"
              horizonLabel="+24h"
              forecast={next24Hours}
              accentClass="border-teal-200/80 bg-gradient-to-br from-white to-teal-50/70"
            />
          </>
        )}
      </div>

      {/* Individual-Area Location Selector (WAQI US EPA AQI) */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">Individual Ghaziabad Area Stations</h2>
            <p className="text-xs text-slate-500">
              Station-level readings on the <strong>US EPA AQI (WAQI)</strong> scale (not averaged).
            </p>
          </div>
          <div className="flex items-center gap-2">
            <label htmlFor="area-selector" className="text-xs font-semibold text-slate-600">
              Select Ghaziabad Area
            </label>
            <select
              id="area-selector"
              value={selectedArea}
              onChange={(e) => setSelectedArea(e.target.value)}
              className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-sm font-medium text-slate-900 focus:border-slate-400 focus:outline-none"
            >
              {AREA_OPTIONS.map((area) => (
                <option key={area} value={area}>
                  {area}
                </option>
              ))}
            </select>
          </div>
        </div>

        {selectedStation ? (
          <div className="mt-4 grid grid-cols-1 gap-4 rounded-xl border border-slate-100 bg-slate-50 p-4 sm:grid-cols-4">
            <div>
              <p className="text-xs text-slate-400">Area & Station</p>
              <p className="mt-1 flex items-center gap-1 text-sm font-bold text-slate-900">
                <MapPin className="h-3.5 w-3.5 text-slate-400" />
                {selectedStation.area_name}
              </p>
              <p className="mt-0.5 text-[11px] text-slate-500">{selectedStation.station_id}</p>
            </div>
            <div>
              <p className="text-xs text-slate-400">Station AQI</p>
              <p className="mt-1 text-2xl font-extrabold text-slate-900">{selectedStation.aqi}</p>
              <p className="text-[11px] font-semibold text-sky-700">US EPA AQI (WAQI)</p>
            </div>
            <div>
              <p className="text-xs text-slate-400">Dominant Pollutant</p>
              <p className="mt-1 flex items-center gap-1 text-sm font-bold uppercase text-slate-900">
                <Radio className="h-3.5 w-3.5 text-emerald-600" />
                {selectedStation.dominant_pollutant || '—'}
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-400">Observation & Freshness</p>
              <p className="mt-1 text-xs font-medium text-slate-700">
                {formatUtcTimestamp(selectedStation.observation_timestamp)}
              </p>
              <p className="mt-0.5 flex items-center gap-1 text-[11px] font-semibold text-emerald-700">
                <CheckCircle2 className="h-3 w-3" />
                {formatFreshness(selectedStation.data_freshness)}
              </p>
            </div>
          </div>
        ) : (
          <div className="mt-4 flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>
              {selectedArea} station reading is currently unavailable or stale
              {excludedStation?.reason ? ` (${excludedStation.reason})` : ''}.
            </span>
          </div>
        )}
      </section>

      {/* Google Pollutant Concentrations */}
      {google?.status === 'available' && google?.pollutants && (
        <section>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-bold text-slate-900">
              Google Air Quality Pollutant Concentrations
            </h2>
            <span className="text-xs text-slate-500">
              Original units preserved (no ppb ↔ µg/m³ conversion)
            </span>
          </div>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
            {GOOGLE_POLLUTANT_ORDER.map((code) => {
              const p = google.pollutants[code];
              if (!p) return null;
              const Icon = POLLUTANT_ICONS[code] || Activity;
              return (
                <div
                  key={code}
                  className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs transition-all hover:shadow-sm"
                >
                  <div className="flex items-center justify-between">
                    <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
                      {p.display_name}
                    </p>
                    <span className="rounded-lg bg-sky-50 p-1.5 text-sky-600">
                      <Icon className="h-3.5 w-3.5" />
                    </span>
                  </div>
                  <p className="mt-2 text-2xl font-extrabold text-slate-900">
                    {p.value != null ? p.value : '—'}
                  </p>
                  <p className="text-xs font-medium text-slate-400">
                    {formatGoogleUnit(p.units)}
                  </p>
                </div>
              );
            })}
          </div>
        </section>
      )}
    </div>
  );
}
