import { apiClient } from './client';

export async function fetchCurrentAqi() {
  const { data } = await apiClient.get('/api/aqi/current');
  return data;
}

export async function fetchWaqiCurrentAqi() {
  const { data } = await apiClient.get('/api/aqi/waqi-current');
  return data;
}

export async function fetchGhaziabadOverview() {
  const { data } = await apiClient.get('/api/aqi/ghaziabad');
  return data;
}

export async function fetchAqiHistory(hours = 24) {
  const { data } = await apiClient.get('/api/aqi/history', {
    params: { hours },
  });
  return data;
}

export async function fetchNextHourForecast() {
  const { data } = await apiClient.get('/api/forecast/next-hour');
  return data;
}

export async function fetchGoogleForecastAccuracy(days = 7) {
  const { data } = await apiClient.get('/api/forecast/google/accuracy', {
    params: { days },
  });
  return data;
}

export async function fetchNext24HourForecast() {
  const { data } = await apiClient.get('/api/forecast/next-24-hours');
  return data;
}

export async function fetchDashboardSummary(historyHours = 24) {
  const { data } = await apiClient.get('/api/dashboard/summary', {
    params: { history_hours: historyHours },
  });
  return data;
}
