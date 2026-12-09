const POLLUTANT_META = [
  { key: 'PM2.5', label: 'PM2.5', desc: 'Fine particulate matter' },
  { key: 'PM10', label: 'PM10', desc: 'Coarse particulate matter' },
  { key: 'NO2', label: 'NO₂', desc: 'Nitrogen dioxide' },
  { key: 'SO2', label: 'SO₂', desc: 'Sulfur dioxide' },
  { key: 'CO', label: 'CO', desc: 'Carbon monoxide' },
  { key: 'O3', label: 'O₃', desc: 'Ground-level ozone' },
];

export default function PollutantGrid({
  pollutants,
  units,
  title = 'Current Pollutant Concentrations',
  subtitle = 'Latest hourly observation',
}) {
  return (
    <section>
      <div className="mb-3.5 flex items-center justify-between">
        <h2 className="text-lg font-bold text-slate-900">{title}</h2>
        <span className="text-xs font-medium text-slate-500">{subtitle}</span>
      </div>

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
        {POLLUTANT_META.map(({ key, label, desc }) => {
          const val = pollutants?.[key];
          const unit = units?.[key] || (key === 'CO' ? 'mg/m³' : 'µg/m³');
          const formatted =
            val === null || val === undefined
              ? '—'
              : key === 'CO'
                ? Number(val).toFixed(3)
                : Number(val).toFixed(1);

          return (
            <div
              key={key}
              className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs transition-all hover:-translate-y-0.5 hover:shadow-sm"
            >
              <div className="flex items-baseline justify-between">
                <span className="text-sm font-bold text-slate-900">{label}</span>
                <span className="text-[11px] font-medium text-slate-400">{unit}</span>
              </div>
              <p className="mt-2 text-2xl font-extrabold tracking-tight text-slate-900">
                {formatted}
              </p>
              <p className="mt-1 truncate text-[11px] text-slate-500">{desc}</p>
            </div>
          );
        })}
      </div>
    </section>
  );
}
