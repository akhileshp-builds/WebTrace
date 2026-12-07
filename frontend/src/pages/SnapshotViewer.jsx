import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowLeft,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  GitCompare,
  Monitor,
  Smartphone,
  Tablet,
  FileCode2,
} from 'lucide-react';
import { snapshotService } from '../services/snapshotService';
import { archiveService } from '../services/archiveService';
import Button from '../components/common/Button';
import Badge from '../components/common/Badge';
import Card from '../components/common/Card';
import { CardSkeleton } from '../components/common/Skeleton';
import ErrorState from '../components/common/ErrorState';
import { formatDateTime } from '../utils/dateUtils';
import { getProviderMeta } from '../utils/formatUtils';
import SandboxedIframePreview from '../components/history/SandboxedIframePreview';

const VIEWPORTS = {
  desktop: { label: 'Desktop', width: '100%', icon: Monitor },
  tablet: { label: 'Tablet', width: '768px', icon: Tablet },
  mobile: { label: 'Mobile', width: '390px', icon: Smartphone },
};

export default function SnapshotViewer() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [snapshot, setSnapshot] = useState(null);
  const [viewport, setViewport] = useState('desktop');
  const [viewMode, setViewMode] = useState('visual');
  const [warcPreview, setWarcPreview] = useState(null);
  const [loadingWarc, setLoadingWarc] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    setWarcPreview(null);
    snapshotService
      .getSnapshotViewer(id)
      .then(setSnapshot)
      .catch((err) => setError(err.response?.data?.message || 'Could not load snapshot.'))
      .finally(() => setLoading(false));
  }, [id]);

  const handleLoadWarcPreview = async () => {
    setLoadingWarc(true);
    try {
      const res = await archiveService.getCommonCrawlPreview(snapshot.id);
      setWarcPreview(res.html_preview);
    } catch (err) {
      setWarcPreview(`<!-- Failed to fetch WARC preview: ${err.response?.data?.detail || err.message} -->`);
    } finally {
      setLoadingWarc(false);
    }
  };

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
        <CardSkeleton />
      </div>
    );
  }

  if (error || !snapshot) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
        <ErrorState message={error || 'Snapshot not found.'} />
      </div>
    );
  }

  const prov = getProviderMeta(snapshot.provider);
  const isWebTrace = snapshot.provider === 'webtrace';
  const isCommonCrawl = snapshot.provider === 'commoncrawl';
  const iframeSrc =
    (isWebTrace && snapshot.html_file_url) ||
    (!isCommonCrawl && snapshot.archived_url)
      ? `/api/snapshots/${snapshot.id}/replay/`
      : null;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-5">
      {/* Top Bar */}
      <Card className="p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="space-y-1 min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <Link
              to={`/explore/${snapshot.website}?page=${snapshot.tracked_path}`}
              className="inline-flex items-center gap-1 text-xs text-[#A1A1AA] hover:text-white mr-2"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              Back to History
            </Link>
            <Badge tone={isWebTrace ? 'purple' : 'blue'}>
              {isWebTrace ? 'WebTrace Capture' : 'Historical Archive'}
            </Badge>
            <span className={`text-xs font-medium ${prov.color}`}>{prov.label}</span>
            {snapshot.status_code && (
              <Badge tone={snapshot.status_code < 400 ? 'emerald' : 'amber'}>
                HTTP {snapshot.status_code}
              </Badge>
            )}
          </div>
          <div className="text-sm font-semibold text-white truncate">
            {snapshot.original_url}
          </div>
          <div className="text-xs text-[#A1A1AA]">
            Captured: <span className="text-white">{formatDateTime(snapshot.captured_at)}</span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {/* Responsive Viewport Switcher */}
          <div className="flex items-center bg-[#09090B] border border-[#242429] rounded-xl p-1">
            {Object.entries(VIEWPORTS).map(([key, cfg]) => {
              const Icon = cfg.icon;
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => setViewport(key)}
                  title={cfg.label}
                  className={`p-1.5 rounded-lg transition-colors ${
                    viewport === key
                      ? 'bg-[rgba(255,85,0,0.18)] text-white'
                      : 'text-[#A1A1AA] hover:text-white'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                </button>
              );
            })}
          </div>

          <Button
            variant="secondary"
            size="sm"
            disabled={!snapshot.previous_snapshot_id}
            onClick={() => navigate(`/snapshots/${snapshot.previous_snapshot_id}`)}
          >
            <ChevronLeft className="w-4 h-4" />
            Prev
          </Button>
          <Button
            variant="secondary"
            size="sm"
            disabled={!snapshot.next_snapshot_id}
            onClick={() => navigate(`/snapshots/${snapshot.next_snapshot_id}`)}
          >
            Next
            <ChevronRight className="w-4 h-4" />
          </Button>

          <Button
            variant="outline"
            size="sm"
            onClick={() => navigate(`/compare?a=${snapshot.id}`)}
          >
            <GitCompare className="w-3.5 h-3.5" />
            Compare
          </Button>

          {snapshot.archived_url && (
            <a href={snapshot.archived_url} target="_blank" rel="noreferrer">
              <Button variant="primary" size="sm">
                <ExternalLink className="w-3.5 h-3.5" />
                Open Original
              </Button>
            </a>
          )}
        </div>
      </Card>

      {/* Main Viewer Surface */}
      {isCommonCrawl ? (
        <Card className="p-6 space-y-4">
          <div className="flex items-start gap-3 p-4 rounded-xl bg-neutral-900 border border-neutral-700 text-xs text-neutral-300">
            <AlertTriangle className="w-4 h-4 text-neutral-300 shrink-0 mt-0.5" />
            <div>
              <strong>Common Crawl Raw WARC Record:</strong> Common Crawl stores raw WARC archive
              segments rather than a directly replayable web proxy. You can inspect its crawl
              metadata below or fetch the raw WARC HTML snippet.
            </div>
          </div>

          <pre className="p-4 rounded-xl bg-[#09090B] border border-[#242429] text-xs text-[#E4E4E7] overflow-x-auto">
            {JSON.stringify(snapshot.page_metadata, null, 2)}
          </pre>

          <Button variant="secondary" size="sm" loading={loadingWarc} onClick={handleLoadWarcPreview}>
            <FileCode2 className="w-4 h-4" />
            Fetch Raw WARC HTML Preview
          </Button>

          {warcPreview && (
            <iframe
              title="Common Crawl WARC Preview"
              sandbox=""
              srcDoc={warcPreview}
              className="w-full h-[540px] bg-white rounded-xl border border-[#242429]"
            />
          )}
        </Card>
      ) : (
        <div className="space-y-4">
          {snapshot.screenshot_url && (
            <Card className="p-4 space-y-3">
              <div className="text-xs font-medium text-[#A1A1AA]">
                Captured Full-Page Screenshot
              </div>
              <div className="flex justify-center bg-[#09090B] rounded-xl p-4 border border-[#242429] overflow-auto max-h-[640px]">
                <img
                  src={snapshot.screenshot_url}
                  alt={`Screenshot of ${snapshot.original_url}`}
                  style={{ width: VIEWPORTS[viewport].width, maxWidth: '100%' }}
                  className="rounded-lg shadow-2xl border border-[#242429]"
                />
              </div>
            </Card>
          )}

          {iframeSrc && (
            <Card className="p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-medium text-[#A1A1AA]">
                    Sandboxed Snapshot Preview ({VIEWPORTS[viewport].label})
                  </span>
                  <div className="flex items-center bg-[#09090B] border border-[#242429] rounded-lg p-0.5 text-[11px]">
                    <button
                      type="button"
                      onClick={() => setViewMode('visual')}
                      className={`px-2.5 py-1 rounded-md font-medium ${
                        viewMode === 'visual' ? 'bg-[#FF5500] text-white' : 'text-[#A1A1AA] hover:text-white'
                      }`}
                    >
                      Visual Replay
                    </button>
                    <button
                      type="button"
                      onClick={() => setViewMode('text')}
                      className={`px-2.5 py-1 rounded-md font-medium ${
                        viewMode === 'text' ? 'bg-[#FF5500] text-white' : 'text-[#A1A1AA] hover:text-white'
                      }`}
                    >
                      Fast Text &amp; Metadata
                    </button>
                  </div>
                </div>
                <span className="text-[11px] text-[#63636E]">
                  Served via WebTrace sanitized replay proxy • Scripts &amp; redirects disabled
                </span>
              </div>
              {viewMode === 'visual' ? (
                <div className="flex justify-center bg-[#09090B] rounded-xl p-3 border border-[#242429] overflow-x-auto">
                  <SandboxedIframePreview
                    src={iframeSrc}
                    viewportWidth={VIEWPORTS[viewport].width}
                    originalArchiveUrl={snapshot.archived_url || iframeSrc}
                  />
                </div>
              ) : (
                <div className="bg-[#09090B] rounded-xl p-4 border border-[#242429] max-h-[620px] overflow-y-auto space-y-4 text-xs">
                  <div>
                    <div className="text-[#63636E] mb-1">Extracted Text</div>
                    <pre className="whitespace-pre-wrap font-sans text-[#E4E4E7] leading-relaxed">
                      {snapshot.extracted_text || 'No extracted text cached yet. Open Visual Replay once to extract and cache this snapshot.'}
                    </pre>
                  </div>
                  <div>
                    <div className="text-[#63636E] mb-1">Page Metadata</div>
                    <pre className="p-3 rounded-lg bg-[#121215] border border-[#242429] text-[#A1A1AA] overflow-x-auto">
                      {JSON.stringify(snapshot.page_metadata, null, 2)}
                    </pre>
                  </div>
                </div>
              )}
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
