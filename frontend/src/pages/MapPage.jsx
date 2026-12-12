import { AlertCircle, CheckCircle2, Clock, MapPin, Radio } from 'lucide-react';
import GhaziabadMap, { getUsEpaCategory } from '../components/GhaziabadMap';
import { GHAZIABAD_AREAS, useLocationContext } from '../context/LocationContext';
import { useDashboardData } from '../hooks/useDashboardData';
import DashboardLayout from '../layouts/DashboardLayout';
import { formatUtcTimestamp } from '../utils/aqiHelpers';

const US_EPA_LEGEND = [
  { label: 'Good', range: '0–50', dot: 'bg-emerald-500' },
  { label: 'Moderate', range: '51–100', dot: 'bg-yellow-500' },
  { label: 'Unhealthy for Sensitive Groups', range: '101–150', dot: 'bg-orange-500' },
  { label: 'Unhealthy', range: '151–200', dot: 'bg-red-500' },
  { label: 'Very Unhealthy', range: '201–300', dot: 'bg-purple-600' },
  { label: 'Hazardous', range: '301–500', dot: 'bg-rose-900' },
];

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
      title="Air Quality Map"
      lastUpdated={data?.ghaziabad_overview?.google_air_quality?.observation_timestamp || current?.last_updated}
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
          {/* Main Map + Monitoring Station Side Panel */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
            <div className="lg:col-span-2">
              <GhaziabadMap
                stations={stations}
                excluded={excluded}
                selectedArea={selectedArea}
                onSelectArea={setSelectedArea}
                heightClass="h-[520px]"
              />
            </div>

            <aside className="flex flex-col rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <div>
                  <h2 className="text-base font-bold text-slate-900">Monitoring Stations</h2>
                  <p className="text-xs text-slate-500">Click a station to focus on map</p>
                </div>
                <span className="rounded-full bg-sky-50 px-2.5 py-0.5 text-[11px] font-semibold text-sky-700">
                  US EPA AQI
                </span>
              </div>

              <div className="mt-4 space-y-2.5">
                {GHAZIABAD_AREAS.map((area) => {
                  const st = stations.find((s) => s.area_name === area);
                  const ex = excluded.find((s) => s.area_name === area);
                  const cat = getUsEpaCategory(st?.aqi);
                  const isSelected = selectedArea === area;

                  return (
                    <button
                      key={area}
                      type="button"
                      onClick={() => setSelectedArea(area)}
                      className={`flex w-full cursor-pointer items-center justify-between rounded-xl border p-3.5 text-left transition-all ${
                        isSelected
                          ? 'border-sky-500 bg-sky-50/70 ring-1 ring-sky-200'
                          : 'border-slate-200 bg-white hover:border-sky-300'
                      }`}
                    >
                      <div>
                        <p className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
                          <MapPin className="h-3.5 w-3.5 text-sky-500" />
                          {area}
                        </p>
                        {st ? (
                          <p className="mt-0.5 text-[11px] text-slate-500">
                            {formatUtcTimestamp(st.observation_timestamp)} IST
                          </p>
                        ) : (
                          <p className="mt-0.5 text-[11px] text-amber-600">
                            {ex?.reason ? 'Stale (>4h)' : 'Unavailable'}
                          </p>
                        )}
                      </div>

                      {st ? (
                        <div className="text-right">
                          <span className="text-xl font-extrabold text-slate-900">{st.aqi}</span>
                          <span className={`ml-2 rounded-full px-2 py-0.5 text-[10px] font-semibold ${cat.badge}`}>
                            {cat.label}
                          </span>
                        </div>
                      ) : (
                        <Radio className="h-4 w-4 text-slate-400" />
                      )}
                    </button>
                  );
                })}
              </div>

              {/* Selected Station Details */}
              <div className="mt-5 rounded-xl border border-slate-100 bg-slate-50 p-4 text-xs">
                <p className="font-bold text-slate-800">{selectedArea} — Details</p>
                {selectedStation ? (
                  <div className="mt-2 space-y-1.5 text-slate-600">
                    <p>
                      AQI:{' '}
                      <strong className="text-slate-900">
                        {selectedStation.aqi} (US EPA AQI)
                      </strong>
                    </p>
                    <p>
                      Dominant Pollutant:{' '}
                      <strong className="uppercase text-slate-900">
                        {selectedStation.dominant_pollutant || '—'}
                      </strong>
                    </p>
                    <p className="flex items-center gap-1 text-emerald-700">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Fresh reading (within 4h limit)
                    </p>
                    <p className="flex items-center gap-1 text-slate-500">
                      <Clock className="h-3.5 w-3.5" />
                      {formatUtcTimestamp(selectedStation.observation_timestamp)} IST
                    </p>
                    <p className="text-[11px] text-slate-400">Source: WAQI (CPCB)</p>
                  </div>
                ) : (
                  <div className="mt-2 space-y-1 text-amber-700">
                    <p className="font-semibold">AQI: Unavailable</p>
                    <p>{selectedExcluded?.reason || 'No fresh WAQI reading available.'}</p>
                    <p className="text-[11px] text-slate-400">Source: WAQI (CPCB)</p>
                  </div>
                )}
              </div>
            </aside>
          </div>

          {/* Bottom Legend & Source Info */}
          <section className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex flex-wrap items-center gap-3">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                US EPA AQI Scale:
              </span>
              {US_EPA_LEGEND.map((item) => (
                <span key={item.label} className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-700">
                  <span className={`h-2.5 w-2.5 rounded-full ${item.dot}`} />
                  {item.label} ({item.range})
                </span>
              ))}
            </div>
            <span className="text-xs text-slate-400">
              Station data: WAQI (CPCB) • Map tiles: OpenStreetMap / CARTO / Esri
            </span>
          </section>
        </div>
      )}
    </DashboardLayout>
  );
}
