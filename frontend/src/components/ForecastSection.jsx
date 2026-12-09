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

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs transition-shadow hover:shadow-sm">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-700">
            <Sparkles className="h-3 w-3" />
            ML Forecast
          </span>
          <h3 className="text-sm font-bold text-slate-900">{title}</h3>
        </div>
        <span
          className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${meta.badgeClass}`}
        >
          <span className={`h-1.5 w-1.5 rounded-full ${meta.dotClass}`} />
          {meta.name}
        </span>
      </div>

      <div className="mt-4 flex items-baseline gap-3">
        <span className={`text-4xl font-extrabold tracking-tight ${meta.accentText}`}>
          {forecast.predicted_aqi}
        </span>
        <span className="text-xs font-medium text-slate-500">Predicted AQI</span>
      </div>

      <div className="mt-4 grid grid-cols-2 gap-3 rounded-xl bg-slate-50 p-3 text-xs">
        <div>
          <p className="text-slate-400">Target Time</p>
          <p className="mt-0.5 font-semibold text-slate-700">
            {formatUtcTimestamp(forecast.target_timestamp)}
          </p>
        </div>
        <div>
          <p className="text-slate-400">Model</p>
          <p className="mt-0.5 font-semibold text-slate-700">{forecast.model_name}</p>
        </div>
      </div>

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
