import { AlertCircle, Loader2 } from 'lucide-react';
import CurrentAqiCard from '../components/CurrentAqiCard';
import GhaziabadOverviewSection from '../components/GhaziabadOverviewSection';
import { useDashboardData } from '../hooks/useDashboardData';
import DashboardLayout from '../layouts/DashboardLayout';
import { CPCB_CATEGORIES } from '../utils/aqiHelpers';

export default function LiveAqiPage() {
  const { data, loading, error, refresh } = useDashboardData(24);
  const current = data?.current_aqi;

  return (
    <DashboardLayout
      title="Live AQI"
      lastUpdated={current?.last_updated}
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
          <GhaziabadOverviewSection overview={data?.ghaziabad_overview} />

          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-bold text-slate-900">India AQI Health Categories</h2>
              <span className="text-xs text-slate-500">Reference scale (0–500)</span>
            </div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {CPCB_CATEGORIES.map((cat) => (
                <div key={cat.name} className="rounded-xl border border-slate-100 bg-slate-50 p-3">
                  <div className="flex items-center justify-between">
                    <span className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cat.badgeClass}`}>
                      {cat.name}
                    </span>
                    <span className="text-xs font-bold text-slate-500">{cat.range}</span>
                  </div>
                  <p className="mt-2 text-xs text-slate-600">{cat.advice}</p>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}
    </DashboardLayout>
  );
}
