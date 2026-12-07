import React from 'react';
import { CheckCircle2, AlertTriangle, Play, Search, Sparkles } from 'lucide-react';
import Button from '../common/Button';
import Card from '../common/Card';
import Badge from '../common/Badge';
import EmptyState from '../common/EmptyState';
import ScoreCard from './ScoreCard';

export default function SEOPanel({ report, loading, onRun }) {
  const audit = report?.audit_results || {};
  const geo = report?.geo_aeo_results || {};
  const structured = report?.structured_data || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-white">
            Technical SEO, Schema &amp; GEO/AEO AI Search Readiness
          </h3>
          <p className="text-xs text-[#A1A1AA]">
            On-page metadata, crawlability signals, JSON-LD schemas, and AI crawler directives.
          </p>
        </div>
        <Button size="sm" loading={loading} onClick={onRun}>
          <Play className="w-3.5 h-3.5" />
          Run SEO &amp; GEO Audit
        </Button>
      </div>

      {!report ? (
        <EmptyState
          icon={Search}
          title="No SEO audit run yet"
          description="Inspect title tags, canonicals, robots.txt, sitemap.xml, JSON-LD schemas, and AI search readiness."
          actions={<Button onClick={onRun} loading={loading}>Run SEO Audit</Button>}
        />
      ) : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <ScoreCard title="Overall SEO Score" score={report.overall_score} source="On-page & Technical Checks" />
            <ScoreCard title="GEO / AEO Readiness" score={report.geo_aeo_score} source="Clarity + Schema + Answer Signals" />
            <ScoreCard title="Content Clarity" score={geo.content_clarity_score} source="Heading & Semantic Structure" />
            <ScoreCard title="Structured Data" score={geo.structured_data_score} source="JSON-LD Validation" />
          </div>

          <Card className="p-5 space-y-4">
            <h4 className="text-sm font-semibold text-white">SEO Audit Checklist</h4>
            <div className="grid md:grid-cols-2 gap-2.5">
              {(audit.checks || []).map((c) => (
                <div
                  key={c.key}
                  className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429] flex items-start gap-2.5"
                >
                  {c.status === 'passed' ? (
                    <CheckCircle2 className="w-4 h-4 text-white shrink-0 mt-0.5" />
                  ) : (
                    <AlertTriangle className="w-4 h-4 text-[#FF5500] shrink-0 mt-0.5" />
                  )}
                  <div className="min-w-0">
                    <div className="text-xs font-semibold text-white">{c.label}</div>
                    <div className="text-[11px] text-[#A1A1AA] truncate">{c.detail}</div>
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <div className="grid lg:grid-cols-2 gap-6">
            <Card className="p-5 space-y-3">
              <h4 className="text-sm font-semibold text-white flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-[#FF5500]" />
                GEO / AEO AI Search Readiness
              </h4>
              <div className="text-xs text-[#A1A1AA] space-y-1.5">
                <div>llms.txt present: <strong className="text-white">{geo.llms_txt_present ? 'Yes' : 'No'}</strong></div>
                <div>Entity schema present: <strong className="text-white">{geo.entity_info_present ? 'Yes' : 'No'}</strong></div>
                <div>FAQ / Q&amp;A signals: <strong className="text-white">{geo.faq_signals_present ? 'Yes' : 'No'}</strong></div>
              </div>
              <div className="flex flex-wrap gap-1.5 pt-2">
                {Object.entries(geo.ai_crawler_policies || {}).map(([bot, policy]) => (
                  <Badge key={bot} tone="neutral">
                    {bot}: {policy === 'explicit_rule_found' ? 'Explicit Rule' : 'Unspecified'}
                  </Badge>
                ))}
              </div>
              {geo.disclaimer && (
                <p className="text-[11px] text-[#63636E] pt-1">{geo.disclaimer}</p>
              )}
            </Card>

            <Card className="p-5 space-y-3">
              <h4 className="text-sm font-semibold text-white">Structured Data (JSON-LD)</h4>
              <div className="text-xs text-[#A1A1AA]">
                Valid blocks: <strong className="text-white">{structured.valid_blocks || 0}</strong> •
                Invalid blocks: <strong className="text-[#FF5500]">{structured.invalid_blocks || 0}</strong>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {(structured.detected_types || []).length === 0 ? (
                  <span className="text-xs text-[#63636E]">No JSON-LD schemas detected.</span>
                ) : (
                  structured.detected_types.map((t) => (
                    <Badge key={t} tone="blue">{t}</Badge>
                  ))
                )}
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
