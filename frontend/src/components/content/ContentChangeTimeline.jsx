import React from 'react';
import Card from '../common/Card';
import Badge from '../common/Badge';
import { formatShortDate } from '../../utils/dateUtils';

export default function ContentChangeTimeline({ logs = [] }) {
  return (
    <Card className="p-5 space-y-4">
      <div>
        <h4 className="text-sm font-semibold text-white">Chronological Content Evolution</h4>
        <p className="text-xs text-[#63636E]">
          Derived strictly from persisted WebTrace historical snapshots.
        </p>
      </div>

      {logs.length === 0 ? (
        <p className="text-xs text-[#63636E] py-8 text-center">
          No historical snapshot content deltas recorded yet. Capture multiple snapshots over time to track content evolution.
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="text-[#63636E] border-b border-[#242429]">
              <tr>
                <th className="py-2 pr-3">Date</th>
                <th className="py-2 px-2">Page</th>
                <th className="py-2 px-2">Change</th>
                <th className="py-2 pl-2">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#242429]">
              {logs.map((l) => (
                <tr key={l.id} className="hover:bg-[#1A1A1E]/50">
                  <td className="py-2.5 pr-3 text-[#A1A1AA] whitespace-nowrap">
                    {formatShortDate(l.current_date || l.created_at)}
                  </td>
                  <td className="py-2.5 px-2 font-mono text-white">{l.page_path}</td>
                  <td className="py-2.5 px-2">
                    <Badge tone="signal">{l.change_type}</Badge>
                  </td>
                  <td className="py-2.5 pl-2 text-[#A1A1AA]">
                    +{l.change_details?.added_paragraphs_count || 0} / -
                    {l.change_details?.removed_paragraphs_count || 0} paragraphs • Word delta:{' '}
                    {l.change_details?.word_count_delta ?? 0}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
