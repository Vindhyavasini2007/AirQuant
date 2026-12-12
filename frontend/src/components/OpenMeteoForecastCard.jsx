import { AlertCircle, Clock, Sparkles } from 'lucide-react';
import { formatUtcTimestamp, getCategoryMeta } from '../utils/aqiHelpers';

export default function OpenMeteoForecastCard({ forecast, loading = false }) {
  if (loading && !forecast) {
    return (
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="h-5 w-56 animate-pulse rounded bg-slate-200" />
        <div className="mt-4 h-10 w-24 animate-pulse rounded bg-slate-200" />
      </section>
    );
  }

  const source = forecast?.source || 'open_meteo_cams';
  const sourceLabel = `Open-Meteo CAMS (${source})`;

  if (!forecast?.available) {
    return (
      <section className="rounded-2xl border border-indigo-200/80 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-100/80 px-3 py-1 text-xs font-semibold text-indigo-900">
            <Sparkles className="h-3.5 w-3.5" />
            Open-Meteo ML Forecast (+1 Hour)
          </span>
          <span className="text-xs font-medium text-slate-500">Source: {sourceLabel}</span>
        </div>
        <div className="mt-4 flex items-start gap-2 text-sm text-slate-500">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" />
          <span>{forecast?.detail || 'Next 1-hour forecast unavailable.'}</span>
        </div>
      </section>
    );
  }

  const meta = getCategoryMeta(forecast.aqi_category);

  return (
    <section className="rounded-2xl border border-indigo-200/80 bg-gradient-to-br from-white to-indigo-50/60 p-6 shadow-sm transition-all hover:shadow-md">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-100/80 px-3 py-1 text-xs font-semibold text-indigo-900">
          <Sparkles className="h-3.5 w-3.5" />
          Open-Meteo ML Forecast (+1 Hour)
        </span>
        <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${meta.badgeClass}`}>
          <span className={`h-1.5 w-1.5 rounded-full ${meta.dotClass}`} />
          {meta.name}
        </span>
      </div>

      <div className="mt-5 flex flex-wrap items-baseline gap-3">
        <span className={`text-5xl font-extrabold tracking-tight ${meta.accentText}`}>
          {forecast.predicted_aqi}
        </span>
        <span className="text-sm font-semibold text-slate-600">Predicted AQI</span>
      </div>
      <p className="mt-2 text-xs font-medium text-slate-500">Source: {sourceLabel}</p>

      <div className="mt-4 grid grid-cols-1 gap-3 rounded-xl bg-white/80 p-3.5 text-xs ring-1 ring-indigo-100 sm:grid-cols-2">
        <div>
          <p className="text-slate-400">Target Time (IST)</p>
          <p className="mt-0.5 flex items-center gap-1 font-semibold text-slate-800">
            <Clock className="h-3.5 w-3.5 text-indigo-600" />
            {formatUtcTimestamp(forecast.target_timestamp)}
          </p>
        </div>
        <div>
          <p className="text-slate-400">Forecast Origin (IST)</p>
          <p className="mt-0.5 font-semibold text-slate-800">
            {formatUtcTimestamp(forecast.forecast_origin)}
          </p>
        </div>
      </div>
    </section>
  );
}
