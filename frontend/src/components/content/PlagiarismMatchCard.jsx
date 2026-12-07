import React from 'react';
import { ExternalLink, ShieldAlert } from 'lucide-react';
import Card from '../common/Card';
import Badge from '../common/Badge';
import { formatDateTime } from '../../utils/dateUtils';

export default function PlagiarismMatchCard({ finding }) {
  const isMatch = ['Exact Match', 'High Similarity', 'Possible Match'].includes(finding.match_type);

  return (
    <Card className="p-4 space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone={isMatch ? 'signal' : 'neutral'}>{finding.match_type}</Badge>
          <span className="text-xs font-mono text-white">{finding.page_path}</span>
          {finding.similarity_percentage > 0 && (
            <span className="text-xs font-semibold text-[#FF5500]">
              {finding.similarity_percentage}% similarity
            </span>
          )}
        </div>
        <span className="text-[11px] text-[#63636E]">
          Provider: {finding.provider} • {formatDateTime(finding.checked_at)}
        </span>
      </div>

      {finding.matched_text && (
        <p className="text-xs text-[#A1A1AA] bg-[#0E0E11] border border-[#242429] rounded-lg p-2.5">
          &ldquo;{finding.matched_text}&rdquo;
        </p>
      )}

      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <span className="text-[#A1A1AA] flex items-center gap-1.5">
          <ShieldAlert className="w-3.5 h-3.5 text-[#FF5500]" />
          {finding.verification_status}
        </span>
        {finding.source_url && (
          <a
            href={finding.source_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 text-[#FF5500] hover:underline font-mono"
          >
            {finding.source_url.slice(0, 65)}
            <ExternalLink className="w-3 h-3" />
          </a>
        )}
      </div>
    </Card>
  );
}
