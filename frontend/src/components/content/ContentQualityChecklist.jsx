import React from 'react';
import { AlertTriangle } from 'lucide-react';
import Card from '../common/Card';
import Badge from '../common/Badge';

export default function ContentQualityChecklist({ findings = [], pages = [] }) {
  return (
    <div className="space-y-6">
      {pages.length > 0 && (
        <Card className="p-5 space-y-3">
          <h4 className="text-sm font-semibold text-white">Page Quality &amp; Readability Overview</h4>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-[#63636E] border-b border-[#242429]">
                <tr>
                  <th className="py-2 pr-3">Page</th>
                  <th className="py-2 px-2">Words</th>
                  <th className="py-2 px-2">Avg Sentence</th>
                  <th className="py-2 px-2">Readability</th>
                  <th className="py-2 pl-2 text-right">Quality Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#242429]">
                {pages.map((p) => (
                  <tr key={p.id} className="hover:bg-[#1A1A1E]/50">
                    <td className="py-2 pr-3 font-mono text-white">{p.path}</td>
                    <td className="py-2 px-2 text-[#A1A1AA]">{p.word_count}</td>
                    <td className="py-2 px-2 text-[#A1A1AA]">
                      {p.readability_metrics?.avg_sentence_length ?? '—'} words
                    </td>
                    <td className="py-2 px-2 text-[#A1A1AA]">
                      {p.readability_metrics?.readability_indicator || '—'}
                    </td>
                    <td className="py-2 pl-2 text-right font-semibold text-[#FF5500]">
                      {p.quality_score !== null && p.quality_score !== undefined ? `${p.quality_score}/100` : 'N/A'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <Card className="p-5 space-y-3">
        <h4 className="text-sm font-semibold text-white">
          Quality Findings ({findings.length})
        </h4>
        {findings.length === 0 ? (
          <p className="text-xs text-[#63636E] py-6 text-center">No quality issues detected.</p>
        ) : (
          <div className="space-y-2.5">
            {findings.map((f) => (
              <div key={f.id} className="p-3.5 rounded-xl bg-[#0E0E11] border border-[#242429] space-y-1">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <AlertTriangle className="w-4 h-4 text-[#FF5500]" />
                    <span className="text-xs font-mono text-white">{f.page_path}</span>
                    <Badge tone={f.severity === 'high' ? 'signal' : 'neutral'}>
                      {f.severity}
                    </Badge>
                    <Badge tone="neutral">{f.category}</Badge>
                  </div>
                </div>
                <p className="text-xs text-[#E4E4E7] pl-6">{f.description}</p>
                <p className="text-[11px] text-[#A1A1AA] pl-6">Recommendation: {f.recommendation}</p>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
