import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bookmark, Eye, Trash2 } from 'lucide-react';
import { snapshotService } from '../services/snapshotService';
import { useToast } from '../context/ToastContext';
import DashboardLayout from '../components/layout/DashboardLayout';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import EmptyState from '../components/common/EmptyState';
import Badge from '../components/common/Badge';
import { formatDateTime } from '../utils/dateUtils';
import { getProviderMeta } from '../utils/formatUtils';

export default function SavedSnapshots() {
  const { addToast } = useToast();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    snapshotService
      .getSavedSnapshots()
      .then((d) => setItems(d.results || d || []))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const handleUnsave = async (snapshotId) => {
    try {
      await snapshotService.toggleSaveSnapshot(snapshotId);
      setItems((prev) => prev.filter((item) => item.snapshot.id !== snapshotId));
      addToast('Snapshot removed from saved list.', 'info');
    } catch {
      addToast('Failed to remove snapshot.', 'error');
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Bookmark className="w-6 h-6 text-white" />
            Saved Snapshots
          </h1>
          <p className="text-sm text-[#A1A1AA] mt-1">
            Your bookmarked historical archives and WebTrace captures.
          </p>
        </div>

        {!loading && items.length === 0 ? (
          <EmptyState
            icon={Bookmark}
            title="No saved snapshots yet"
            description="Bookmark any snapshot from a website's history list to keep it handy here."
          />
        ) : (
          <div className="space-y-3">
            {items.map(({ id, snapshot }) => {
              const prov = getProviderMeta(snapshot.provider);
              return (
                <Card
                  key={id}
                  className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
                >
                  <div className="space-y-1 min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-semibold text-white">
                        {snapshot.domain}
                        <span className="font-mono text-[#A1A1AA]">{snapshot.path}</span>
                      </span>
                      <Badge tone={snapshot.provider === 'webtrace' ? 'purple' : 'blue'}>
                        {prov.label}
                      </Badge>
                    </div>
                    <div className="text-xs text-[#A1A1AA]">
                      Captured {formatDateTime(snapshot.captured_at)}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Link to={`/snapshots/${snapshot.id}`}>
                      <Button variant="secondary" size="sm">
                        <Eye className="w-3.5 h-3.5" />
                        View
                      </Button>
                    </Link>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleUnsave(snapshot.id)}
                    >
                      <Trash2 className="w-3.5 h-3.5 text-neutral-300" />
                    </Button>
                  </div>
                </Card>
              );
            })}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
