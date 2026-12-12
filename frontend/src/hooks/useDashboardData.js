import { useCallback, useEffect, useState } from 'react';
import {
  fetchDashboardSummary,
  fetchGhaziabadOverview,
} from '../api/aqi';

export function useDashboardData(historyHours = 24) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [summary, overviewResult] = await Promise.allSettled([
        fetchDashboardSummary(historyHours),
        fetchGhaziabadOverview(),
      ]);

      if (summary.status === 'rejected') {
        throw summary.reason;
      }

      const ghaziabadOverview =
        overviewResult.status === 'fulfilled'
          ? overviewResult.value
          : {
              city: 'Ghaziabad',
              error:
                overviewResult.reason?.response?.data?.detail ||
                overviewResult.reason?.message ||
                'Unable to reach Ghaziabad overview endpoint.',
            };

      setData({
        ...summary.value,
        ghaziabad_overview: ghaziabadOverview,
      });
    } catch (err) {
      const msg =
        err?.response?.data?.detail ||
        err?.message ||
        'Unable to reach the AirQuant backend API.';
      setError(msg);
    } finally {
      setLoading(false);
    }
  }, [historyHours]);

  useEffect(() => {
    load();
    const intervalId = setInterval(load, 5 * 60 * 1000);
    return () => clearInterval(intervalId);
  }, [load]);

  return { data, loading, error, refresh: load };
}
