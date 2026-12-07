import React, { useEffect, useMemo, useState } from 'react';
import { useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import {
  Accessibility,
  Activity,
  BarChart3,
  Camera,
  Clock,
  Compass,
  Cpu,
  ExternalLink,
  FileText,
  Gauge,
  GitCompare,
  Globe,
  Heart,
  Lock,
  Network,
  RefreshCw,
  Search,
  Sparkles,
} from 'lucide-react';
import { useWebsiteHistory } from '../hooks/useWebsiteHistory';
import { useSnapshots } from '../hooks/useSnapshots';
import { analyticsService } from '../services/analyticsService';
import { comparisonService } from '../services/comparisonService';
import { intelligenceService } from '../services/intelligenceService';
import { websiteService } from '../services/websiteService';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { formatShortDate } from '../utils/dateUtils';

import Button from '../components/common/Button';
import Badge from '../components/common/Badge';
import Card from '../components/common/Card';
import Tabs from '../components/common/Tabs';
import { CardSkeleton } from '../components/common/Skeleton';
import EmptyState from '../components/common/EmptyState';
import ErrorState from '../components/common/ErrorState';
import ProviderStatusBar from '../components/history/ProviderStatusBar';
import InnerPageExplorer from '../components/history/InnerPageExplorer';
import TimelineBar from '../components/history/TimelineBar';
import InteractiveCalendar from '../components/calendar/InteractiveCalendar';
import SnapshotList from '../components/history/SnapshotList';
import EvolutionCharts from '../components/dashboard/EvolutionCharts';
import MonitoringModal from '../components/monitoring/MonitoringModal';
import ScoreCard from '../components/intelligence/ScoreCard';
import PerformancePanel from '../components/intelligence/PerformancePanel';
import SEOPanel from '../components/intelligence/SEOPanel';
import SecurityPanel from '../components/intelligence/SecurityPanel';
import TechnologyPanel from '../components/intelligence/TechnologyPanel';
import AccessibilityPanel from '../components/intelligence/AccessibilityPanel';
import CrawlerMobilePanel from '../components/intelligence/CrawlerMobilePanel';
import AIIntelligencePanel from '../components/intelligence/AIIntelligencePanel';

export default function SiteExplorer() {
  const { websiteId } = useParams();
  const [searchParams] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { addToast } = useToast();

  const {
    website,
    setWebsite,
    pages,
    selectedPage,
    snapshots,
    setSnapshots,
    providerStatuses,
    externalLinks,
    liveInfo,
    loading,
    discovering,
    error,
    loadWebsite,
    hydrateFromSearchResult,
    selectPage,
    runDiscovery,
  } = useWebsiteHistory();

  const { capturing, captureNow } = useSnapshots();

  const [activeTab, setActiveTab] = useState('overview');
  const [selectedYear, setSelectedYear] = useState(null);
  const [selectedDate, setSelectedDate] = useState(null);
  const [compareSelection, setCompareSelection] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [changelogs, setChangelogs] = useState([]);
  const [monitorModalOpen, setMonitorModalOpen] = useState(false);

  const [intelSummary, setIntelSummary] = useState(null);
  const [perfReport, setPerfReport] = useState(null);
  const [seoReport, setSeoReport] = useState(null);
  const [secReport, setSecReport] = useState(null);
  const [techProfile, setTechProfile] = useState(null);
  const [accReport, setAccReport] = useState(null);
  const [crawlJob, setCrawlJob] = useState(null);
  const [mobileReport, setMobileReport] = useState(null);
  const [aiIntelReport, setAiIntelReport] = useState(null);

  const [busyAudit, setBusyAudit] = useState({});
  const setAuditBusy = (key, val) => setBusyAudit((prev) => ({ ...prev, [key]: val }));

  const initialPageId = searchParams.get('page');

  useEffect(() => {
    const preloaded = location.state?.initialSearchResult;
    if (preloaded?.website && String(preloaded.website.id) === String(websiteId)) {
      hydrateFromSearchResult(preloaded);
      return;
    }
    if (websiteId) {
      loadWebsite(websiteId, initialPageId);
    }
  }, [websiteId, initialPageId, loadWebsite, hydrateFromSearchResult]);

  useEffect(() => {
    if (!websiteId) return;
    intelligenceService.getSummary(websiteId).then(setIntelSummary).catch(() => {});
    if (activeTab === 'overview') {
      analyticsService
        .getWebsiteAnalytics(websiteId, selectedPage?.id)
        .then(setAnalytics)
        .catch(() => {});
    }
    if (activeTab === 'performance' && !perfReport) {
      intelligenceService.getLatestPerformance(websiteId, selectedPage?.id).then((d) => d.report && setPerfReport(d.report)).catch(() => {});
    }
    if (activeTab === 'seo' && !seoReport) {
      intelligenceService.getLatestSEO(websiteId, selectedPage?.id).then((d) => d.report && setSeoReport(d.report)).catch(() => {});
    }
    if (activeTab === 'security' && !secReport) {
      intelligenceService.getLatestSecurity(websiteId).then((d) => d.report && setSecReport(d.report)).catch(() => {});
    }
    if (activeTab === 'technology' && !techProfile) {
      intelligenceService.getLatestTechnology(websiteId).then((d) => d.profile && setTechProfile(d.profile)).catch(() => {});
    }
    if (activeTab === 'accessibility' && !accReport) {
      intelligenceService.getLatestAccessibility(websiteId, selectedPage?.id).then((d) => d.report && setAccReport(d.report)).catch(() => {});
    }
    if (activeTab === 'crawler' && !crawlJob) {
      intelligenceService.getLatestCrawl(websiteId).then((d) => d.job && setCrawlJob(d.job)).catch(() => {});
      intelligenceService.getLatestMobile(websiteId).then((d) => d.report && setMobileReport(d.report)).catch(() => {});
    }
    if (activeTab === 'reports') {
      comparisonService
        .getChangeLogs({ website_id: websiteId })
        .then((d) => setChangelogs(d.results || d || []))
        .catch(() => {});
    }
  }, [activeTab, websiteId, selectedPage?.id]);

  // Pre-populate provider statuses if coming straight from HeroSearchBar
  const initState = location.state?.initialSearchResult;
  const effectiveProviderStatuses =
    Object.keys(providerStatuses).length > 0
      ? providerStatuses
      : initState?.provider_statuses || {};
  const effectiveLiveInfo = liveInfo || initState?.live_info;

  const filteredSnapshots = useMemo(() => {
    return snapshots.filter((s) => {
      if (selectedYear && !s.capture_date?.startsWith(String(selectedYear))) return false;
      if (selectedDate && s.capture_date !== selectedDate) return false;
      return true;
    });
  }, [snapshots, selectedYear, selectedDate]);

  const handleCaptureNow = async () => {
    if (!selectedPage) return;
    try {
      const snap = await captureNow(selectedPage.id, 'webtrace_capture');
      setSnapshots((prev) => [snap, ...prev]);
      if (snap.capture_status === 'success') {
        addToast('Full-page WebTrace snapshot captured and saved.', 'success');
      } else {
        addToast(snap.failure_reason || 'Partial capture saved.', 'info');
      }
    } catch {
      addToast("We couldn't capture this page. It may block automated browsing.", 'error');
    }
  };

  const handleDiscover = async () => {
    try {
      const res = await runDiscovery();
      addToast(`Discovered ${res?.created_count || 0} new inner-page routes.`, 'success');
    } catch {
      addToast('Inner-page discovery encountered an issue.', 'error');
    }
  };

  const handleToggleFavorite = async () => {
    if (!user) {
      addToast('Sign in to favorite websites.', 'info');
      return;
    }
    try {
      const res = await websiteService.toggleFavorite(website.id);
      setWebsite((prev) => ({ ...prev, is_favorite: res.favorited }));
      addToast(res.favorited ? 'Added to favorites.' : 'Removed from favorites.', 'success');
    } catch {
      addToast('Could not update favorite status.', 'error');
    }
  };

  const handleToggleCompare = (snap) => {
    setCompareSelection((prev) => {
      const exists = prev.some((s) => s.id === snap.id);
      if (exists) return prev.filter((s) => s.id !== snap.id);
      if (prev.length >= 2) return [prev[1], snap];
      return [...prev, snap];
    });
  };

  const handleLaunchCompare = () => {
    if (compareSelection.length === 2) {
      navigate(`/compare?a=${compareSelection[0].id}&b=${compareSelection[1].id}`);
    }
  };

  if (error) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-12">
        <ErrorState message={error} onRetry={() => loadWebsite(websiteId, initialPageId)} />
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      {/* Website Overview Header */}
      {!website ? (
        <CardSkeleton />
      ) : (
        <Card className="p-6 space-y-5">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="flex items-start gap-4">
              <div className="w-12 h-12 rounded-2xl bg-[#0E0E11] border border-[#242429] flex items-center justify-center overflow-hidden shrink-0">
                {website.favicon_url ? (
                  <img
                    src={website.favicon_url}
                    alt=""
                    className="w-7 h-7 object-contain"
                    onError={(e) => {
                      e.currentTarget.style.display = 'none';
                    }}
                  />
                ) : (
                  <Globe className="w-6 h-6 text-white" />
                )}
              </div>
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2.5">
                  <h1 className="text-xl sm:text-2xl font-bold text-white truncate">
                    {website.normalized_domain}
                  </h1>
                  {website.live_status_code && (
                    <Badge tone={website.live_status_code < 400 ? 'emerald' : 'amber'}>
                      Live HTTP {website.live_status_code}
                    </Badge>
                  )}
                  {effectiveLiveInfo && !effectiveLiveInfo.reachable && (
                    <Badge tone="rose">Live Check Unreachable</Badge>
                  )}
                </div>
                <p className="text-sm text-[#A1A1AA] truncate mt-0.5">
                  {website.title || website.original_url}
                </p>
                {selectedPage && (
                  <div className="flex items-center gap-2 mt-2 text-xs">
                    <span className="text-[#63636E]">Viewing Path:</span>
                    <span className="px-2 py-0.5 rounded-md bg-white/10 border border-[rgba(255,85,0,0.3)] text-white font-mono">
                      {selectedPage.path}
                    </span>
                  </div>
                )}
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant="primary"
                size="sm"
                loading={capturing}
                onClick={handleCaptureNow}
              >
                <Camera className="w-4 h-4" />
                Capture Now
              </Button>
              <a
                href={selectedPage?.normalized_url || website.original_url}
                target="_blank"
                rel="noreferrer"
              >
                <Button variant="secondary" size="sm">
                  <ExternalLink className="w-3.5 h-3.5" />
                  View Live Website
                </Button>
              </a>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setMonitorModalOpen(true)}
              >
                <Activity className="w-3.5 h-3.5" />
                Start Monitoring
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={handleToggleFavorite}
                title="Favorite website"
              >
                <Heart
                  className={`w-4 h-4 ${
                    website.is_favorite ? 'fill-white text-neutral-300' : ''
                  }`}
                />
              </Button>
            </div>
          </div>

          {/* Metrics Strip — Clearly separating Historical Archive vs WebTrace data */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 pt-4 border-t border-[#242429]">
            <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
              <div className="text-[11px] text-[#63636E]">External Archives</div>
              <div className="text-lg font-semibold text-white">
                {website.historical_snapshots || 0}
              </div>
            </div>
            <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
              <div className="text-[11px] text-[#63636E]">WebTrace Captures</div>
              <div className="text-lg font-semibold text-white">
                {website.webtrace_captures || 0}
              </div>
            </div>
            <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
              <div className="text-[11px] text-[#63636E]">Discovered Pages</div>
              <div className="text-lg font-semibold text-white">{pages.length}</div>
            </div>
            <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
              <div className="text-[11px] text-[#63636E]">Archive Providers</div>
              <div className="text-lg font-semibold text-white">{website.provider_count || 0}</div>
            </div>
            <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
              <div className="text-[11px] text-[#63636E]">First Known Capture</div>
              <div className="text-sm font-medium text-white mt-1">
                {formatShortDate(website.first_capture)}
              </div>
            </div>
            <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
              <div className="text-[11px] text-[#63636E]">Latest Capture</div>
              <div className="text-sm font-medium text-white mt-1">
                {formatShortDate(website.latest_capture)}
              </div>
            </div>
          </div>
        </Card>
      )}

      <ProviderStatusBar
        providerStatuses={effectiveProviderStatuses}
        externalLinks={externalLinks}
      />

      {/* Dashboard Tabs */}
      <Tabs
        activeTab={activeTab}
        onChange={setActiveTab}
        tabs={[
          { id: 'overview', label: 'Overview', icon: BarChart3 },
          { id: 'history', label: 'History', icon: Clock, count: snapshots.length },
          { id: 'pages', label: 'Inner Pages', icon: Compass, count: pages.length },
          { id: 'performance', label: 'Performance', icon: Gauge },
          { id: 'seo', label: 'SEO & GEO', icon: Search },
          { id: 'security', label: 'Security', icon: Lock },
          { id: 'technology', label: 'Tech Stack', icon: Cpu },
          { id: 'accessibility', label: 'Accessibility', icon: Accessibility },
          { id: 'crawler', label: 'Crawler & Mobile', icon: Network },
          { id: 'ai', label: 'AI Insights', icon: Sparkles },
          { id: 'compare', label: 'Compare', icon: GitCompare },
          { id: 'monitoring', label: 'Monitoring', icon: Activity },
          { id: 'reports', label: 'ChangeLogs', icon: FileText },
        ]}
      />

      {/* Sticky Compare Bar */}
      {compareSelection.length > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 rounded-2xl bg-neutral-900 border border-[rgba(255,85,0,0.4)]">
          <div className="text-xs text-neutral-200">
            <strong>{compareSelection.length}/2 snapshots</strong> selected for comparison
            {compareSelection.length === 1 && ' — select one more snapshot to compare.'}
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setCompareSelection([])}
            >
              Clear
            </Button>
            <Button
              variant="primary"
              size="sm"
              disabled={compareSelection.length !== 2}
              onClick={handleLaunchCompare}
            >
              <GitCompare className="w-3.5 h-3.5" />
              Compare Selected
            </Button>
          </div>
        </div>
      )}

      {/* Tab Content */}
      {activeTab === 'history' && (
        <div className="space-y-6">
          <TimelineBar
            snapshots={snapshots}
            selectedYear={selectedYear}
            onSelectYear={(y) => {
              setSelectedYear(y);
              setSelectedDate(null);
            }}
          />

          <div className="grid lg:grid-cols-12 gap-6 items-start">
            <div className="lg:col-span-5 space-y-4">
              <InteractiveCalendar
                snapshots={snapshots}
                selectedDate={selectedDate}
                onSelectDate={setSelectedDate}
                selectedYear={selectedYear}
              />
              {selectedPage && (
                <Button
                  variant="secondary"
                  size="sm"
                  className="w-full"
                  loading={loading}
                  onClick={() => selectPage(selectedPage, { refresh: true })}
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                  Refresh External Archives for {selectedPage.path}
                </Button>
              )}
            </div>

            <div className="lg:col-span-7">
              {loading ? (
                <div className="space-y-3">
                  <CardSkeleton />
                  <CardSkeleton />
                </div>
              ) : filteredSnapshots.length === 0 ? (
                <EmptyState
                  title="No historical snapshots found for this page yet."
                  description="This page may not have been archived externally yet, or no captures match your selected date filter."
                  actions={
                    <>
                      <Button
                        variant="primary"
                        size="sm"
                        loading={capturing}
                        onClick={handleCaptureNow}
                      >
                        Capture This Page Now
                      </Button>
                      <Button
                        variant="secondary"
                        size="sm"
                        onClick={() => setMonitorModalOpen(true)}
                      >
                        Start Over-Time Tracking
                      </Button>
                      {selectedPage && (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => selectPage(selectedPage, { refresh: true })}
                        >
                          Search Archive Providers
                        </Button>
                      )}
                    </>
                  }
                />
              ) : (
                <SnapshotList
                  snapshots={filteredSnapshots}
                  compareSelection={compareSelection}
                  onToggleCompare={handleToggleCompare}
                />
              )}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'pages' && (
        <InnerPageExplorer
          pages={pages}
          selectedPage={selectedPage}
          discovering={discovering}
          onDiscover={handleDiscover}
          onSelectPage={(page) => {
            setSelectedYear(null);
            setSelectedDate(null);
            selectPage(page);
            setActiveTab('history');
          }}
        />
      )}

      {activeTab === 'overview' && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
            <ScoreCard
              title="Performance"
              score={intelSummary?.scores?.performance}
              source="PageSpeed / Lighthouse"
              onClick={() => setActiveTab('performance')}
            />
            <ScoreCard
              title="SEO"
              score={intelSummary?.scores?.seo}
              source="On-Page & Technical"
              onClick={() => setActiveTab('seo')}
            />
            <ScoreCard
              title="GEO / AEO"
              score={intelSummary?.scores?.geo_aeo}
              source="AI Search Readiness"
              onClick={() => setActiveTab('seo')}
            />
            <ScoreCard
              title="Accessibility"
              score={intelSummary?.scores?.accessibility}
              source="DOM WCAG Checks"
              onClick={() => setActiveTab('accessibility')}
            />
            <ScoreCard
              title="Security"
              score={intelSummary?.scores?.security}
              source="Headers, TLS & DNS"
              onClick={() => setActiveTab('security')}
            />
          </div>
          <EvolutionCharts analytics={analytics} />
        </div>
      )}

      {activeTab === 'performance' && (
        <PerformancePanel
          report={perfReport}
          loading={!!busyAudit.perf}
          onRun={async () => {
            setAuditBusy('perf', true);
            try {
              const r = await intelligenceService.analyzePerformance({ website_id: website.id, page_id: selectedPage?.id });
              setPerfReport(r);
              intelligenceService.getSummary(website.id).then(setIntelSummary).catch(() => {});
              addToast('Performance audit complete.', 'success');
            } catch {
              addToast('Performance audit failed.', 'error');
            } finally {
              setAuditBusy('perf', false);
            }
          }}
        />
      )}

      {activeTab === 'seo' && (
        <SEOPanel
          report={seoReport}
          loading={!!busyAudit.seo}
          onRun={async () => {
            setAuditBusy('seo', true);
            try {
              const r = await intelligenceService.analyzeSEO({ website_id: website.id, page_id: selectedPage?.id });
              setSeoReport(r);
              intelligenceService.getSummary(website.id).then(setIntelSummary).catch(() => {});
              addToast('SEO & GEO audit complete.', 'success');
            } catch {
              addToast('SEO audit failed.', 'error');
            } finally {
              setAuditBusy('seo', false);
            }
          }}
        />
      )}

      {activeTab === 'security' && (
        <SecurityPanel
          report={secReport}
          loading={!!busyAudit.sec}
          onRun={async () => {
            setAuditBusy('sec', true);
            try {
              const r = await intelligenceService.analyzeSecurity({ website_id: website.id });
              setSecReport(r);
              intelligenceService.getSummary(website.id).then(setIntelSummary).catch(() => {});
              addToast('Security configuration scan complete.', 'success');
            } catch {
              addToast('Security scan failed.', 'error');
            } finally {
              setAuditBusy('sec', false);
            }
          }}
        />
      )}

      {activeTab === 'technology' && (
        <TechnologyPanel
          profile={techProfile}
          loading={!!busyAudit.tech}
          onRun={async () => {
            setAuditBusy('tech', true);
            try {
              const p = await intelligenceService.detectTechnology({ website_id: website.id });
              setTechProfile(p);
              addToast('Technology & DNS detection complete.', 'success');
            } catch {
              addToast('Technology detection failed.', 'error');
            } finally {
              setAuditBusy('tech', false);
            }
          }}
        />
      )}

      {activeTab === 'accessibility' && (
        <AccessibilityPanel
          report={accReport}
          loading={!!busyAudit.acc}
          onRun={async () => {
            setAuditBusy('acc', true);
            try {
              const r = await intelligenceService.analyzeAccessibility({ website_id: website.id, page_id: selectedPage?.id });
              setAccReport(r);
              intelligenceService.getSummary(website.id).then(setIntelSummary).catch(() => {});
              addToast('Accessibility scan complete.', 'success');
            } catch {
              addToast('Accessibility scan failed.', 'error');
            } finally {
              setAuditBusy('acc', false);
            }
          }}
        />
      )}

      {activeTab === 'crawler' && (
        <CrawlerMobilePanel
          crawlJob={crawlJob}
          mobileReport={mobileReport}
          crawling={!!busyAudit.crawl}
          checkingMobile={!!busyAudit.mobile}
          onStartCrawl={async () => {
            setAuditBusy('crawl', true);
            try {
              const j = await intelligenceService.startCrawl({ website_id: website.id, max_pages: 12 });
              setCrawlJob(j);
              addToast(`Crawled ${j.pages_crawled} pages.`, 'success');
            } catch {
              addToast('Site crawl failed.', 'error');
            } finally {
              setAuditBusy('crawl', false);
            }
          }}
          onCheckMobile={async () => {
            setAuditBusy('mobile', true);
            try {
              const m = await intelligenceService.analyzeMobile({ website_id: website.id });
              setMobileReport(m);
              addToast('Mobile responsiveness check complete.', 'success');
            } catch {
              addToast('Mobile check failed.', 'error');
            } finally {
              setAuditBusy('mobile', false);
            }
          }}
        />
      )}

      {activeTab === 'ai' && (
        <AIIntelligencePanel
          aiReport={aiIntelReport}
          generating={!!busyAudit.ai}
          onGenerate={async () => {
            setAuditBusy('ai', true);
            try {
              const r = await intelligenceService.generateAIReport(website.id);
              setAiIntelReport(r);
              addToast('AI Website Intelligence report generated.', 'success');
            } catch {
              addToast('AI intelligence generation failed.', 'error');
            } finally {
              setAuditBusy('ai', false);
            }
          }}
          onExport={async (fmt) => {
            try {
              await intelligenceService.exportReport(website.id, fmt, website.normalized_domain);
              addToast(`Exported ${fmt.toUpperCase()} report.`, 'success');
            } catch {
              addToast('Report export failed.', 'error');
            }
          }}
        />
      )}

      {activeTab === 'compare' && (
        <Card className="p-6 space-y-4">
          <h3 className="text-base font-semibold text-white">Compare Versions</h3>
          <p className="text-sm text-[#A1A1AA]">
            Select two snapshots from the History tab to compare them side-by-side, with an
            interactive drag slider, or with Gemini AI change analysis.
          </p>
          <div className="flex gap-2">
            <Button onClick={() => navigate('/compare')}>Open Full Comparison Studio</Button>
            <Button variant="secondary" onClick={() => setActiveTab('history')}>
              Pick Snapshots in History
            </Button>
          </div>
        </Card>
      )}

      {activeTab === 'monitoring' && (
        <Card className="p-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div>
            <h3 className="text-base font-semibold text-white">
              Continuous Website Monitoring
            </h3>
            <p className="text-sm text-[#A1A1AA] mt-1">
              Track {selectedPage?.normalized_url || website?.original_url} automatically with
              Celery & Redis workers.
            </p>
          </div>
          <div className="flex gap-2">
            <Button onClick={() => setMonitorModalOpen(true)}>Configure Monitor</Button>
            <Button variant="secondary" onClick={() => navigate('/monitoring')}>
              Monitoring Dashboard
            </Button>
          </div>
        </Card>
      )}

      {activeTab === 'reports' && (
        <div className="space-y-3">
          {changelogs.length === 0 ? (
            <EmptyState
              title="No change reports recorded yet"
              description="Detected changes from automated monitoring or comparisons will appear here."
            />
          ) : (
            changelogs.map((cl) => (
              <Card key={cl.id} className="p-5 space-y-2">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Badge tone="purple">{cl.change_type}</Badge>
                    <span className="text-xs font-mono text-[#E4E4E7]">{cl.path}</span>
                  </div>
                  <span className="text-xs text-[#63636E]">
                    {formatShortDate(cl.detected_at)}
                  </span>
                </div>
                <p className="text-sm text-white">{cl.change_summary}</p>
              </Card>
            ))
          )}
        </div>
      )}

      <MonitoringModal
        open={monitorModalOpen}
        onClose={() => setMonitorModalOpen(false)}
        page={selectedPage}
      />
    </div>
  );
}
