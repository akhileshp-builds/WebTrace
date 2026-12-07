import React from 'react';
import Card from '../common/Card';

export default function ContentOverviewCards({ metrics }) {
  if (!metrics) return null;

  const cards = [
    { label: 'Pages Analyzed', value: metrics.total_pages_analyzed ?? 0, accent: 'text-white' },
    { label: 'Pages w/ Duplicates', value: metrics.pages_with_duplicates ?? 0, accent: 'text-[#FF5500]' },
    { label: 'Exact Dup Paragraphs', value: metrics.exact_duplicate_paragraphs ?? 0, accent: 'text-white' },
    { label: 'External Matches', value: metrics.potential_external_matches ?? 0, accent: 'text-[#FF5500]' },
    { label: 'Keywords Discovered', value: metrics.keywords_discovered ?? 0, accent: 'text-white' },
    { label: 'Thin Content Pages', value: metrics.thin_content_pages ?? 0, accent: 'text-[#FF5500]' },
    {
      label: 'Avg Quality Score',
      value: metrics.average_quality_score !== null && metrics.average_quality_score !== undefined
        ? `${metrics.average_quality_score}/100`
        : 'N/A',
      accent: 'text-white',
    },
  ];

  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
      {cards.map((c) => (
        <Card key={c.label} className="p-4">
          <div className="text-[11px] text-[#63636E]">{c.label}</div>
          <div className={`text-xl font-bold mt-1 ${c.accent}`}>{c.value}</div>
        </Card>
      ))}
    </div>
  );
}
