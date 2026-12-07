import React, { useState } from 'react';
import Card from '../common/Card';
import Badge from '../common/Badge';

export default function KeywordAnalysisTable({ keywords = [] }) {
  const [search, setSearch] = useState('');

  const filtered = keywords.filter(
    (k) =>
      !search.trim() ||
      k.keyword.toLowerCase().includes(search.toLowerCase()) ||
      k.page_path.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <Card className="p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h4 className="text-sm font-semibold text-white">
            Extracted Keyword Intelligence (Calculated Locally)
          </h4>
          <p className="text-xs text-[#63636E]">
            Frequency, density, and placement calculated from extracted main content.
          </p>
        </div>
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search keywords or page..."
          className="bg-[#0E0E11] border border-[#242429] rounded-xl px-3 py-1.5 text-xs text-white placeholder-[#63636E] focus:outline-none focus:border-[#FF5500]"
        />
      </div>

      <div className="overflow-x-auto max-h-96">
        <table className="w-full text-left text-xs">
          <thead className="text-[#63636E] border-b border-[#242429]">
            <tr>
              <th className="py-2 pr-3">Keyword</th>
              <th className="py-2 px-2">Page</th>
              <th className="py-2 px-2">Type</th>
              <th className="py-2 px-2 text-right">Frequency</th>
              <th className="py-2 px-2 text-right">Density</th>
              <th className="py-2 px-2">Placement</th>
              <th className="py-2 pl-2">Priority</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#242429]">
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={7} className="py-8 text-center text-[#63636E]">
                  No keywords found.
                </td>
              </tr>
            ) : (
              filtered.slice(0, 100).map((k) => (
                <tr key={k.id} className="hover:bg-[#1A1A1E]/60">
                  <td className="py-2 pr-3 font-medium text-white">
                    {k.keyword}
                    {k.is_stuffed && (
                      <Badge tone="signal" className="ml-2 text-[10px]">
                        Stuffing
                      </Badge>
                    )}
                  </td>
                  <td className="py-2 px-2 font-mono text-[#A1A1AA]">{k.page_path}</td>
                  <td className="py-2 px-2 text-[#A1A1AA]">{k.keyword_type}</td>
                  <td className="py-2 px-2 text-right text-white">{k.frequency}</td>
                  <td className="py-2 px-2 text-right text-[#FF5500]">{k.density}%</td>
                  <td className="py-2 px-2 text-[#A1A1AA]">{(k.placements || []).join(', ')}</td>
                  <td className="py-2 pl-2">
                    <Badge tone={k.priority === 'High' ? 'signal' : 'neutral'}>{k.priority}</Badge>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
