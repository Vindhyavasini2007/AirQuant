import { AlertCircle, Loader2 } from 'lucide-react';
import CurrentAqiCard from '../components/CurrentAqiCard';
import GhaziabadMap from '../components/GhaziabadMap';
import GhaziabadOverviewSection from '../components/GhaziabadOverviewSection';
import HistoryChart from '../components/HistoryChart';
import { useLocationContext } from '../context/LocationContext';
import { useDashboardData } from '../hooks/useDashboardData';
import DashboardLayout from '../layouts/DashboardLayout';

export default function DashboardPage() {
  const { data, loading, error, refresh } = useDashboardData(24);
  const { selectedArea, setSelectedArea } = useLocationContext();
  const current = data?.current_aqi;
  const areaData = data?.ghaziabad_overview?.individual_area_stations;
  const stations = areaData?.stations || [];
  const excluded = areaData?.excluded_stations || [];

  return (
    <DashboardLayout
      title="Dashboard"
      lastUpdated={current?.last_updated}
      onRefresh={refresh}
      loading={loading}
    >
      {loading && !data ? (
        <div className="flex h-64 flex-col items-center justify-center gap-3 rounded-2xl border border-slate-200 bg-white">
          <Loader2 className="h-7 w-7 animate-spin text-slate-600" />
          <p className="text-sm font-medium text-slate-500">Loading Ghaziabad air-quality data...</p>
        </div>
      ) : error ? (
        <div className="flex items-start gap-3 rounded-2xl border border-red-200 bg-red-50 p-5 text-sm text-red-800">
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0" />
          <div>
            <p className="font-bold">Backend API Unavailable</p>
            <p className="mt-1">{error}</p>
          </div>
        </div>
      ) : (
        <div className="space-y-6">
          <GhaziabadOverviewSection
            overview={data?.ghaziabad_overview}
            nextHourForecast={data?.next_hour_forecast}
            next24Hours={data?.next_24h_forecast}
            loadingForecast={loading}
            showForecastRow
          />
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <HistoryChart records={data?.recent_history} />
            <GhaziabadMap
              current={current}
              stations={stations}
              excluded={excluded}
              selectedArea={selectedArea}
              onSelectArea={setSelectedArea}
            />
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
