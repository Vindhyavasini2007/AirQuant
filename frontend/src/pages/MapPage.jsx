import GhaziabadMap from '../components/GhaziabadMap';
import { useDashboardData } from '../hooks/useDashboardData';
import DashboardLayout from '../layouts/DashboardLayout';

export default function MapPage() {
  const { data, loading, refresh } = useDashboardData(24);
  const current = data?.current_aqi;

  return (
    <DashboardLayout
      title="Map"
      lastUpdated={current?.last_updated}
      onRefresh={refresh}
      loading={loading}
    >
      <GhaziabadMap current={current} heightClass="h-[520px]" />
    </DashboardLayout>
  );
}
