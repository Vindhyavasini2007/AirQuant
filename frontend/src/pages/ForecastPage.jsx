import { AlertCircle, Loader2 } from 'lucide-react';
import ForecastSection from '../components/ForecastSection';
import PollutantGrid from '../components/PollutantGrid';
import { useDashboardData } from '../hooks/useDashboardData';
import DashboardLayout from '../layouts/DashboardLayout';

export default function ForecastPage() {
  const { data, loading, error, refresh } = useDashboardData(24);
  const f1 = data?.next_hour_forecast;
  const f24 = data?.next_24h_forecast;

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
        <div className="space-y-6">
          <ForecastSection nextHour={f1} next24Hours={f24} />
          {f1?.available && (
            <div>
              <h3 className="mb-2 text-sm font-bold text-slate-700">
                Predicted Pollutants (+1h)
              </h3>
              <PollutantGrid pollutants={f1.predicted_pollutants} units={data?.units} />
            </div>
          )}
          {f24?.available && (
            <div>
              <h3 className="mb-2 text-sm font-bold text-slate-700">
                Predicted Pollutants (+24h)
              </h3>
              <PollutantGrid pollutants={f24.predicted_pollutants} units={data?.units} />
            </div>
          )}
        </div>
      )}
    </DashboardLayout>
  );
}
