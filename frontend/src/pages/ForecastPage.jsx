import { AlertCircle, AlertTriangle, CheckCircle2, Loader2, Sparkles } from 'lucide-react';
import OpenMeteoForecastCard from '../components/OpenMeteoForecastCard';
import PollutantGrid from '../components/PollutantGrid';
import { useDashboardData } from '../hooks/useDashboardData';
import DashboardLayout from '../layouts/DashboardLayout';
import { formatUtcTimestamp, getCategoryMeta } from '../utils/aqiHelpers';

function isForecastStale(forecast) {
  if (!forecast?.target_timestamp) return false;
  const iso =
    forecast.target_timestamp.replace(' ', 'T') +
    (forecast.target_timestamp.endsWith('Z') ? '' : 'Z');
  return new Date(iso).getTime() < Date.now();
}

export default function ForecastPage() {
  const { data, loading, error, refresh } = useDashboardData(24);
  const f1 = data?.next_hour_forecast;
  const f24 = data?.next_24h_forecast;
  const units = data?.current_aqi?.units || data?.units || {};

  const stale24h = isForecastStale(f24);
  const meta24 = getCategoryMeta(f24?.aqi_category);

  return (
    <DashboardLayout
      title="Forecast"
      lastUpdated={data?.current_aqi?.last_updated}
      onRefresh={refresh}
      loading={loading}
    >
      {loading && !data ? (
        <div className="flex h-56 items-center justify-center rounded-2xl border border-slate-200 bg-white">
          <Loader2 className="h-6 w-6 animate-spin text-slate-600" />
        </div>
      ) : error ? (
        <div className="flex items-center gap-2 rounded-2xl border border-red-200 bg-red-50 p-5 text-sm text-red-800">
          <AlertCircle className="h-5 w-5 shrink-0" />
          <span>{error}</span>
        </div>
      ) : (
        <div className="space-y-8">
          {/* Compact Forecast Summary */}
          <section className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white px-5 py-4 shadow-sm">
            <div>
              <h2 className="text-lg font-bold text-slate-900">Forecast Summary</h2>
              <p className="text-xs text-slate-500">
                +1h Open-Meteo ML ({f1?.available ? `${f1.predicted_aqi} (${f1.aqi_category})` : 'Unavailable'}) • +24h Open-Meteo ML ({f24?.available ? `${f24.predicted_aqi} (${meta24.name})` : 'N/A'})
              </p>
            </div>
            {stale24h ? (
              <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 px-3.5 py-1.5 text-xs font-semibold text-amber-800 ring-1 ring-amber-200">
                <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />
                Open-Meteo +24h Input ({formatUtcTimestamp(f24?.forecast_origin)} IST)
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3.5 py-1.5 text-xs font-semibold text-emerald-700 ring-1 ring-emerald-200">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                Fresh ML Inputs
              </span>
            )}
          </section>

          {/* Open-Meteo ML +1h and +24h forecasts */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <OpenMeteoForecastCard forecast={f1} loading={loading} />

            <section className="flex flex-col justify-between rounded-2xl border border-teal-200/80 bg-gradient-to-br from-white to-teal-50/60 p-6 shadow-sm">
              <div>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-teal-100/80 px-3 py-1 text-xs font-semibold text-teal-900">
                    <Sparkles className="h-3.5 w-3.5" />
                    Open-Meteo ML (+24h)
                  </span>
                  {f24?.available && (
                    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${meta24.badgeClass}`}>
                      <span className={`h-1.5 w-1.5 rounded-full ${meta24.dotClass}`} />
                      {meta24.name}
                    </span>
                  )}
                </div>

                {f24?.available ? (
                  <div className="mt-5 flex items-baseline gap-3">
                    <span className={`text-5xl font-extrabold tracking-tight ${meta24.accentText}`}>
                      {f24.predicted_aqi}
                    </span>
                    <span className="text-sm font-semibold text-slate-600">
                      Predicted CPCB-scale AQI
                    </span>
                  </div>
                ) : (
                  <p className="mt-4 text-sm text-slate-500">
                    {f24?.detail || 'Next 24-hour forecast unavailable.'}
                  </p>
                )}
              </div>

              {f24?.available && (
                <div className="mt-5 grid grid-cols-2 gap-3 rounded-xl bg-white/80 p-3.5 text-xs ring-1 ring-teal-100">
                  <div>
                    <p className="text-slate-400">Target Time (IST)</p>
                    <p className="mt-0.5 font-semibold text-slate-800">
                      {formatUtcTimestamp(f24.target_timestamp)}
                    </p>
                  </div>
                  <div>
                    <p className="text-slate-400">Forecast Origin (IST)</p>
                    <p className="mt-0.5 font-semibold text-slate-800">
                      {formatUtcTimestamp(f24.forecast_origin)}
                    </p>
                  </div>
                </div>
              )}
            </section>
          </div>

          {/* Predicted Pollutants (+24h Open-Meteo) */}
          {f24?.available && (
            <PollutantGrid
              pollutants={f24.predicted_pollutants}
              units={units}
              title="Predicted Pollutants (+24h • Open-Meteo ML)"
              subtitle={`Linear Regression (+24h) • Target: ${formatUtcTimestamp(f24.target_timestamp)} IST`}
            />
          )}
        </div>
      )}
    </DashboardLayout>
  );
}
