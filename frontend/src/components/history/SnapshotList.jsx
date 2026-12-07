import React, { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bookmark, Eye, GitCompare, ArrowUpDown } from 'lucide-react';
import Badge from '../common/Badge';
import Button from '../common/Button';
import { formatDateTime } from '../../utils/dateUtils';
import { getProviderMeta } from '../../utils/formatUtils';
import { useAuth } from '../../context/AuthContext';
import { snapshotService } from '../../services/snapshotService';
import { useToast } from '../../context/ToastContext';

export default function SnapshotList({
  snapshots = [],
  compareSelection = [],
  onToggleCompare,
  onSnapshotSaved,
}) {
  const { user } = useAuth();
  const { addToast } = useToast();
  const [sortBy, setSortBy] = useState('newest');
  const [providerFilter, setProviderFilter] = useState('all');

  const sorted = useMemo(() => {
    let list = snapshots;
    if (providerFilter !== 'all') {
      list = list.filter((s) => s.provider === providerFilter);
    }
    return [...list].sort((a, b) => {
      if (sortBy === 'oldest') {
        return new Date(a.captured_at) - new Date(b.captured_at);
      }
      if (sortBy === 'provider') {
        return a.provider.localeCompare(b.provider);
      }
      if (sortBy === 'type') {
        return a.snapshot_type.localeCompare(b.snapshot_type);
      }
      return new Date(b.captured_at) - new Date(a.captured_at);
    });
  }, [snapshots, sortBy, providerFilter]);

  const handleSave = async (snapId) => {
    if (!user) {
      addToast('Sign in to save snapshots to your collection.', 'info');
      return;
    }
    try {
      const res = await snapshotService.toggleSaveSnapshot(snapId);
      addToast(res.saved ? 'Snapshot saved to your library.' : 'Removed from saved snapshots.', 'success');
      onSnapshotSaved?.(snapId, res.saved);
    } catch {
      addToast('Failed to update saved snapshot.', 'error');
    }
  };

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          {['all', 'wayback', 'arquivo', 'commoncrawl', 'webtrace'].map((prov) => (
            <button
              key={prov}
              type="button"
              onClick={() => setProviderFilter(prov)}
              className={`px-2.5 py-1 rounded-lg text-xs font-medium transition-colors ${
                providerFilter === prov
                  ? 'bg-[rgba(255,85,0,0.12)] text-white border border-[rgba(255,85,0,0.4)]'
                  : 'bg-[#121215] text-[#A1A1AA] border border-[#242429] hover:text-white'
              }`}
            >
              {prov === 'all' ? 'All Sources' : getProviderMeta(prov).short}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2 text-xs">
          <ArrowUpDown className="w-3.5 h-3.5 text-[#63636E]" />
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            aria-label="Sort snapshots"
            className="bg-[#121215] border border-[#242429] rounded-lg px-2.5 py-1 text-white focus:outline-none"
          >
            <option value="newest">Newest First</option>
            <option value="oldest">Oldest First</option>
            <option value="provider">By Provider</option>
            <option value="type">By Capture Type</option>
          </select>
        </div>
      </div>

      <div className="space-y-2.5">
        {sorted.map((snap) => {
          const meta = getProviderMeta(snap.provider);
          const isSelectedForCompare = compareSelection.some((c) => c.id === snap.id);
          const isWebTrace = snap.provider === 'webtrace';

          return (
            <div
              key={snap.id}
              className={`p-4 rounded-2xl border transition-all flex flex-col sm:flex-row sm:items-center justify-between gap-4 ${
                isSelectedForCompare
                  ? 'bg-white/10 border-[#FF5500]'
                  : 'bg-[#121215] border-[#242429] hover:border-[#242429]'
              }`}
            >
              <div className="space-y-1.5 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-sm font-semibold text-white">
                    {formatDateTime(snap.captured_at)}
                  </span>
                  <span
                    className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[11px] font-medium border ${meta.bg} ${meta.color}`}
                  >
                    <span className={`w-1.5 h-1.5 rounded-full ${meta.dot}`} />
                    {meta.label}
                  </span>
                  <Badge tone={isWebTrace ? 'purple' : 'neutral'}>
                    {snap.snapshot_type === 'historical_archive'
                      ? 'Historical Archive'
                      : snap.snapshot_type === 'current_live'
                      ? 'Current Live'
                      : 'WebTrace Capture'}
                  </Badge>
                  {snap.status_code && (
                    <Badge tone={snap.status_code < 400 ? 'emerald' : 'amber'}>
                      HTTP {snap.status_code}
                    </Badge>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-3 text-xs text-[#A1A1AA]">
                  <span>MIME: {snap.mime_type || 'text/html'}</span>
                  <span>•</span>
                  <span className="capitalize">
                    Availability: {(snap.availability_status || 'available').replace('_', ' ')}
                  </span>
                  {snap.failure_reason && (
                    <>
                      <span>•</span>
                      <span className="text-neutral-300">{snap.failure_reason}</span>
                    </>
                  )}
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2 shrink-0">
                <Link to={`/snapshots/${snap.id}`}>
                  <Button variant="secondary" size="sm">
                    <Eye className="w-3.5 h-3.5" />
                    View
                  </Button>
                </Link>

                {onToggleCompare && (
                  <Button
                    variant={isSelectedForCompare ? 'primary' : 'outline'}
                    size="sm"
                    onClick={() => onToggleCompare(snap)}
                  >
                    <GitCompare className="w-3.5 h-3.5" />
                    {isSelectedForCompare ? 'Selected' : 'Compare'}
                  </Button>
                )}

                {user && (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleSave(snap.id)}
                    title="Save snapshot"
                  >
                    <Bookmark
                      className={`w-3.5 h-3.5 ${snap.is_saved ? 'fill-white text-white' : ''}`}
                    />
                  </Button>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
