import { useCallback, useEffect, useState } from 'react';
import { AlertCircle, BarChart3, CheckCircle2, Info, Loader2, Target } from 'lucide-react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { fetchGoogleForecastAccuracy } from '../api/aqi';
import { useTheme } from '../context/ThemeContext';
import DashboardLayout from '../layouts/DashboardLayout';
import { formatShortHour, formatUtcTimestamp, getCategoryMeta } from '../utils/aqiHelpers';

export default function AccuracyPage() {
  const { isDark } = useTheme();
  const [days, setDays] = useState(7);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchGoogleForecastAccuracy(days);
      setData(res);
    } catch (err) {
      setError(
        err?.response?.data?.detail || err?.message || 'Failed to load Google forecast accuracy.'
      );
    } finally {
      setLoading(false);
    }
  }, [days]);

  useEffect(() => {
    load();
  }, [load]);

  const metrics = data?.metrics || {};
  const counts = data?.counts || {};
  const categories = data?.category_performance || [];
  const matchedRecords = data?.matched_records || [];
  const chartData = matchedRecords.map((r) => ({
    ...r,
    timeLabel: formatShortHour(r.target_timestamp),
    fullTime: formatUtcTimestamp(r.target_timestamp),
  }));
  const gridStroke = isDark ? '#334155' : '#e2e8f0';
  const tickFill = isDark ? '#94a3b8' : '#64748b';
  const tooltipStyle = isDark
    ? { backgroundColor: '#0f172a', borderColor: '#334155', color: '#f8fafc', borderRadius: '0.75rem' }
    : { backgroundColor: '#ffffff', borderColor: '#e2e8f0', color: '#0f172a', borderRadius: '0.75rem' };
  const fmtMetric = (v) => (v !== null && v !== undefined ? v : 'Not available');

  return (
    <DashboardLayout
      title="Accuracy"
      lastUpdated={data?.evaluated_at}
      onRefresh={load}
      loading={loading}
    >
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-slate-600 dark:text-slate-300">
            Prospective Google NAQI (+1h) Forecast Accuracy
          </p>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Compares logged predictions against exact-timestamp Google NAQI (IN) observations.
          </p>
        </div>
        <div className="flex gap-2">
          {[1, 7, 30].map((d) => (
            <button
              key={d}
              type="button"
              onClick={() => setDays(d)}
              className={`rounded-xl px-4 py-2 text-xs font-semibold transition ${
                days === d
                  ? 'bg-slate-900 text-white shadow-xs dark:bg-sky-600'
                  : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200'
              }`}
            >
              {d}d
            </button>
          ))}
        </div>
      </div>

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
          {/* Summary Cards */}
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
            {[
              { label: 'MAE', value: fmtMetric(metrics.mae) },
              { label: 'RMSE', value: fmtMetric(metrics.rmse) },
              { label: 'R²', value: fmtMetric(metrics.r2) },
              { label: 'Average Bias', value: fmtMetric(metrics.bias) },
              { label: 'Matched Forecasts', value: counts.matched_forecasts ?? 0 },
              { label: 'Total Stored', value: counts.total_stored_forecasts ?? 0 },
            ].map((item) => (
              <div
                key={item.label}
                className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm"
              >
                <p className="text-xs font-semibold text-slate-500">{item.label}</p>
                <p className="mt-2 text-2xl font-extrabold text-slate-900">{item.value}</p>
              </div>
            ))}
          </div>

          {/* Insufficient Data Notice */}
          {(counts.matched_forecasts ?? 0) === 0 && (
            <div className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-300">
              <Info className="mt-0.5 h-5 w-5 shrink-0" />
              <div>
                <p className="font-bold">Insufficient Matched Observations</p>
                <p className="mt-0.5 text-xs">
                  {metrics.r2_note || 'No matched forecasts available yet.'} Metrics will appear
                  automatically once logged forecast target timestamps match incoming Google history
                  observations.
                </p>
              </div>
            </div>
          )}

          {/* Actual vs Predicted Chart */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="mb-4 flex items-center gap-2">
              <BarChart3 className="h-5 w-5 text-sky-600" />
              <h2 className="text-lg font-bold text-slate-900">
                Actual vs. Predicted Google NAQI (IN)
              </h2>
            </div>
            {chartData.length === 0 ? (
              <p className="text-sm text-slate-500">
                No matched records available yet for this period.
              </p>
            ) : (
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData} margin={{ top: 8, right: 16, left: -12, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                    <XAxis dataKey="timeLabel" tick={{ fontSize: 11, fill: tickFill }} />
                    <YAxis tick={{ fontSize: 11, fill: tickFill }} />
                    <Tooltip
                      contentStyle={tooltipStyle}
                      labelFormatter={(_, payload) => payload?.[0]?.payload?.fullTime || ''}
                    />
                    <Legend />
                    <Line
                      type="monotone"
                      dataKey="actual_naqi"
                      name="Actual Google NAQI"
                      stroke="#0284c7"
                      strokeWidth={2.5}
                      dot={{ r: 3 }}
                    />
                    <Line
                      type="monotone"
                      dataKey="predicted_naqi_raw"
                      name="Predicted Google NAQI"
                      stroke="#9333ea"
                      strokeWidth={2}
                      strokeDasharray="4 4"
                      dot={{ r: 3 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </section>

          {/* Prediction Error Over Time */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="mb-1 text-lg font-bold text-slate-900">
              Prediction Error Over Time (Predicted − Actual)
            </h2>
            <p className="mb-4 text-xs text-slate-500">
              Positive values indicate overprediction; negative values indicate underprediction.
            </p>
            {chartData.length === 0 ? (
              <p className="text-sm text-slate-500">
                No matched records available yet for error plotting.
              </p>
            ) : (
              <div className="h-60 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData} margin={{ top: 8, right: 16, left: -12, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                    <XAxis dataKey="timeLabel" tick={{ fontSize: 11, fill: tickFill }} />
                    <YAxis tick={{ fontSize: 11, fill: tickFill }} />
                    <Tooltip
                      contentStyle={tooltipStyle}
                      labelFormatter={(_, payload) => payload?.[0]?.payload?.fullTime || ''}
                    />
                    <ReferenceLine y={0} stroke="#64748b" strokeDasharray="3 3" />
                    <Line
                      type="monotone"
                      dataKey="prediction_error"
                      name="Prediction Error"
                      stroke="#f97316"
                      strokeWidth={2}
                      dot={{ r: 3 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </section>

          {/* Forecast Comparison Table */}
          {matchedRecords.length > 0 && (
            <div className="max-h-[420px] overflow-auto rounded-2xl border border-slate-200 bg-white shadow-sm">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="sticky top-0 z-10 bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-600">
                  <tr>
                    <th className="px-4 py-3.5">Target Time (IST)</th>
                    <th className="px-4 py-3.5 text-right">Actual NAQI</th>
                    <th className="px-4 py-3.5 text-right">Predicted NAQI</th>
                    <th className="px-4 py-3.5 text-right">Error</th>
                    <th className="px-4 py-3.5 text-right">Abs Error</th>
                    <th className="px-4 py-3.5">Actual Category</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {matchedRecords.map((r) => {
                    const meta = getCategoryMeta(r.actual_category);
                    return (
                      <tr key={r.target_timestamp} className="even:bg-slate-50/60 hover:bg-sky-50/40">
                        <td className="whitespace-nowrap px-4 py-3 font-medium text-slate-700">
                          {formatUtcTimestamp(r.target_timestamp)}
                        </td>
                        <td className="px-4 py-3 text-right font-bold text-slate-900">
                          {r.actual_naqi}
                        </td>
                        <td className="px-4 py-3 text-right font-semibold text-slate-700">
                          {r.predicted_naqi_raw}
                        </td>
                        <td className="px-4 py-3 text-right text-slate-600">
                          {r.prediction_error}
                        </td>
                        <td className="px-4 py-3 text-right text-slate-600">
                          {r.absolute_error}
                        </td>
                        <td className="px-4 py-3">
                          <span className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-semibold ${meta.badgeClass}`}>
                            {r.actual_category}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}

          {/* Category Performance */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="mb-3 text-lg font-bold text-slate-900">Category Performance</h2>
            {categories.length === 0 ? (
              <p className="text-sm text-slate-500">
                No category-level metrics available yet (0 matched forecasts).
              </p>
            ) : (
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {categories.map((c) => (
                  <div
                    key={c.category}
                    className="rounded-xl border border-slate-100 bg-slate-50 p-4 text-xs"
                  >
                    <p className="text-sm font-bold text-slate-900">{c.category}</p>
                    <p className="mt-1 text-slate-600">
                      Matched: <strong>{c.count}</strong> • MAE: <strong>{c.mae}</strong> • RMSE:{' '}
                      <strong>{c.rmse}</strong>
                    </p>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Data Quality & Retrospective vs Prospective */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="mb-3 flex items-center gap-2">
                <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                <h2 className="text-lg font-bold text-slate-900">Data Quality</h2>
              </div>
              <dl className="space-y-2 text-sm text-slate-600">
                <div className="flex justify-between">
                  <dt>Total Stored Forecasts</dt>
                  <dd className="font-bold text-slate-900">{counts.total_stored_forecasts ?? 0}</dd>
                </div>
                <div className="flex justify-between">
                  <dt>Matched Forecasts</dt>
                  <dd className="font-bold text-slate-900">{counts.matched_forecasts ?? 0}</dd>
                </div>
                <div className="flex justify-between">
                  <dt>Pending Forecasts</dt>
                  <dd className="font-bold text-slate-900">{counts.pending_forecasts ?? 0}</dd>
                </div>
                <div className="flex justify-between">
                  <dt>Missing Observations</dt>
                  <dd className="font-bold text-slate-900">{counts.missing_observations ?? 0}</dd>
                </div>
                <div className="flex justify-between">
                  <dt>Last Evaluated (IST)</dt>
                  <dd className="font-medium text-slate-800">
                    {data?.evaluated_at ? formatUtcTimestamp(data.evaluated_at) : '—'}
                  </dd>
                </div>
              </dl>
            </section>

            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="mb-3 flex items-center gap-2">
                <Target className="h-5 w-5 text-indigo-600" />
                <h2 className="text-lg font-bold text-slate-900">
                  Prospective vs. Retrospective Metrics
                </h2>
              </div>
              <p className="text-sm leading-relaxed text-slate-600">
                <strong>Prospective Live Accuracy</strong> (shown on this page) evaluates real
                forecasts logged after deployment against actual incoming Google NAQI observations.
              </p>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">
                <strong>Retrospective Held-Out Test Evaluation</strong> (<code>n = 89</code> test
                rows from the 30-day winter split) achieved <code>MAE = 1.7560</code>,{' '}
                <code>RMSE = 2.1970</code>, and <code>R² = 0.9995</code>. These two evaluations are
                kept strictly separate.
              </p>
            </section>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
