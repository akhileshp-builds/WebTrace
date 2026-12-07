import { useCallback, useState } from 'react';
import { monitoringService } from '../services/monitoringService';

export function useMonitoring() {
  const [monitors, setMonitors] = useState([]);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchMonitoring = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [listData, summaryData] = await Promise.all([
        monitoringService.listMonitors(),
        monitoringService.getSummary(),
      ]);
      setMonitors(listData.results || listData || []);
      setSummary(summaryData);
    } catch (err) {
      setError(err.response?.data?.message || 'Could not load monitoring configurations.');
    } finally {
      setLoading(false);
    }
  }, []);

  return { monitors, summary, loading, error, fetchMonitoring, setMonitors };
}
