import {
  Activity,
  ArrowRight,
  BarChart3,
  Cpu,
  Database,
  Globe,
  Layers,
  MapPin,
  Radio,
  ShieldCheck,
  Sparkles,
  Wind,
} from 'lucide-react';
import DashboardLayout from '../layouts/DashboardLayout';

const FEATURES = [
  {
    title: 'Live Air Quality',
    desc: 'Current Google NAQI (IN) and pollutant concentrations for Ghaziabad.',
    icon: Globe,
    accent: 'bg-sky-50 text-sky-600',
  },
  {
    title: 'AQI Forecasting',
    desc: 'Machine Learning predictions for the next 1 hour and next 24 hours.',
    icon: Sparkles,
    accent: 'bg-indigo-50 text-indigo-600',
  },
  {
    title: 'Area Monitoring',
    desc: 'Individual station readings for Indirapuram, Loni, Vasundhara, and Sanjay Nagar.',
    icon: Radio,
    accent: 'bg-teal-50 text-teal-600',
  },
  {
    title: 'Historical Analysis',
    desc: 'Historical AQI trends and hourly pollutant concentration charts.',
    icon: BarChart3,
    accent: 'bg-cyan-50 text-cyan-600',
  },
  {
    title: 'Interactive Map',
    desc: 'Geographic view of Ghaziabad monitoring areas powered by OpenStreetMap.',
    icon: MapPin,
    accent: 'bg-emerald-50 text-emerald-600',
  },
];

const WORKFLOW_STEPS = [
  {
    step: 'Data Sources',
    desc: 'Collects current conditions from Google Air Quality API, WAQI stations, and Open-Meteo CAMS.',
    icon: Database,
  },
  {
    step: 'Data Processing',
    desc: 'Validates timestamps, units, and rolling hourly windows using Pandas.',
    icon: Layers,
  },
  {
    step: 'Machine Learning',
    desc: 'Generates lag and rolling features for trained Linear Regression models.',
    icon: Cpu,
  },
  {
    step: 'AQI Forecast',
    desc: 'Produces +1h and +24h AQI and pollutant predictions for Ghaziabad.',
    icon: Activity,
  },
  {
    step: 'Dashboard',
    desc: 'Presents live readings, forecasts, trends, and maps in one clear interface.',
    icon: Wind,
  },
];

const TECH_STACK = [
  'React',
  'Tailwind CSS',
  'Python',
  'FastAPI',
  'MongoDB',
  'Pandas',
  'Scikit-learn',
  'Linear Regression',
  'Google Air Quality API',
  'Open-Meteo API',
  'Leaflet / OpenStreetMap',
];

export default function AboutPage() {
  return (
    <DashboardLayout title="About">
      <div className="space-y-7">
        {/* 1. Hero Section */}
        <section className="rounded-2xl border border-sky-200/80 bg-gradient-to-br from-white via-sky-50/60 to-teal-50/70 p-7 shadow-sm">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-sky-700">
            <Wind className="h-4 w-4 text-sky-600" />
            <span>Environmental Analytics Platform</span>
          </div>
          <h2 className="mt-2 text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl">
            About AirQuant
          </h2>
          <p className="mt-2 text-base font-semibold text-teal-700">
            Understand the air around you. Predict what comes next.
          </p>
          <p className="mt-3 max-w-3xl text-sm leading-relaxed text-slate-600">
            AirQuant monitors air quality across Ghaziabad, Uttar Pradesh, and uses trained
            machine learning models to forecast near-term AQI trends—helping residents and
            analysts track current conditions alongside 1-hour and 24-hour predictions.
          </p>
        </section>

        {/* 2. Key Features */}
        <section>
          <h3 className="mb-3.5 text-lg font-bold text-slate-900">Key Features</h3>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map(({ title, desc, icon: Icon, accent }) => (
              <div
                key={title}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs transition-shadow hover:shadow-sm"
              >
                <div className={`inline-flex rounded-xl p-2.5 ${accent}`}>
                  <Icon className="h-5 w-5" />
                </div>
                <h4 className="mt-3 text-base font-bold text-slate-900">{title}</h4>
                <p className="mt-1 text-sm leading-relaxed text-slate-600">{desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* 3. How AirQuant Works */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h3 className="mb-4 text-lg font-bold text-slate-900">How AirQuant Works</h3>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-5">
            {WORKFLOW_STEPS.map(({ step, desc, icon: Icon }, idx) => (
              <div
                key={step}
                className="relative flex flex-col rounded-xl border border-slate-100 bg-slate-50/80 p-4"
              >
                <div className="flex items-center justify-between">
                  <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-sky-100 text-sky-700">
                    <Icon className="h-4 w-4" />
                  </span>
                  {idx < WORKFLOW_STEPS.length - 1 && (
                    <ArrowRight className="hidden h-4 w-4 text-slate-300 md:block" />
                  )}
                </div>
                <p className="mt-3 text-sm font-bold text-slate-900">{step}</p>
                <p className="mt-1 text-xs leading-relaxed text-slate-600">{desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* 4. Technology Stack */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h3 className="mb-3.5 text-lg font-bold text-slate-900">Technology Stack</h3>
          <div className="flex flex-wrap gap-2.5">
            {TECH_STACK.map((tech) => (
              <span
                key={tech}
                className="rounded-xl border border-sky-200/80 bg-sky-50/60 px-3.5 py-2 text-xs font-semibold text-slate-800"
              >
                {tech}
              </span>
            ))}
          </div>
        </section>

        {/* 5. Data Sources and Transparency */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="mb-3 flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-teal-600" />
            <h3 className="text-lg font-bold text-slate-900">Data Sources &amp; Transparency</h3>
          </div>
          <ul className="space-y-2 text-sm leading-relaxed text-slate-600">
            <li>
              <strong className="text-slate-800">Google Air Quality API:</strong> Provides current{' '}
              <strong>Google NAQI (IN)</strong> and pollutant concentrations for Ghaziabad.
            </li>
            <li>
              <strong className="text-slate-800">Open-Meteo CAMS/ECMWF:</strong> Provides
              model-based hourly pollutant data used for historical analysis and the ML prediction
              pipeline.
            </li>
            <li>
              <strong className="text-slate-800">WAQI:</strong> Provides individual monitoring
              station readings on the <strong>US EPA AQI</strong> scale.
            </li>
            <li>
              <strong className="text-slate-800">Scale &amp; Forecast Disclaimer:</strong> Google
              NAQI (IN) and WAQI US EPA AQI use different scales and are never combined. ML
              forecasts are statistical estimates, not guaranteed future measurements, and
              AirQuant readings are not official CPCB station bulletins.
            </li>
          </ul>
        </section>
      </div>
    </DashboardLayout>
  );
}
