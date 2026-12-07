import React from 'react';
import Card from '../common/Card';
import Badge from '../common/Badge';

export function getScoreLabel(score) {
  if (score === null || score === undefined) return { label: 'Not Available', tone: 'neutral' };
  if (score >= 90) return { label: 'Excellent', tone: 'purple' };
  if (score >= 70) return { label: 'Good', tone: 'emerald' };
  if (score >= 50) return { label: 'Needs Improvement', tone: 'amber' };
  return { label: 'Poor', tone: 'rose' };
}

export default function ScoreCard({ title, score, source, onClick }) {
  const { label, tone } = getScoreLabel(score);

  return (
    <Card
      hover={Boolean(onClick)}
      onClick={onClick}
      className={`p-4 space-y-2 ${onClick ? 'cursor-pointer' : ''}`}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium text-[#A1A1AA]">{title}</span>
        <Badge tone={tone}>{label}</Badge>
      </div>
      <div className="text-2xl font-bold text-white">
        {score !== null && score !== undefined ? (
          <>
            {score}
            <span className="text-xs font-normal text-[#63636E]">/100</span>
          </>
        ) : (
          <span className="text-sm font-medium text-[#63636E]">Not Measured</span>
        )}
      </div>
      {source && <p className="text-[11px] text-[#63636E] truncate">{source}</p>}
    </Card>
  );
}
