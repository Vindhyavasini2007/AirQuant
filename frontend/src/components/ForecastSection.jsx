import { AlertTriangle, Sparkles } from 'lucide-react';
import { formatUtcTimestamp, getCategoryMeta } from '../utils/aqiHelpers';

function ForecastCard({ title, horizonLabel, forecast }) {
  if (!forecast || !forecast.available) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-slate-900">{title}</h3>
          <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-600">
            {horizonLabel}
          </span>
        </div>
        <p className="mt-4 text-sm text-slate-500">
          {forecast?.detail || 'Forecast unavailable (insufficient continuous hourly history).'}
        </p>
      </div>
    );
  }

  const meta = getCategoryMeta(forecast.aqi_category);
  const targetIso = forecast.target_timestamp
    ? forecast.target_timestamp.replace(' ', 'T') + (forecast.target_timestamp.endsWith('Z') ? '' : 'Z')
    : null;
  const originIso = forecast.forecast_origin
    ? forecast.forecast_origin.replace(' ', 'T') + (forecast.forecast_origin.endsWith('Z') ? '' : 'Z')
    : null;
  const isStaleTarget =
    (targetIso ? new Date(targetIso).getTime() < Date.now() : false) ||
    (originIso ? Date.now() - new Date(originIso).getTime() > 4 * 3600 * 1000 : false);

  return (
    <div className="rounded-2xl border border-indigo-200/80 bg-gradient-to-br from-white to-indigo-50/60 p-6 shadow-sm transition-all hover:shadow-md">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center gap-1 rounded-full bg-indigo-100/80 px-3 py-1 text-xs font-semibold text-indigo-800">
            <Sparkles className="h-3.5 w-3.5" />
            ML Forecast ({horizonLabel})
          </span>
          <h3 className="text-base font-bold text-slate-900">{title}</h3>
        </div>
        <span
          className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${meta.badgeClass}`}
        >
          <span className={`h-2 w-2 rounded-full ${meta.dotClass}`} />
          {meta.name}
        </span>
      </div>

      <div className="mt-5 flex items-baseline gap-3">
        <span className={`text-5xl font-extrabold tracking-tight sm:text-6xl ${meta.accentText}`}>
          {forecast.predicted_aqi}
        </span>
        <span className="text-sm font-semibold text-slate-500">Predicted AQI</span>
      </div>

      <div className="mt-4 grid grid-cols-2 gap-3 rounded-xl bg-slate-50 p-3 text-xs">
        <div>
          <p className="text-slate-400">Target Time (IST)</p>
          <p className="mt-0.5 font-semibold text-slate-700">
            {formatUtcTimestamp(forecast.target_timestamp)}
          </p>
        </div>
        <div>
          <p className="text-slate-400">Forecast Origin (IST)</p>
          <p className="mt-0.5 font-semibold text-slate-700">
            {formatUtcTimestamp(forecast.forecast_origin)}
          </p>
        </div>
      </div>

      {isStaleTarget && (
        <p className="mt-2.5 flex items-center gap-1.5 rounded-lg bg-amber-50 px-2.5 py-1.5 text-[11px] font-medium text-amber-800">
          <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-amber-600" />
          Stale ML input: latest Open-Meteo observation is from {formatUtcTimestamp(forecast.forecast_origin)} IST, so this target is in the past.
        </p>
      )}

      {forecast.has_warnings && forecast.warnings?.length > 0 && (
        <div className="mt-3 flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 p-2.5 text-xs text-amber-800">
          <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <span>{forecast.warnings[0]}</span>
        </div>
      )}
    </div>
  );
}

export default function ForecastSection({ nextHour, next24Hours }) {
  return (
    <section>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-base font-bold text-slate-900">ML AQI Forecasts</h2>
        <span className="text-xs text-slate-500">
          Predicted values (distinct from current observations)
        </span>
      </div>
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <ForecastCard
          title="Next-Hour Forecast"
          horizonLabel="+1h"
          forecast={nextHour}
        />
        <ForecastCard
          title="Next-24-Hour Forecast"
          horizonLabel="+24h"
          forecast={next24Hours}
        />
      </div>
    </section>
  );
}
