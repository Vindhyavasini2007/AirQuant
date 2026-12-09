import { AlertCircle, AlertTriangle, BarChart3, CheckCircle2, Loader2 } from 'lucide-react';
import ForecastSection from '../components/ForecastSection';
import PollutantGrid from '../components/PollutantGrid';
import { useDashboardData } from '../hooks/useDashboardData';
import DashboardLayout from '../layouts/DashboardLayout';
import { formatUtcTimestamp, getCategoryMeta } from '../utils/aqiHelpers';

const COMPARE_KEYS = ['PM2.5', 'PM10', 'NO2', 'SO2', 'CO', 'O3'];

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

  const stale1h = isForecastStale(f1);
  const stale24h = isForecastStale(f24);
  const anyStale = stale1h || stale24h;

  const meta1 = getCategoryMeta(f1?.aqi_category);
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
        <div className="space-y-7">
          {/* Forecast Summary */}
          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-bold text-slate-900">Forecast Summary</h2>
                <p className="text-xs text-slate-500">
                  Linear Regression predictions based on Open-Meteo CAMS hourly history
                </p>
              </div>
              {anyStale ? (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800 ring-1 ring-amber-200">
                  <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />
                  Stale ML Input ({formatUtcTimestamp(f1?.forecast_origin || f24?.forecast_origin)} IST)
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700 ring-1 ring-emerald-200">
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                  Fresh ML Input
                </span>
              )}
            </div>

            <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="flex items-center justify-between rounded-xl bg-slate-50 px-4 py-3">
                <div>
                  <p className="text-xs text-slate-500">Next 1-Hour (+1h)</p>
                  <p className="text-lg font-extrabold text-slate-900">
                    {f1?.available ? `${f1.predicted_aqi} AQI` : 'Unavailable'}
                  </p>
                </div>
                {f1?.available && (
                  <span className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${meta1.badgeClass}`}>
                    {meta1.name}
                  </span>
                )}
              </div>
              <div className="flex items-center justify-between rounded-xl bg-slate-50 px-4 py-3">
                <div>
                  <p className="text-xs text-slate-500">Next 24-Hour (+24h)</p>
                  <p className="text-lg font-extrabold text-slate-900">
                    {f24?.available ? `${f24.predicted_aqi} AQI` : 'Unavailable'}
                  </p>
                </div>
                {f24?.available && (
                  <span className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${meta24.badgeClass}`}>
                    {meta24.name}
                  </span>
                )}
              </div>
            </div>
          </section>

          <ForecastSection nextHour={f1} next24Hours={f24} />

          {/* Predicted Pollutants (+1h) */}
          {f1?.available && (
            <PollutantGrid
              pollutants={f1.predicted_pollutants}
              units={units}
              title="Predicted Pollutants (+1h)"
              subtitle={`Linear Regression (+1h) • Target: ${formatUtcTimestamp(f1.target_timestamp)} IST`}
            />
          )}

          {/* Predicted Pollutants (+24h) */}
          {f24?.available && (
            <PollutantGrid
              pollutants={f24.predicted_pollutants}
              units={units}
              title="Predicted Pollutants (+24h)"
              subtitle={`Linear Regression (+24h) • Target: ${formatUtcTimestamp(f24.target_timestamp)} IST`}
            />
          )}

          {/* Pollutant Comparison (+1h vs +24h) */}
          {f1?.available && f24?.available && (
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <BarChart3 className="h-5 w-5 text-indigo-600" />
                  <h2 className="text-base font-bold text-slate-900">
                    Pollutant Prediction Comparison (+1h vs +24h)
                  </h2>
                </div>
                <div className="flex items-center gap-4 text-xs font-semibold">
                  <span className="flex items-center gap-1.5 text-indigo-700">
                    <span className="h-2.5 w-2.5 rounded-sm bg-indigo-500" /> +1h
                  </span>
                  <span className="flex items-center gap-1.5 text-teal-700">
                    <span className="h-2.5 w-2.5 rounded-sm bg-teal-500" /> +24h
                  </span>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                {COMPARE_KEYS.map((key) => {
                  const v1 = f1.predicted_pollutants?.[key];
                  const v24 = f24.predicted_pollutants?.[key];
                  if (v1 == null && v24 == null) return null;
                  const maxVal = Math.max(v1 || 0, v24 || 0, 0.001);
                  const unit = units?.[key] || (key === 'CO' ? 'mg/m³' : 'µg/m³');

                  return (
                    <div key={key} className="rounded-xl border border-slate-100 bg-slate-50 p-4">
                      <div className="mb-2 flex items-center justify-between text-xs">
                        <span className="font-bold text-slate-800">{key}</span>
                        <span className="text-slate-400">{unit}</span>
                      </div>
                      <div className="space-y-2">
                        <div>
                          <div className="mb-1 flex justify-between text-[11px] font-medium text-slate-600">
                            <span>+1h</span>
                            <span>{v1 != null ? v1 : '—'}</span>
                          </div>
                          <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
                            <div
                              className="h-full rounded-full bg-indigo-500"
                              style={{ width: `${Math.min(100, ((v1 || 0) / maxVal) * 100)}%` }}
                            />
                          </div>
                        </div>
                        <div>
                          <div className="mb-1 flex justify-between text-[11px] font-medium text-slate-600">
                            <span>+24h</span>
                            <span>{v24 != null ? v24 : '—'}</span>
                          </div>
                          <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
                            <div
                              className="h-full rounded-full bg-teal-500"
                              style={{ width: `${Math.min(100, ((v24 || 0) / maxVal) * 100)}%` }}
                            />
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </section>
          )}
        </div>
      )}
    </DashboardLayout>
  );
}
