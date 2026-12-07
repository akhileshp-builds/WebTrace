import React from 'react';
import { Download, Sparkles } from 'lucide-react';
import Button from '../common/Button';
import Card from '../common/Card';
import Badge from '../common/Badge';
import EmptyState from '../common/EmptyState';

export default function AIIntelligencePanel({
  aiReport,
  generating,
  onGenerate,
  onExport,
}) {
  const report = aiReport?.ai_report;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-white flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-[#FF5500]" />
            Gemini AI Website Intelligence &amp; Report Export
          </h3>
          <p className="text-xs text-[#A1A1AA]">
            Synthesizes real Performance, SEO, Security, Technology, and History audits into an action plan.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button size="sm" loading={generating} onClick={onGenerate}>
            <Sparkles className="w-3.5 h-3.5" />
            Generate AI Report
          </Button>
          <Button variant="secondary" size="sm" onClick={() => onExport('pdf')}>
            <Download className="w-3.5 h-3.5" />
            PDF
          </Button>
          <Button variant="secondary" size="sm" onClick={() => onExport('json')}>
            JSON
          </Button>
          <Button variant="secondary" size="sm" onClick={() => onExport('csv')}>
            CSV
          </Button>
        </div>
      </div>

      {!report ? (
        <EmptyState
          icon={Sparkles}
          title="No AI Website Intelligence report generated yet"
          description="Run any audits above, then click Generate AI Report to synthesize confirmed facts, observations, and a prioritized action plan."
          actions={<Button onClick={onGenerate} loading={generating}>Generate AI Report</Button>}
        />
      ) : (
        <Card className="p-6 space-y-5">
          <div className="flex items-center justify-between">
            <span className="text-sm font-semibold text-white">Executive Summary</span>
            {report.model && <Badge tone="purple">{report.model}</Badge>}
          </div>
          <p className="text-sm text-[#E4E4E7] leading-relaxed">{report.executive_summary}</p>

          <div className="grid md:grid-cols-2 gap-4">
            {[
              { key: 'confirmed_facts', label: 'Confirmed Facts' },
              { key: 'likely_observations', label: 'Likely Observations' },
              { key: 'prioritized_action_plan', label: 'Prioritized Action Plan' },
              { key: 'performance_recommendations', label: 'Performance Recommendations' },
              { key: 'seo_recommendations', label: 'SEO Recommendations' },
              { key: 'security_observations', label: 'Security Observations' },
              { key: 'missing_data', label: 'Missing / Unmeasured Data' },
            ].map((sec) => {
              const list = report[sec.key];
              if (!Array.isArray(list) || list.length === 0) return null;
              return (
                <div key={sec.key} className="p-4 rounded-xl bg-[#0E0E11] border border-[#242429] space-y-2">
                  <div className="text-xs font-semibold uppercase tracking-wider text-[#FF5500]">
                    {sec.label}
                  </div>
                  <ul className="space-y-1.5 text-xs text-[#E4E4E7] list-disc list-inside">
                    {list.map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                </div>
              );
            })}
          </div>
        </Card>
      )}
    </div>
  );
}
