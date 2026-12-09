import { AlertCircle, CheckCircle2, Clock, MapPin, Radio, ShieldAlert } from 'lucide-react';
import { formatUtcTimestamp, getCategoryMeta } from '../utils/aqiHelpers';

function formatFreshness(freshness) {
  if (!freshness || freshness.age_minutes === undefined || freshness.age_minutes === null) {
    return 'Freshness unknown';
  }
  const mins = Math.round(freshness.age_minutes);
  if (mins < 60) {
    return `Fresh (${mins}m ago, ≤${freshness.freshness_limit_hours}h limit)`;
  }
  const hrs = (mins / 60).toFixed(1);
  return `Fresh (${hrs}h ago, ≤${freshness.freshness_limit_hours}h limit)`;
}

export default function CurrentAqiCard({ current, waqiCurrent }) {
  const sourceData = waqiCurrent || current;
  if (!sourceData) return null;

  const isWaqiStation = waqiCurrent?.status === 'available' && waqiCurrent?.aqi !== null;
  const isModelFallback = waqiCurrent?.status === 'fallback_model_estimate';
  const fallbackModel = waqiCurrent?.model_estimate || current;

  const displayAqi = isWaqiStation
    ? waqiCurrent.aqi
    : isModelFallback
      ? fallbackModel?.aqi
      : current?.aqi;

  const isAvailable =
    isWaqiStation ||
    (isModelFallback && fallbackModel?.aqi_status === 'available' && fallbackModel?.aqi !== null) ||
    (!waqiCurrent && current?.aqi_status === 'available' && current?.aqi !== null);

  const scaleLabel = isWaqiStation
    ? waqiCurrent.aqi_scale || 'US EPA AQI'
    : 'Model-based estimate (Open-Meteo CAMS)';

  const stationOrLocation = isWaqiStation
    ? waqiCurrent.station_name || `${waqiCurrent.city || 'Ghaziabad'}, Uttar Pradesh`
    : `${fallbackModel?.city || 'Ghaziabad'}, Uttar Pradesh`;

  const dominantPollutant = isWaqiStation
    ? waqiCurrent.dominant_pollutant
    : fallbackModel?.dominant_pollutant;

  const observationTimestamp = isWaqiStation
    ? waqiCurrent.observation_timestamp
    : fallbackModel?.latest_observation_timestamp;

  const meta = getCategoryMeta(isWaqiStation ? null : fallbackModel?.aqi_category);

  const attributionText = isWaqiStation
    ? (waqiCurrent.attributions || []).map((a) => a.name).filter(Boolean).join(' • ') ||
      'WAQI / CPCB'
    : 'Open-Meteo CAMS (Model-based estimate; not a WAQI station reading)';

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs transition-shadow hover:shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
            <span>Current Air Quality</span>
            {isWaqiStation ? (
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[10px] font-semibold text-emerald-700">
                <Radio className="h-3 w-3" />
                Live Station ({waqiCurrent.station_id})
                {waqiCurrent.fallback_used ? ' • Loni Fallback' : ''}
              </span>
            ) : isModelFallback ? (
              <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-[10px] font-semibold text-amber-800">
                <ShieldAlert className="h-3 w-3" />
                Model Fallback
              </span>
            ) : (
              <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-600">
                Observed
              </span>
            )}
          </div>
          <div className="mt-1 flex items-center gap-1.5 text-sm text-slate-600">
            <MapPin className="h-4 w-4 text-slate-400" />
            <span>{stationOrLocation}</span>
          </div>
        </div>

        {isWaqiStation ? (
          <span className="inline-flex items-center gap-1.5 rounded-full border border-sky-200 bg-sky-50 px-3 py-1 text-xs font-semibold text-sky-800">
            <CheckCircle2 className="h-3.5 w-3.5 text-sky-600" />
            {formatFreshness(waqiCurrent.data_freshness)}
          </span>
        ) : (
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${meta.badgeClass}`}
          >
            <span className={`h-2 w-2 rounded-full ${meta.dotClass}`} />
            {meta.name}
          </span>
        )}
      </div>

      <div className="mt-6 flex flex-wrap items-end justify-between gap-6">
        <div>
          {isAvailable ? (
            <div className="flex flex-wrap items-baseline gap-3">
              <span className={`text-5xl font-extrabold tracking-tight ${isWaqiStation ? 'text-slate-900' : meta.accentText}`}>
                {displayAqi}
              </span>
              <span className="text-sm font-medium text-slate-500">{scaleLabel}</span>
            </div>
          ) : (
            <div className="flex items-center gap-2 text-slate-500">
              <AlertCircle className="h-5 w-5" />
              <span className="text-base font-medium">
                {waqiCurrent?.detail || fallbackModel?.detail || 'Current AQI unavailable.'}
              </span>
            </div>
          )}

          {isModelFallback && (
            <p className="mt-2 max-w-xl text-xs text-amber-700">
              WAQI station feeds were unavailable or stale; displaying the Open-Meteo CAMS model-based estimate instead.
            </p>
          )}
          {!isWaqiStation && !isModelFallback && (
            <p className="mt-2 max-w-xl text-sm text-slate-600">{meta.advice}</p>
          )}
        </div>

        <div className="grid grid-cols-2 gap-4 rounded-xl border border-slate-100 bg-slate-50 px-4 py-3 text-xs sm:min-w-[280px]">
          <div>
            <p className="text-slate-400">Dominant Pollutant</p>
            <p className="mt-0.5 text-sm font-bold uppercase text-slate-900">
              {dominantPollutant || '—'}
            </p>
          </div>
          <div>
            <p className="text-slate-400">Observation Time</p>
            <p className="mt-0.5 flex items-center gap-1 font-medium text-slate-700">
              <Clock className="h-3.5 w-3.5 text-slate-400" />
              {formatUtcTimestamp(observationTimestamp)}
            </p>
          </div>
        </div>
      </div>

      <div className="mt-5 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3.5 text-xs text-slate-500">
        <div className="flex items-center gap-1.5">
          <ShieldAlert className={`h-3.5 w-3.5 ${isWaqiStation ? 'text-sky-500' : 'text-amber-500'}`} />
          <span>
            Attribution: <strong className="text-slate-700">{attributionText}</strong>
          </span>
        </div>
        {isWaqiStation && (
          <span className="text-[11px] text-slate-400">
            Scale: US EPA AQI (station feed; pollutant cards below use Open-Meteo CAMS)
          </span>
        )}
      </div>
    </section>
  );
}
