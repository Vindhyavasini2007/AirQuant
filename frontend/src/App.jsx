import { BrowserRouter, Route, Routes } from 'react-router-dom';
import AboutPage from './pages/AboutPage';
import AccuracyPage from './pages/AccuracyPage';
import DashboardPage from './pages/DashboardPage';
import ForecastPage from './pages/ForecastPage';
import HistoryPage from './pages/HistoryPage';
import LiveAqiPage from './pages/LiveAqiPage';
import MapPage from './pages/MapPage';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/live-aqi" element={<LiveAqiPage />} />
        <Route path="/forecast" element={<ForecastPage />} />
        <Route path="/accuracy" element={<AccuracyPage />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/map" element={<MapPage />} />
        <Route path="/about" element={<AboutPage />} />
      </Routes>
    </BrowserRouter>
  );
}
