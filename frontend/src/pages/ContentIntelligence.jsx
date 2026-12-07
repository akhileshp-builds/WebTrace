import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  BarChart3,
  CheckSquare,
  Copy,
  Download,
  FileSearch,
  History,
  KeyRound,
  Play,
  ShieldAlert,
  Sparkles,
} from 'lucide-react';
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts';
import { contentService } from '../services/contentService';
import { websiteService } from '../services/websiteService';
import { useToast } from '../context/ToastContext';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import Tabs from '../components/common/Tabs';
import EmptyState from '../components/common/EmptyState';
import ContentOverviewCards from '../components/content/ContentOverviewCards';
import OriginalityScoreCard from '../components/content/OriginalityScoreCard';
import DuplicateContentTable from '../components/content/DuplicateContentTable';
import SimilarityComparison from '../components/content/SimilarityComparison';
import PlagiarismMatchCard from '../components/content/PlagiarismMatchCard';
import KeywordAnalysisTable from '../components/content/KeywordAnalysisTable';
import KeywordDistributionChart from '../components/content/KeywordDistributionChart';
import CannibalizationTable from '../components/content/CannibalizationTable';
import ContentQualityChecklist from '../components/content/ContentQualityChecklist';
import ContentChangeTimeline from '../components/content/ContentChangeTimeline';
import AIContentRecommendations from '../components/content/AIContentRecommendations';

const SUBSECTIONS = [
  { id: 'overview', label: 'Content Overview', icon: BarChart3 },
  { id: 'duplicates', label: 'Internal Duplicate Checker', icon: Copy },
  { id: 'plagiarism', label: 'External Plagiarism Checker', icon: ShieldAlert },
  { id: 'keywords', label: 'Keyword Intelligence', icon: KeyRound },
  { id: 'quality', label: 'Content Quality Audit', icon: CheckSquare },
  { id: 'evolution', label: 'Content Evolution', icon: History },
  { id: 'ai', label: 'AI Recommendations', icon: Sparkles },
];

export default function ContentIntelligence({ initialSection = 'overview' }) {
  const { addToast } = useToast();

  const [websites, setWebsites] = useState([]);
  const [selectedWebsiteId, setSelectedWebsiteId] = useState('');
  const [pages, setPages] = useState([]);
  const [analysisType, setAnalysisType] = useState('full_site');
  const [selectedPageIds, setSelectedPageIds] = useState([]);
  const [urlInput, setUrlInput] = useState('');

  const [activeTab, setActiveTab] = useState(initialSection);
  const [running, setRunning] = useState(false);
  const [aiLoading, setAiLoading] = useState(false);
  const [analysis, setAnalysis] = useState(null);

  const [duplicates, setDuplicates] = useState([]);
  const [dupFilter, setDupFilter] = useState('all');
  const [inspectingDup, setInspectingDup] = useState(null);
  const [plagiarism, setPlagiarism] = useState([]);
  const [keywords, setKeywords] = useState([]);
  const [cannibalization, setCannibalization] = useState([]);
  const [quality, setQuality] = useState([]);
  const [evolution, setEvolution] = useState([]);

  useEffect(() => {
    setActiveTab(initialSection);
  }, [initialSection]);

  useEffect(() => {
    websiteService
      .getWebsites()
      .then((d) => {
        const list = d.results || d || [];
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
      .then((d) => setPages(d.pages || []))
      .catch(() => {});

    contentService
      .listAnalyses(selectedWebsiteId)
      .then((d) => {
        const list = d.results || d || [];
        if (list.length > 0) loadAnalysisDetails(list[0]);
        else {
          setAnalysis(null);
          setDuplicates([]);
          setPlagiarism([]);
          setKeywords([]);
          setCannibalization([]);
          setQuality([]);
          setEvolution([]);
        }
      })
      .catch(() => {});
  }, [selectedWebsiteId]);

  const loadAnalysisDetails = async (ana) => {
    setAnalysis(ana);
    try {
      const [dups, plag, kws, cann, qual, evo] = await Promise.all([
        contentService.getDuplicates(ana.id, dupFilter),
        contentService.getPlagiarism(ana.id),
        contentService.getKeywords(ana.id),
        contentService.getCannibalization(ana.id),
        contentService.getQuality(ana.id),
        contentService.getEvolution(ana.id),
      ]);
      setDuplicates(dups.results || dups || []);
      setPlagiarism(plag.results || plag || []);
      setKeywords(kws.results || kws || []);
      setCannibalization(cann.results || cann || []);
      setQuality(qual.results || qual || []);
      setEvolution(evo.results || evo || []);
    } catch {
      // ignore partial load failures
    }
  };

  const handleRunAnalysis = async (e) => {
    e.preventDefault();
    setRunning(true);
    try {
      const payload = {
        analysis_type: analysisType,
        max_pages: 6,
        run_plagiarism: true,
      };
      if (urlInput.trim()) {
        payload.url = urlInput.trim();
      } else if (selectedWebsiteId) {
        payload.website_id = Number(selectedWebsiteId);
      }
      if (analysisType !== 'full_site' && selectedPageIds.length > 0) {
        payload.page_ids = selectedPageIds;
      }

      const created = await contentService.runAnalysis(payload);
      if (created.website && String(created.website) !== String(selectedWebsiteId)) {
        setSelectedWebsiteId(String(created.website));
      }
      await loadAnalysisDetails(created);
      addToast(`Content Intelligence complete (${created.analyzed_pages} pages analyzed).`, 'success');
    } catch (err) {
      const apiMsg = err.response?.data?.message || err.response?.data?.detail;
      if (apiMsg) {
        addToast(apiMsg, 'error');
      } else if (!err.response || err.response.status >= 500) {
        addToast('Cannot reach WebTrace backend API (127.0.0.1:8000). Ensure the Django server is running.', 'error');
      } else {
        addToast('Content analysis failed.', 'error');
      }
    } finally {
      setRunning(false);
    }
  };

  const handleFilterDuplicates = async (flt) => {
    setDupFilter(flt);
    if (!analysis) return;
    try {
      const d = await contentService.getDuplicates(analysis.id, flt);
      setDuplicates(d.results || d || []);
    } catch {
      // ignore
    }
  };

  const handleGenerateAI = async () => {
    if (!analysis) return;
    setAiLoading(true);
    try {
      const res = await contentService.generateAIRecommendations(analysis.id);
      setAnalysis((prev) => ({ ...prev, ai_recommendations: res.ai_recommendations }));
      addToast('AI content recommendations generated.', 'success');
    } catch {
      addToast('Could not generate AI recommendations.', 'error');
    } finally {
      setAiLoading(false);
    }
  };

  const handleExport = async (fmt) => {
    if (!analysis) return;
    try {
      await contentService.exportReport(analysis.id, fmt, analysis.domain || 'website');
      addToast(`Exported ${fmt.toUpperCase()} report.`, 'success');
    } catch {
      addToast('Export failed.', 'error');
    }
  };

  const qualityChartData = [
    { name: 'High Severity', value: quality.filter((q) => q.severity === 'high').length, color: '#FF5500' },
    { name: 'Medium Severity', value: quality.filter((q) => q.severity === 'medium').length, color: '#FFFFFF' },
    { name: 'Low Severity', value: quality.filter((q) => q.severity === 'low').length, color: '#63636E' },
  ].filter((d) => d.value > 0);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
            <FileSearch className="w-6 h-6 text-[#FF5500]" />
            Content Intelligence &amp; Plagiarism Detection
          </h1>
          <p className="text-sm text-[#A1A1AA] mt-1">
            Extract main content, detect internal duplicates, check external similarity, analyze keywords, and audit content quality.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {analysis && (
            <>
              <Button variant="secondary" size="sm" onClick={() => handleExport('pdf')}>
                <Download className="w-3.5 h-3.5" /> PDF
              </Button>
              <Button variant="secondary" size="sm" onClick={() => handleExport('csv')}>
                CSV
              </Button>
              <Button variant="secondary" size="sm" onClick={() => handleExport('json')}>
                JSON
              </Button>
            </>
          )}
        </div>
      </div>

      {/* Subsection Quick Links */}
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <Link to="/content" className="px-2.5 py-1 rounded-lg bg-[#121215] border border-[#242429] text-[#A1A1AA] hover:text-white">Hub</Link>
        <Link to="/content/duplicates" className="px-2.5 py-1 rounded-lg bg-[#121215] border border-[#242429] text-[#A1A1AA] hover:text-white">Duplicates</Link>
        <Link to="/content/plagiarism" className="px-2.5 py-1 rounded-lg bg-[#121215] border border-[#242429] text-[#A1A1AA] hover:text-white">Plagiarism</Link>
        <Link to="/content/keywords" className="px-2.5 py-1 rounded-lg bg-[#121215] border border-[#242429] text-[#A1A1AA] hover:text-white">Keywords</Link>
        <Link to="/content/quality" className="px-2.5 py-1 rounded-lg bg-[#121215] border border-[#242429] text-[#A1A1AA] hover:text-white">Quality</Link>
        <Link to="/content/evolution" className="px-2.5 py-1 rounded-lg bg-[#121215] border border-[#242429] text-[#A1A1AA] hover:text-white">Evolution</Link>
      </div>

      {/* Analysis Launcher */}
      <Card className="p-5">
        <form onSubmit={handleRunAnalysis} className="grid md:grid-cols-4 gap-3 items-end">
          <div>
            <label className="block text-xs text-[#A1A1AA] mb-1">Discovered Website</label>
            <select
              value={selectedWebsiteId}
              onChange={(e) => {
                setSelectedWebsiteId(e.target.value);
                setUrlInput('');
                setSelectedPageIds([]);
              }}
              className="w-full bg-[#0E0E11] border border-[#242429] rounded-xl px-3 py-2 text-xs text-white"
            >
              <option value="">Select website...</option>
              {websites.map((w) => (
                <option key={w.id} value={w.id}>
                  {w.normalized_domain}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs text-[#A1A1AA] mb-1">Or Enter New URL</label>
            <input
              type="text"
              value={urlInput}
              onChange={(e) => setUrlInput(e.target.value)}
              placeholder="e.g. example.com"
              className="w-full bg-[#0E0E11] border border-[#242429] rounded-xl px-3 py-2 text-xs text-white placeholder-[#63636E] focus:outline-none focus:border-[#FF5500]"
            />
          </div>

          <div>
            <label className="block text-xs text-[#A1A1AA] mb-1">Scope</label>
            <select
              value={analysisType}
              onChange={(e) => setAnalysisType(e.target.value)}
              className="w-full bg-[#0E0E11] border border-[#242429] rounded-xl px-3 py-2 text-xs text-white"
            >
              <option value="full_site">Entire Website (Discovered Pages)</option>
              <option value="selected_pages">Selected Pages</option>
              <option value="single_page">Single Page</option>
            </select>
          </div>

          <Button type="submit" loading={running}>
            <Play className="w-3.5 h-3.5" />
            Analyze Content
          </Button>
        </form>

        {analysisType !== 'full_site' && pages.length > 0 && (
          <div className="mt-3 pt-3 border-t border-[#242429] flex flex-wrap gap-2">
            {pages.slice(0, 20).map((p) => {
              const checked = selectedPageIds.includes(p.id);
              return (
                <button
                  key={p.id}
                  type="button"
                  onClick={() =>
                    setSelectedPageIds((prev) =>
                      checked ? prev.filter((id) => id !== p.id) : analysisType === 'single_page' ? [p.id] : [...prev, p.id]
                    )
                  }
                  className={`px-2.5 py-1 rounded-lg text-[11px] font-mono border ${
                    checked
                      ? 'bg-[rgba(255,85,0,0.12)] border-[#FF5500] text-white'
                      : 'bg-[#0E0E11] border-[#242429] text-[#A1A1AA]'
                  }`}
                >
                  {p.path}
                </button>
              );
            })}
          </div>
        )}
      </Card>

      {!analysis ? (
        <EmptyState
          icon={FileSearch}
          title="No Content Intelligence analysis run yet"
          description="Select a discovered website or enter a URL above to extract content, detect duplicates, analyze keywords, and audit quality."
        />
      ) : (
        <div className="space-y-6">
          <Tabs activeTab={activeTab} onChange={setActiveTab} tabs={SUBSECTIONS} />

          {activeTab === 'overview' && (
            <div className="space-y-6">
              <ContentOverviewCards metrics={analysis.summary_metrics} />
              <OriginalityScoreCard metrics={analysis.summary_metrics} plagiarismFindings={plagiarism} />
              <div className="grid lg:grid-cols-2 gap-6">
                <KeywordDistributionChart keywords={keywords} />
                {qualityChartData.length > 0 && (
                  <Card className="p-5">
                    <h4 className="text-sm font-semibold text-white mb-4">
                      Content Quality Issue Distribution
                    </h4>
                    <div className="h-60">
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie data={qualityChartData} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={48} outerRadius={80} paddingAngle={4}>
                            {qualityChartData.map((entry) => (
                              <Cell key={entry.name} fill={entry.color} />
                            ))}
                          </Pie>
                          <Tooltip contentStyle={{ backgroundColor: '#121215', borderColor: '#242429', borderRadius: '10px', fontSize: '12px', color: '#FFFFFF' }} />
                        </PieChart>
                      </ResponsiveContainer>
                    </div>
                  </Card>
                )}
              </div>
            </div>
          )}

          {activeTab === 'duplicates' && (
            <>
              <DuplicateContentTable
                findings={duplicates}
                activeFilter={dupFilter}
                onFilterChange={handleFilterDuplicates}
                onInspectPair={setInspectingDup}
              />
              <SimilarityComparison finding={inspectingDup} onClose={() => setInspectingDup(null)} />
            </>
          )}

          {activeTab === 'plagiarism' && (
            <div className="space-y-3">
              <p className="text-xs text-[#A1A1AA]">
                External similarity checks query configured search providers only. Search-provider coverage is limited; similarity does not automatically prove plagiarism.
              </p>
              {plagiarism.length === 0 ? (
                <EmptyState title="No external similarity checks recorded" description="Run Content Intelligence with external checking enabled." />
              ) : (
                plagiarism.map((p) => <PlagiarismMatchCard key={p.id} finding={p} />)
              )}
            </div>
          )}

          {activeTab === 'keywords' && (
            <div className="space-y-6">
              <KeywordDistributionChart keywords={keywords} />
              <KeywordAnalysisTable keywords={keywords} />
              <CannibalizationTable items={cannibalization} />
            </div>
          )}

          {activeTab === 'quality' && (
            <ContentQualityChecklist findings={quality} pages={analysis.extracted_pages || []} />
          )}

          {activeTab === 'evolution' && <ContentChangeTimeline logs={evolution} />}

          {activeTab === 'ai' && (
            <AIContentRecommendations
              aiData={analysis.ai_recommendations}
              loading={aiLoading}
              onGenerate={handleGenerateAI}
            />
          )}
        </div>
      )}
    </div>
  );
}
