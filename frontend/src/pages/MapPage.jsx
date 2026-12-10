import { AlertCircle, CheckCircle2, Clock, MapPin, Radio } from 'lucide-react';
import GhaziabadMap from '../components/GhaziabadMap';
import { GHAZIABAD_AREAS, useLocationContext } from '../context/LocationContext';
import { useDashboardData } from '../hooks/useDashboardData';
import DashboardLayout from '../layouts/DashboardLayout';
import { CPCB_CATEGORIES, formatUtcTimestamp } from '../utils/aqiHelpers';

const AREA_NAMES = GHAZIABAD_AREAS;

function formatFreshness(freshness) {
  if (!freshness || freshness.age_minutes == null) return 'Fresh';
  const mins = Math.round(freshness.age_minutes);
  if (mins < 60) return `Fresh (${mins}m ago)`;
  return `Fresh (${(mins / 60).toFixed(1)}h ago)`;
}

export default function MapPage() {
  const { data, loading, error, refresh } = useDashboardData(24);
  const { selectedArea, setSelectedArea } = useLocationContext();

  const current = data?.current_aqi;
  const areaData = data?.ghaziabad_overview?.individual_area_stations;
  const stations = areaData?.stations || [];
  const excluded = areaData?.excluded_stations || [];

  const selectedStation = stations.find((s) => s.area_name === selectedArea);
  const selectedExcluded = excluded.find((s) => s.area_name === selectedArea);

  return (
    <DashboardLayout
      title="Map"
      lastUpdated={current?.last_updated}
      onRefresh={refresh}
      loading={loading}
    >
      {error ? (
        <div className="flex items-center gap-2 rounded-2xl border border-red-200 bg-red-50 p-5 text-sm text-red-800">
          <AlertCircle className="h-5 w-5 shrink-0" />
          <span>{error}</span>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Two-column Map + Selected Location Info Panel */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
            <div className="lg:col-span-2">
              <GhaziabadMap current={current} heightClass="h-[460px]" />
            </div>

            <section className="flex h-full flex-col rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-sky-50 px-3 py-1 text-xs font-semibold text-sky-800">
                    <MapPin className="h-3.5 w-3.5 text-sky-600" />
                    Selected Area
                  </span>
                  <span className="text-xs font-semibold text-slate-400">US EPA AQI (WAQI)</span>
                </div>

                <h2 className="mt-4 text-2xl font-extrabold text-slate-900">{selectedArea}</h2>
                <p className="text-xs text-slate-500">Ghaziabad, Uttar Pradesh</p>

                {selectedStation ? (
                  <div className="mt-5 space-y-4">
                    <div className="rounded-xl bg-sky-50/70 p-4 ring-1 ring-sky-100">
                      <p className="text-xs font-semibold text-slate-500">Current Station AQI</p>
                      <div className="mt-1 flex items-baseline gap-2">
                        <span className="text-4xl font-extrabold text-slate-900">
                          {selectedStation.aqi}
                        </span>
                        <span className="text-xs font-semibold text-sky-700">
                          US EPA AQI (WAQI)
                        </span>
                      </div>
                    </div>

                    <div className="grid grid-cols-2 gap-3 rounded-xl bg-slate-50 p-3.5 text-xs">
                      <div>
                        <p className="text-slate-400">Dominant Pollutant</p>
                        <p className="mt-0.5 font-bold uppercase text-slate-900">
                          {selectedStation.dominant_pollutant || '—'}
                        </p>
                      </div>
                      <div>
                        <p className="text-slate-400">Freshness</p>
                        <p className="mt-0.5 flex items-center gap-1 font-semibold text-emerald-700">
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          {formatFreshness(selectedStation.data_freshness)}
                        </p>
                      </div>
                    </div>

                    <div className="flex items-center gap-1.5 text-xs text-slate-500">
                      <Clock className="h-3.5 w-3.5 text-slate-400" />
                      <span>Observed: {formatUtcTimestamp(selectedStation.observation_timestamp)} IST</span>
                    </div>
                  </div>
                ) : (
                  <div className="mt-5 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
                    <div className="flex items-start gap-2">
                      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                      <div>
                        <p className="font-semibold">Station reading stale or unavailable</p>
                        <p className="mt-1 text-xs">
                          {selectedExcluded?.reason ||
                            'No fresh reading within the 4-hour WAQI freshness limit.'}
                        </p>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              <p className="mt-6 border-t border-slate-100 pt-3.5 text-[11px] text-slate-400">
                Station readings use US EPA AQI (WAQI) and are not averaged.
              </p>
            </section>
          </div>

          {/* Area Monitoring Cards */}
          <section>
            <h2 className="mb-3.5 text-lg font-bold text-slate-900">
              Ghaziabad Area Monitoring Stations
            </h2>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {AREA_NAMES.map((area) => {
                const st = stations.find((s) => s.area_name === area);
                const ex = excluded.find((s) => s.area_name === area);
                const isSelected = selectedArea === area;

                return (
                  <button
                    key={area}
                    type="button"
                    onClick={() => setSelectedArea(area)}
                    className={`cursor-pointer rounded-2xl border p-4 text-left shadow-xs transition-all hover:border-sky-300 hover:shadow-md ${
                      isSelected
                        ? 'border-sky-500 bg-sky-50/80 ring-2 ring-sky-200'
                        : 'border-slate-200 bg-white'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-bold text-slate-900">{area}</span>
                      {st ? (
                        <Radio className="h-4 w-4 text-emerald-600" />
                      ) : (
                        <AlertCircle className="h-4 w-4 text-amber-500" />
                      )}
                    </div>

                    {st ? (
                      <div className="mt-3">
                        <div className="flex items-baseline gap-2">
                          <span className="text-2xl font-extrabold text-slate-900">{st.aqi}</span>
                          <span className="text-[11px] font-semibold text-sky-700">US EPA AQI</span>
                        </div>
                        <p className="mt-1 text-[11px] text-slate-500">
                          {formatUtcTimestamp(st.observation_timestamp)} IST
                        </p>
                      </div>
                    ) : (
                      <div className="mt-3">
                        <p className="text-xs font-semibold text-amber-700">Stale / Unavailable</p>
                        <p className="mt-0.5 line-clamp-2 text-[11px] text-slate-500">
                          {ex?.reason || 'Outside 4h freshness limit'}
                        </p>
                      </div>
                    )}
                  </button>
                );
              })}
            </div>
          </section>

          {/* India AQI Reference Scale Legend */}
          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-bold text-slate-900">India AQI Reference Scale</h2>
              <span className="text-xs text-slate-500">Reference categories (0–500)</span>
            </div>
            <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 lg:grid-cols-6">
              {CPCB_CATEGORIES.map((cat) => (
                <div key={cat.name} className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50 px-3 py-2 text-xs">
                  <span className="flex items-center gap-1.5 font-semibold text-slate-800">
                    <span className={`h-2.5 w-2.5 rounded-full ${cat.dotClass}`} />
                    {cat.name}
                  </span>
                  <span className="font-medium text-slate-500">{cat.range}</span>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}
    </DashboardLayout>
  );
}
