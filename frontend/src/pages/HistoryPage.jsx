import { useCallback, useEffect, useState } from 'react';
import { AlertCircle, Loader2 } from 'lucide-react';
import { fetchAqiHistory } from '../api/aqi';
import HistoryChart from '../components/HistoryChart';
import DashboardLayout from '../layouts/DashboardLayout';
import { formatUtcTimestamp, getCategoryMeta } from '../utils/aqiHelpers';

export default function HistoryPage() {
  const [hours, setHours] = useState(24);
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

  return (
    <DashboardLayout
      title="History"
      lastUpdated={records[records.length - 1]?.timestamp}
      onRefresh={load}
      loading={loading}
    >
      <div className="mb-4 flex items-center justify-between">
        <p className="text-sm text-slate-600">Select historical window:</p>
        <div className="flex gap-2">
          {[24, 48, 72].map((h) => (
            <button
              key={h}
              type="button"
              onClick={() => setHours(h)}
              className={`rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                hours === h
                  ? 'bg-slate-900 text-white'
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
        <div className="space-y-6">
          <HistoryChart records={records} />
          <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-xs">
            <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead className="bg-slate-50 font-semibold text-slate-600">
                <tr>
                  <th className="px-4 py-3">Timestamp</th>
                  <th className="px-4 py-3">AQI</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">PM2.5</th>
                  <th className="px-4 py-3">PM10</th>
                  <th className="px-4 py-3">CO (mg/m³)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {[...records].reverse().slice(0, 24).map((r) => {
                  const meta = getCategoryMeta(r.aqi_category);
                  return (
                    <tr key={r.timestamp} className="hover:bg-slate-50">
                      <td className="px-4 py-2.5 font-medium text-slate-700">
                        {formatUtcTimestamp(r.timestamp)}
                      </td>
                      <td className="px-4 py-2.5 font-bold text-slate-900">{r.aqi ?? '—'}</td>
                      <td className="px-4 py-2.5">
                        <span className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold ${meta.badgeClass}`}>
                          {r.aqi_category}
                        </span>
                      </td>
                      <td className="px-4 py-2.5 text-slate-600">{r.pollutants?.['PM2.5']?.toFixed(1)}</td>
                      <td className="px-4 py-2.5 text-slate-600">{r.pollutants?.['PM10']?.toFixed(1)}</td>
                      <td className="px-4 py-2.5 text-slate-600">{r.pollutants?.['CO']?.toFixed(3)}</td>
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
