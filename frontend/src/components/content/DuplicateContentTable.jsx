import React from 'react';
import Card from '../common/Card';
import Badge from '../common/Badge';
import Button from '../common/Button';

const FILTERS = [
  { id: 'all', label: 'All' },
  { id: 'exact', label: 'Exact Duplicate' },
  { id: 'high', label: 'High Similarity' },
  { id: 'medium', label: 'Medium Similarity' },
  { id: 'low', label: 'Low Similarity' },
  { id: 'metadata', label: 'Duplicate Metadata' },
  { id: 'thin', label: 'Thin Content' },
];

export default function DuplicateContentTable({
  findings = [],
  activeFilter = 'all',
  onFilterChange,
  onInspectPair,
}) {
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-1.5">
        {FILTERS.map((f) => (
          <button
            key={f.id}
            type="button"
            onClick={() => onFilterChange?.(f.id)}
            className={`px-3 py-1 rounded-lg text-xs font-medium border transition-colors ${
              activeFilter === f.id
                ? 'bg-[rgba(255,85,0,0.12)] border-[#FF5500] text-white'
                : 'bg-[#121215] border-[#242429] text-[#A1A1AA] hover:text-white'
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>

      <Card className="overflow-hidden">
        {findings.length === 0 ? (
          <div className="p-8 text-center text-xs text-[#63636E]">
            No duplicate or thin-content findings match this filter.
          </div>
        ) : (
          <div className="divide-y divide-[#242429]">
            {findings.map((d) => (
              <div key={d.id} className="p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-4 hover:bg-[#1A1A1E]/50">
                <div className="space-y-1.5 min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone={d.severity === 'high' ? 'signal' : d.severity === 'medium' ? 'amber' : 'neutral'}>
                      {d.severity.toUpperCase()}
                    </Badge>
                    <span className="text-xs font-mono text-white">{d.page_a_path}</span>
                    {d.page_b_path && (
                      <>
                        <span className="text-xs text-[#63636E]">vs</span>
                        <span className="text-xs font-mono text-white">{d.page_b_path}</span>
                      </>
                    )}
                    <Badge tone="neutral">{d.detection_method}</Badge>
                    <span className="text-xs font-semibold text-[#FF5500]">
                      {d.similarity_percentage}%
                    </span>
                  </div>
                  <p className="text-xs text-[#A1A1AA] line-clamp-2">{d.matching_text}</p>
                  <p className="text-[11px] text-[#63636E]">
                    Matching paragraphs: {d.matching_paragraphs_count} • {d.suggested_action}
                  </p>
                </div>

                {onInspectPair && (
                  <Button variant="secondary" size="sm" onClick={() => onInspectPair(d)}>
                    Inspect Match
                  </Button>
                )}
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
