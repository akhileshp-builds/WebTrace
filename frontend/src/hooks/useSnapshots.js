import { useCallback, useState } from 'react';
import { snapshotService } from '../services/snapshotService';
import { websiteService } from '../services/websiteService';

export function useSnapshots() {
  const [capturing, setCapturing] = useState(false);
  const [captureError, setCaptureError] = useState(null);

  const captureNow = useCallback(async (pageId, snapshotType = 'webtrace_capture') => {
    setCapturing(true);
    setCaptureError(null);
    try {
      const snap = await websiteService.capturePage(pageId, snapshotType);
      return snap;
    } catch (err) {
      const msg =
        err.response?.data?.message ||
        "We couldn't capture this page. It may block automated browsing or be temporarily unavailable.";
      setCaptureError(msg);
      throw err;
    } finally {
      setCapturing(false);
    }
  }, []);

  const toggleSave = useCallback(async (snapshotId) => {
    return snapshotService.toggleSaveSnapshot(snapshotId);
  }, []);

  return { capturing, captureError, captureNow, toggleSave };
}
