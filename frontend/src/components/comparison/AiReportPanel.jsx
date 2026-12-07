import React from 'react';
import { Sparkles } from 'lucide-react';
import Card from '../common/Card';
import Badge from '../common/Badge';

const SECTIONS = [
  { key: 'detected_changes', label: 'Key Detected Changes' },
  { key: 'design_changes', label: 'Design & Layout Changes' },
  { key: 'content_changes', label: 'Content Changes' },
  { key: 'navigation_changes', label: 'Navigation Changes' },
  { key: 'added_sections', label: 'Added Sections' },
  { key: 'removed_sections', label: 'Removed Sections' },
  { key: 'pricing_changes', label: 'Pricing Changes' },
  { key: 'seo_metadata_changes', label: 'SEO & Metadata Changes' },
  { key: 'important_observations', label: 'Important Observations' },
];

export default function AiReportPanel({ report }) {
  if (!report || Object.keys(report).length === 0) return null;

  return (
    <Card className="p-6 space-y-5 border-[rgba(255,85,0,0.3)] bg-[#121215]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-white" />
          <h3 className="text-base font-semibold text-white">Gemini AI Evolution Report</h3>
        </div>
        <div className="flex items-center gap-2">
          {report.model && <Badge tone="purple">{report.model}</Badge>}
          {report.data_sufficiency && (
            <Badge tone={report.data_sufficiency === 'sufficient' ? 'emerald' : 'amber'}>
              Data: {report.data_sufficiency}
            </Badge>
          )}
        </div>
      </div>

      {report.executive_summary && (
        <div className="p-4 rounded-xl bg-[#09090B]/90 border border-[#242429]">
          <div className="text-xs uppercase tracking-wider text-[#A1A1AA] mb-1">
            Executive Summary
          </div>
          <p className="text-sm text-slate-100 leading-relaxed">{report.executive_summary}</p>
        </div>
      )}

      <div className="grid md:grid-cols-2 gap-4">
        {SECTIONS.map((sec) => {
          const items = report[sec.key];
          if (!Array.isArray(items) || items.length === 0) return null;
          return (
            <div
              key={sec.key}
              className="p-4 rounded-xl bg-[#0E0E11] border border-[#242429] space-y-2"
            >
              <h4 className="text-xs font-semibold uppercase tracking-wider text-white">
                {sec.label}
              </h4>
              <ul className="space-y-1.5 text-xs text-[#E4E4E7] list-disc list-inside">
                {items.map((entry, idx) => (
                  <li key={idx} className="leading-relaxed">
                    {entry}
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
      </div>
    </Card>
  );
}
