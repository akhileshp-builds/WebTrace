import React from 'react';
import Card from '../common/Card';
import Badge from '../common/Badge';

export default function CannibalizationTable({ items = [] }) {
  return (
    <Card className="p-5 space-y-4">
      <div>
        <h4 className="text-sm font-semibold text-white">Keyword Cannibalization Candidates</h4>
        <p className="text-xs text-[#63636E]">
          Multiple pages targeting the same primary/title/H1 keywords. Review search intent before consolidating.
        </p>
      </div>

      {items.length === 0 ? (
        <p className="text-xs text-[#63636E] py-6 text-center">
          No keyword cannibalization conflicts detected across analyzed pages.
        </p>
      ) : (
        <div className="space-y-3">
          {items.map((c) => (
            <div key={c.id} className="p-4 rounded-xl bg-[#0E0E11] border border-[#242429] space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-sm font-semibold text-white">
                  Keyword: <span className="text-[#FF5500]">{c.keyword}</span>
                </span>
                <Badge tone="signal">{c.overlap_percentage}% Site Overlap</Badge>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {(c.competing_pages || []).map((p, i) => (
                  <Badge key={i} tone="neutral" className="font-mono">
                    {p.path} ({p.frequency}×)
                  </Badge>
                ))}
              </div>
              <p className="text-xs text-[#A1A1AA]">{c.recommendation}</p>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}
