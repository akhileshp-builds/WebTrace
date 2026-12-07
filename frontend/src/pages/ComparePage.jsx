import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Bookmark,
  Columns,
  FileDiff,
  GitCompare,
  SlidersHorizontal,
  Sparkles,
} from 'lucide-react';
import { comparisonService } from '../services/comparisonService';
import { websiteService } from '../services/websiteService';
import { useToast } from '../context/ToastContext';
import { useAuth } from '../context/AuthContext';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import Badge from '../components/common/Badge';
import EmptyState from '../components/common/EmptyState';
import DragCompareSlider from '../components/comparison/DragCompareSlider';
import DiffReportPanel from '../components/comparison/DiffReportPanel';
import AiReportPanel from '../components/comparison/AiReportPanel';
import { formatDateTime } from '../utils/dateUtils';
import { getProviderMeta } from '../utils/formatUtils';

export default function ComparePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const { user } = useAuth();
  const { addToast } = useToast();

  const [websites, setWebsites] = useState([]);
  const [selectedWebsiteId, setSelectedWebsiteId] = useState('');
  const [availableSnapshots, setAvailableSnapshots] = useState([]);

  const [snapAId, setSnapAId] = useState(searchParams.get('a') || '');
  const [snapBId, setSnapBId] = useState(searchParams.get('b') || '');

  const [comparison, setComparison] = useState(null);
  const [mode, setMode] = useState('side_by_side');
  const [loading, setLoading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);

  useEffect(() => {
    websiteService
      .getWebsites()
      .then((data) => {
        const list = data.results || data || [];
        setWebsites(list);
        if (list.length > 0 && !selectedWebsiteId) {
          setSelectedWebsiteId(String(list[0].id));
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedWebsiteId) return;
    websiteService
      .getPages(selectedWebsiteId)
      .then(async (pagesData) => {
        const home = (pagesData.pages || []).find((p) => p.is_homepage) || pagesData.pages?.[0];
        if (home) {
          const hist = await websiteService.getPageHistory(home.id);
          setAvailableSnapshots(hist.snapshots || []);
        }
      })
      .catch(() => {});
  }, [selectedWebsiteId]);

  useEffect(() => {
    if (snapAId && snapBId) {
      runComparison(snapAId, snapBId);
    }
  }, []);

  const runComparison = async (idA = snapAId, idB = snapBId) => {
    if (!idA || !idB) {
      addToast('Please select two snapshots to compare.', 'info');
      return;
    }
    setLoading(true);
    try {
      const comp = await comparisonService.createComparison(idA, idB, mode, false);
      setComparison(comp);
      setSearchParams({ a: String(idA), b: String(idB) });
    } catch (err) {
      addToast(err.response?.data?.message || 'Could not create comparison.', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyze = async () => {
    if (!comparison) return;
    setAnalyzing(true);
    try {
      const updated = await comparisonService.analyzeComparison(comparison.id);
      setComparison(updated);
      addToast('AI evolution analysis generated.', 'success');
    } catch {
      addToast('Change analysis is temporarily unavailable. Your snapshots are still saved.', 'error');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleSave = async () => {
    if (!comparison) return;
    if (!user) {
      addToast('Sign in to save comparisons.', 'info');
      return;
    }
    try {
      const updated = await comparisonService.saveComparison(comparison.id, true);
      setComparison(updated);
      addToast('Comparison saved to your reports.', 'success');
    } catch {
      addToast('Could not save comparison.', 'error');
    }
  };

  const snapA = comparison?.snapshot_a_detail;
  const snapB = comparison?.snapshot_b_detail;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
            <GitCompare className="w-6 h-6 text-white" />
            Version Comparison Studio
          </h1>
          <p className="text-sm text-[#A1A1AA] mt-1">
            Compare historical archives, WebTrace captures, and live versions side-by-side.
          </p>
        </div>

        {comparison && (
          <div className="flex flex-wrap items-center gap-2">
            <Button variant="primary" size="sm" loading={analyzing} onClick={handleAnalyze}>
              <Sparkles className="w-4 h-4" />
              Generate Gemini AI Report
            </Button>
            <Button
              variant="secondary"
              size="sm"
              onClick={handleSave}
              disabled={comparison.is_saved}
            >
              <Bookmark className="w-4 h-4" />
              {comparison.is_saved ? 'Saved' : 'Save Comparison'}
            </Button>
          </div>
        )}
      </div>

      {/* Snapshot Selector Bar */}
      <Card className="p-4 grid md:grid-cols-4 gap-3 items-end">
        <div>
          <label className="block text-xs text-[#A1A1AA] mb-1">Website</label>
          <select
            value={selectedWebsiteId}
            onChange={(e) => setSelectedWebsiteId(e.target.value)}
            className="w-full bg-[#09090B] border border-[#242429] rounded-xl px-3 py-2 text-xs text-white focus:outline-none"
          >
            {websites.map((w) => (
              <option key={w.id} value={w.id}>
                {w.normalized_domain}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs text-[#A1A1AA] mb-1">Version A (Before)</label>
          <select
            value={snapAId}
            onChange={(e) => setSnapAId(e.target.value)}
            className="w-full bg-[#09090B] border border-[#242429] rounded-xl px-3 py-2 text-xs text-white focus:outline-none"
          >
            <option value="">Select snapshot A...</option>
            {availableSnapshots.map((s) => (
              <option key={s.id} value={s.id}>
                {formatDateTime(s.captured_at)} ({s.provider})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs text-[#A1A1AA] mb-1">Version B (After)</label>
          <select
            value={snapBId}
            onChange={(e) => setSnapBId(e.target.value)}
            className="w-full bg-[#09090B] border border-[#242429] rounded-xl px-3 py-2 text-xs text-white focus:outline-none"
          >
            <option value="">Select snapshot B...</option>
            {availableSnapshots.map((s) => (
              <option key={s.id} value={s.id}>
                {formatDateTime(s.captured_at)} ({s.provider})
              </option>
            ))}
          </select>
        </div>

        <Button loading={loading} onClick={() => runComparison(snapAId, snapBId)}>
          Compare Versions
        </Button>
      </Card>

      {!comparison ? (
        <EmptyState
          icon={GitCompare}
          title="Select two snapshots to compare"
          description="Pick any two historical or WebTrace snapshots above (or from a website's History tab) to inspect visual and structural differences."
        />
      ) : (
        <div className="space-y-6">
          {/* Mode Switcher */}
          <div className="flex flex-wrap items-center gap-2">
            {[
              { id: 'side_by_side', label: 'Side-by-Side', icon: Columns },
              { id: 'slider', label: 'Drag Slider', icon: SlidersHorizontal },
              { id: 'diff', label: 'Difference Report', icon: FileDiff },
            ].map((m) => {
              const Icon = m.icon;
              return (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => setMode(m.id)}
                  className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-medium border transition-colors ${
                    mode === m.id
                      ? 'bg-[rgba(255,85,0,0.12)] border-[rgba(255,85,0,0.4)] text-white'
                      : 'bg-[#121215] border-[#242429] text-[#A1A1AA] hover:text-white'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  {m.label}
                </button>
              );
            })}
          </div>

          {mode === 'side_by_side' && (
            <div className="grid lg:grid-cols-2 gap-4">
              {[
                { label: 'Version A (Before)', snap: snapA },
                { label: 'Version B (After)', snap: snapB },
              ].map(({ label, snap }) => {
                if (!snap) return null;
                const prov = getProviderMeta(snap.provider);
                const iframeSrc =
                  (snap.provider === 'webtrace' && snap.html_file_url) || snap.archived_url
                    ? `/api/snapshots/${snap.id}/replay/`
                    : null;
                return (
                  <Card key={snap.id} className="p-4 space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <div className="text-xs font-semibold text-white">{label}</div>
                        <div className="text-sm font-semibold text-white">
                          {formatDateTime(snap.captured_at)}
                        </div>
                      </div>
                      <Badge tone={snap.provider === 'webtrace' ? 'purple' : 'blue'}>
                        {prov.label}
                      </Badge>
                    </div>
                    <div className="text-xs text-[#A1A1AA] truncate">{snap.original_url}</div>

                    {snap.screenshot_url ? (
                      <div className="h-[480px] overflow-y-auto rounded-xl border border-[#242429] bg-[#09090B]">
                        <img
                          src={snap.screenshot_url}
                          alt={label}
                          className="w-full h-auto"
                        />
                      </div>
                    ) : iframeSrc ? (
                      <iframe
                        title={label}
                        sandbox=""
                        src={iframeSrc}
                        className="w-full h-[480px] bg-white rounded-xl border border-[#242429]"
                      />
                    ) : (
                      <div className="h-[480px] flex items-center justify-center rounded-xl border border-dashed border-[#242429] text-xs text-[#63636E]">
                        Metadata-only record (no visual replay available).
                      </div>
                    )}
                  </Card>
                );
              })}
            </div>
          )}

          {mode === 'slider' && <DragCompareSlider snapshotA={snapA} snapshotB={snapB} />}

          {mode === 'diff' && <DiffReportPanel diffResult={comparison.diff_result} />}

          {/* Always render AI report if generated */}
          <AiReportPanel report={comparison.generated_report} />
        </div>
      )}
    </div>
  );
}
