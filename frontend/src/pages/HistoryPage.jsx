import { useCallback, useEffect, useMemo, useState } from 'react';
import { Activity, AlertCircle, ArrowDown, ArrowUp, Clock, Loader2 } from 'lucide-react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { fetchAqiHistory } from '../api/aqi';
import HistoryChart from '../components/HistoryChart';
import { useTheme } from '../context/ThemeContext';
import DashboardLayout from '../layouts/DashboardLayout';
import { formatShortHour, formatUtcTimestamp, getCategoryMeta } from '../utils/aqiHelpers';

const POLLUTANTS = [
  { key: 'PM2.5', unit: 'µg/m³', decimals: 1 },
  { key: 'PM10', unit: 'µg/m³', decimals: 1 },
  { key: 'NO2', unit: 'µg/m³', decimals: 1 },
  { key: 'SO2', unit: 'µg/m³', decimals: 1 },
  { key: 'CO', unit: 'mg/m³', decimals: 3 },
  { key: 'O3', unit: 'µg/m³', decimals: 1 },
];

export default function HistoryPage() {
  const { isDark } = useTheme();
  const [hours, setHours] = useState(24);
  const [selectedPollutant, setSelectedPollutant] = useState('PM2.5');
  const [historyData, setHistoryData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchAqiHistory(hours);
      setHistoryData(res);
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || 'Failed to load history.');
    } finally {
      setLoading(false);
    }
  }, [hours]);

  useEffect(() => {
    load();
  }, [load]);

  const records = historyData?.records || [];

  const summary = useMemo(() => {
    const valid = records.map((r) => r.aqi).filter((v) => typeof v === 'number' && Number.isFinite(v));
    if (valid.length === 0) {
      return { avg: null, max: null, min: null };
    }
    const sum = valid.reduce((acc, v) => acc + v, 0);
    return {
      avg: Math.round(sum / valid.length),
      max: Math.max(...valid),
      min: Math.min(...valid),
    };
  }, [records]);

  const pollutantMeta = POLLUTANTS.find((p) => p.key === selectedPollutant) || POLLUTANTS[0];

  const pollutantChartData = useMemo(
    () =>
      records
        .map((r) => ({
          timeLabel: formatShortHour(r.timestamp),
          fullTime: formatUtcTimestamp(r.timestamp),
          value: r.pollutants?.[selectedPollutant] ?? null,
        }))
        .filter((d) => typeof d.value === 'number' && Number.isFinite(d.value)),
    [records, selectedPollutant]
  );

  return (
    <DashboardLayout
      title="History"
      lastUpdated={records[records.length - 1]?.timestamp}
      onRefresh={load}
      loading={loading}
    >
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm font-medium text-slate-600">Select historical window:</p>
        <div className="flex gap-2">
          {[24, 48, 72].map((h) => (
            <button
              key={h}
              type="button"
              onClick={() => setHours(h)}
              className={`rounded-xl px-4 py-2 text-xs font-semibold transition ${
                hours === h
                  ? 'bg-slate-900 text-white shadow-xs'
                  : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-100'
              }`}
            >
              {h}h
            </button>
          ))}
        </div>
      </div>

      {loading && !historyData ? (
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
          {/* 1. Historical Summary Cards */}
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <div className="rounded-2xl border border-sky-200/80 bg-gradient-to-br from-white to-sky-50/60 p-5 shadow-sm">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
                <span>Average AQI</span>
                <Activity className="h-4 w-4 text-sky-600" />
              </div>
              <p className="mt-2 text-3xl font-extrabold text-slate-900">
                {summary.avg ?? '—'}
              </p>
            </div>

            <div className="rounded-2xl border border-amber-200/80 bg-gradient-to-br from-white to-amber-50/60 p-5 shadow-sm">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
                <span>Highest AQI</span>
                <ArrowUp className="h-4 w-4 text-amber-600" />
              </div>
              <p className="mt-2 text-3xl font-extrabold text-slate-900">
                {summary.max ?? '—'}
              </p>
            </div>

            <div className="rounded-2xl border border-emerald-200/80 bg-gradient-to-br from-white to-emerald-50/60 p-5 shadow-sm">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
                <span>Lowest AQI</span>
                <ArrowDown className="h-4 w-4 text-emerald-600" />
              </div>
              <p className="mt-2 text-3xl font-extrabold text-slate-900">
                {summary.min ?? '—'}
              </p>
            </div>

            <div className="rounded-2xl border border-indigo-200/80 bg-gradient-to-br from-white to-indigo-50/60 p-5 shadow-sm">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
                <span>Selected Period</span>
                <Clock className="h-4 w-4 text-indigo-600" />
              </div>
              <p className="mt-2 text-3xl font-extrabold text-slate-900">{hours}h</p>
              <p className="mt-0.5 text-xs text-slate-500">{records.length} hourly records</p>
            </div>
          </div>

          {/* 2. Historical AQI Trend Chart */}
          <HistoryChart records={records} />

          {/* 3. Pollutant Historical Trends */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-lg font-bold text-slate-900">
                  Pollutant Historical Trend ({selectedPollutant})
                </h2>
                <p className="text-xs text-slate-500">
                  Hourly Open-Meteo CAMS concentrations in {pollutantMeta.unit}
                </p>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {POLLUTANTS.map((p) => (
                  <button
                    key={p.key}
                    type="button"
                    onClick={() => setSelectedPollutant(p.key)}
                    className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                      selectedPollutant === p.key
                        ? 'bg-sky-600 text-white'
                        : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                    }`}
                  >
                    {p.key}
                  </button>
                ))}
              </div>
            </div>

            {pollutantChartData.length === 0 ? (
              <div className="flex h-56 items-center justify-center text-sm text-slate-400">
                No historical {selectedPollutant} records available.
              </div>
            ) : (
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={pollutantChartData} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                    <defs>
                      <linearGradient id="polGradient" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#0284c7" stopOpacity={0.22} />
                        <stop offset="95%" stopColor="#0284c7" stopOpacity={0.0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke={isDark ? '#334155' : '#e2e8f0'} />
                    <XAxis dataKey="timeLabel" tick={{ fontSize: 11, fill: isDark ? '#94a3b8' : '#64748b' }} />
                    <YAxis tick={{ fontSize: 11, fill: isDark ? '#94a3b8' : '#64748b' }} />
                    <Tooltip
                      contentStyle={
                        isDark
                          ? { backgroundColor: '#0f172a', borderColor: '#334155', color: '#f8fafc', borderRadius: '0.75rem' }
                          : { backgroundColor: '#ffffff', borderColor: '#e2e8f0', color: '#0f172a', borderRadius: '0.75rem' }
                      }
                      formatter={(val) => [`${val} ${pollutantMeta.unit}`, selectedPollutant]}
                      labelFormatter={(_, payload) => payload?.[0]?.payload?.fullTime || ''}
                    />
                    <Area
                      type="monotone"
                      dataKey="value"
                      stroke="#0284c7"
                      strokeWidth={2}
                      fill="url(#polGradient)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            )}
          </section>

          {/* 4. Historical Readings Table */}
          <div className="max-h-[480px] overflow-auto rounded-2xl border border-slate-200 bg-white shadow-sm">
            <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
              <thead className="sticky top-0 z-10 bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-600">
                <tr>
                  <th className="px-4 py-3.5">Timestamp (IST)</th>
                  <th className="px-4 py-3.5 text-right">AQI</th>
                  <th className="px-4 py-3.5">Category</th>
                  <th className="px-4 py-3.5 text-right">PM2.5 (µg/m³)</th>
                  <th className="px-4 py-3.5 text-right">PM10 (µg/m³)</th>
                  <th className="px-4 py-3.5 text-right">NO₂ (µg/m³)</th>
                  <th className="px-4 py-3.5 text-right">SO₂ (µg/m³)</th>
                  <th className="px-4 py-3.5 text-right">CO (mg/m³)</th>
                  <th className="px-4 py-3.5 text-right">O₃ (µg/m³)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {[...records].reverse().map((r) => {
                  const meta = getCategoryMeta(r.aqi_category);
                  return (
                    <tr key={r.timestamp} className="even:bg-slate-50/60 hover:bg-sky-50/40">
                      <td className="whitespace-nowrap px-4 py-3 font-medium text-slate-700">
                        {formatUtcTimestamp(r.timestamp)}
                      </td>
                      <td className="px-4 py-3 text-right font-bold text-slate-900">
                        {r.aqi ?? '—'}
                      </td>
                      <td className="px-4 py-3">
                        <span
                          className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-semibold ${meta.badgeClass}`}
                        >
                          {r.aqi_category || '—'}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right text-slate-600">
                        {r.pollutants?.['PM2.5'] != null ? r.pollutants['PM2.5'].toFixed(1) : '—'}
                      </td>
                      <td className="px-4 py-3 text-right text-slate-600">
                        {r.pollutants?.['PM10'] != null ? r.pollutants['PM10'].toFixed(1) : '—'}
                      </td>
                      <td className="px-4 py-3 text-right text-slate-600">
                        {r.pollutants?.['NO2'] != null ? r.pollutants['NO2'].toFixed(1) : '—'}
                      </td>
                      <td className="px-4 py-3 text-right text-slate-600">
                        {r.pollutants?.['SO2'] != null ? r.pollutants['SO2'].toFixed(1) : '—'}
                      </td>
                      <td className="px-4 py-3 text-right text-slate-600">
                        {r.pollutants?.['CO'] != null ? r.pollutants['CO'].toFixed(3) : '—'}
                      </td>
                      <td className="px-4 py-3 text-right text-slate-600">
                        {r.pollutants?.['O3'] != null ? r.pollutants['O3'].toFixed(1) : '—'}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
