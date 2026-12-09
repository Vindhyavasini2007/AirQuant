import DashboardLayout from '../layouts/DashboardLayout';

export default function AboutPage() {
  return (
    <DashboardLayout title="About AirQuant">
      <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs text-sm text-slate-700">
        <h2 className="text-lg font-bold text-slate-900">About AirQuant</h2>
        <p>
          <strong>AirQuant</strong> is an environmental analytics and Machine Learning air-quality
          forecasting platform focused on <strong>Ghaziabad, Uttar Pradesh, India</strong>.
        </p>
        <ul className="list-disc space-y-1.5 pl-5 text-slate-600">
          <li>
            <strong>Live Observations:</strong> Hourly model-based atmospheric estimates from
            Open-Meteo (CAMS/ECMWF), stored in MongoDB. These are not official CPCB station
            bulletins.
          </li>
          <li>
            <strong>AQI Methodology:</strong> Indian CPCB National AQI breakpoints (24h rolling
            averages for PM2.5, PM10, NO₂, SO₂; 8h rolling averages for CO, O₃).
          </li>
          <li>
            <strong>ML Forecasting:</strong> Trained Linear Regression models predicting +1h and
            +24h AQI and all six pollutants using 88 time-series features.
          </li>
        </ul>
      </div>
    </DashboardLayout>
  );
}
