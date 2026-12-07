import React from 'react';
import Modal from '../common/Modal';
import Badge from '../common/Badge';

export default function SimilarityComparison({ finding, onClose }) {
  if (!finding) return null;

  return (
    <Modal
      open={Boolean(finding)}
      onClose={onClose}
      title="Duplicate Content Inspection"
      subtitle={`${finding.page_a_path} ${finding.page_b_path ? `vs ${finding.page_b_path}` : ''}`}
      maxWidth="max-w-2xl"
    >
      <div className="space-y-4 text-xs">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="signal">{finding.similarity_percentage}% Similarity</Badge>
          <Badge tone="neutral">{finding.detection_method}</Badge>
          <Badge tone="neutral">{finding.matching_paragraphs_count} Matching Paragraphs</Badge>
        </div>

        <div className="grid sm:grid-cols-2 gap-3">
          <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
            <div className="text-[#63636E] mb-1">Page A</div>
            <a href={finding.page_a_url} target="_blank" rel="noreferrer" className="text-white font-mono hover:text-[#FF5500] break-all">
              {finding.page_a_url}
            </a>
          </div>
          {finding.page_b_url && (
            <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
              <div className="text-[#63636E] mb-1">Page B</div>
              <a href={finding.page_b_url} target="_blank" rel="noreferrer" className="text-white font-mono hover:text-[#FF5500] break-all">
                {finding.page_b_url}
              </a>
            </div>
          )}
        </div>

        <div className="p-4 rounded-xl bg-[#0E0E11] border border-[#242429]">
          <div className="text-[#63636E] mb-1.5">Matching Excerpt</div>
          <p className="text-[#E4E4E7] leading-relaxed whitespace-pre-wrap">{finding.matching_text}</p>
        </div>

        <div className="p-3 rounded-xl bg-[rgba(255,85,0,0.08)] border border-[rgba(255,85,0,0.25)] text-[#E4E4E7]">
          <strong className="text-[#FF5500]">Suggested Action:</strong> {finding.suggested_action}
        </div>
      </div>
    </Modal>
  );
}
