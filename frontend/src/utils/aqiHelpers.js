export const CPCB_CATEGORIES = [
  {
    name: 'Good',
    range: '0–50',
    badgeClass: 'bg-emerald-100 text-emerald-800 border-emerald-200',
    accentText: 'text-emerald-600',
    dotClass: 'bg-emerald-500',
    advice: 'Minimal health impact. Air quality is clean for all outdoor activities.',
  },
  {
    name: 'Satisfactory',
    range: '51–100',
    badgeClass: 'bg-lime-100 text-lime-800 border-lime-200',
    accentText: 'text-lime-600',
    dotClass: 'bg-lime-500',
    advice: 'Minor breathing discomfort to sensitive people.',
  },
  {
    name: 'Moderate',
    range: '101–200',
    badgeClass: 'bg-amber-100 text-amber-800 border-amber-200',
    accentText: 'text-amber-600',
    dotClass: 'bg-amber-500',
    advice: 'Breathing discomfort to people with asthma, heart, or lung conditions.',
  },
  {
    name: 'Poor',
    range: '201–300',
    badgeClass: 'bg-orange-100 text-orange-800 border-orange-200',
    accentText: 'text-orange-600',
    dotClass: 'bg-orange-500',
    advice: 'Breathing discomfort to most people on prolonged exposure.',
  },
  {
    name: 'Very Poor',
    range: '301–400',
    badgeClass: 'bg-red-100 text-red-800 border-red-200',
    accentText: 'text-red-600',
    dotClass: 'bg-red-500',
    advice: 'Respiratory illness on prolonged exposure. Limit outdoor exertion.',
  },
  {
    name: 'Severe',
    range: '401–500',
    badgeClass: 'bg-rose-200 text-rose-900 border-rose-300',
    accentText: 'text-rose-700',
    dotClass: 'bg-rose-700',
    advice: 'Affects healthy people and seriously impacts those with existing diseases.',
  },
];

export function getCategoryMeta(categoryName) {
  return (
    CPCB_CATEGORIES.find((c) => c.name === categoryName) || {
      name: categoryName || 'Unavailable',
      range: '—',
      badgeClass: 'bg-slate-100 text-slate-700 border-slate-200',
      accentText: 'text-slate-600',
      dotClass: 'bg-slate-400',
      advice: 'Sufficient data is not yet available to determine health guidance.',
    }
  );
}

export function formatUtcTimestamp(isoStr) {
  if (!isoStr) return 'Unavailable';
  const normalized = isoStr.endsWith('Z') || isoStr.includes('+') ? isoStr : `${isoStr}Z`;
  const d = new Date(normalized);
  if (Number.isNaN(d.getTime())) return isoStr;
  return d.toLocaleString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
  });
}

export function formatShortHour(isoStr) {
  if (!isoStr) return '';
  const normalized = isoStr.endsWith('Z') || isoStr.includes('+') ? isoStr : `${isoStr}Z`;
  const d = new Date(normalized);
  if (Number.isNaN(d.getTime())) return isoStr;
  return d.toLocaleTimeString('en-IN', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  });
}
