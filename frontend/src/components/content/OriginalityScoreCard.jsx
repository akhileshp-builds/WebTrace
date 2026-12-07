import React from 'react';
import Card from '../common/Card';
import Badge from '../common/Badge';

export default function OriginalityScoreCard({ metrics, plagiarismFindings = [] }) {
  const pages = metrics?.total_pages_analyzed || 0;
  const dupPages = metrics?.pages_with_duplicates || 0;
  const hasExternalVerified = plagiarismFindings.some(
    (p) => p.match_type !== 'Unable to Verify'
  );
  const internalUniqueness = pages > 0 ? Math.max(0, Math.round(((pages - dupPages) / pages) * 100)) : null;

  return (
    <Card className="p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div className="space-y-1">
        <div className="flex items-center gap-2">
          <span className="text-sm font-semibold text-white">Internal Content Uniqueness</span>
          <Badge tone={hasExternalVerified ? 'signal' : 'neutral'}>
            {hasExternalVerified ? 'External Provider Checked' : 'Internal Analysis Only'}
          </Badge>
        </div>
        <p className="text-xs text-[#A1A1AA]">
          Measures internal cross-page uniqueness. Never claims 100% internet-wide originality.
        </p>
      </div>
      <div className="text-3xl font-bold text-[#FF5500] shrink-0">
        {internalUniqueness !== null ? `${internalUniqueness}%` : 'N/A'}
      </div>
    </Card>
  );
}
