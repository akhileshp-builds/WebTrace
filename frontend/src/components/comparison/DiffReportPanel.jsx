import React from 'react';
import { AlertCircle, Code2, FileText, Image as ImageIcon } from 'lucide-react';
import Card from '../common/Card';
import Badge from '../common/Badge';

export default function DiffReportPanel({ diffResult }) {
  if (!diffResult) return null;

  const metrics = diffResult.summary_metrics || {};
  const textual = diffResult.confirmed_textual_changes || {};
  const structural = diffResult.confirmed_structural_changes || {};
  const visual = diffResult.visual_differences || {};
  const notes = diffResult.verification_notes || [];

  return (
    <div className="space-y-4">
      {/* Metrics Summary */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <Card className="p-4">
          <div className="text-xs text-[#A1A1AA]">Text Similarity</div>
          <div className="text-xl font-bold text-white mt-1">
            {metrics.text_similarity_percent !== null && metrics.text_similarity_percent !== undefined
              ? `${metrics.text_similarity_percent}%`
              : 'N/A'}
          </div>
        </Card>
        <Card className="p-4">
          <div className="text-xs text-[#A1A1AA]">Detected Change</div>
          <div className="text-xl font-bold text-white mt-1">
            {metrics.change_percentage !== undefined ? `${metrics.change_percentage}%` : '0%'}
          </div>
        </Card>
        <Card className="p-4">
          <div className="text-xs text-[#A1A1AA]">Word Count Delta</div>
          <div className="text-xl font-bold text-white mt-1">
            {metrics.word_count_a || 0} → {metrics.word_count_b || 0}
          </div>
        </Card>
        <Card className="p-4">
          <div className="text-xs text-[#A1A1AA]">Visual Pixel Diff</div>
          <div className="text-xl font-bold text-white mt-1">
            {visual.available ? `${visual.pixel_difference_percent}%` : 'N/A'}
          </div>
        </Card>
      </div>

      {notes.length > 0 && (
        <div className="p-4 rounded-2xl bg-neutral-900 border border-neutral-700 text-xs text-neutral-300 space-y-1">
          <div className="font-semibold flex items-center gap-1.5">
            <AlertCircle className="w-4 h-4 text-neutral-300" />
            Verification Notes
          </div>
          {notes.map((n, i) => (
            <p key={i}>{n}</p>
          ))}
        </div>
      )}

      {/* Confirmed Textual Changes */}
      <Card className="p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h4 className="text-sm font-semibold text-white flex items-center gap-2">
            <FileText className="w-4 h-4 text-white" />
            Confirmed Textual & Metadata Changes
          </h4>
          <Badge tone={textual.available ? 'emerald' : 'neutral'}>
            {textual.available ? 'Verified from DOM/Text' : 'Limited Data'}
          </Badge>
        </div>

        <div className="grid sm:grid-cols-2 gap-3 text-xs">
          <div className="p-3 rounded-xl bg-[#09090B] border border-[#242429]">
            <div className="text-[#63636E] mb-1">Page Title (Before)</div>
            <div className="text-white">{textual.title_before || '—'}</div>
          </div>
          <div className="p-3 rounded-xl bg-[#09090B] border border-[#242429]">
            <div className="text-[#63636E] mb-1">Page Title (After)</div>
            <div className="text-white">{textual.title_after || '—'}</div>
          </div>
        </div>

        {(textual.added_lines?.length > 0 || textual.removed_lines?.length > 0) && (
          <div className="grid md:grid-cols-2 gap-3 text-xs font-mono">
            <div className="p-3 rounded-xl bg-neutral-950 border border-neutral-700 max-h-60 overflow-y-auto space-y-1">
              <div className="text-neutral-300 font-sans font-semibold mb-1.5">
                Removed Lines ({textual.removed_lines?.length || 0})
              </div>
              {textual.removed_lines?.map((ln, idx) => (
                <div key={idx} className="text-neutral-300 break-words">
                  - {ln}
                </div>
              ))}
            </div>
            <div className="p-3 rounded-xl bg-neutral-900/90 border border-neutral-700 max-h-60 overflow-y-auto space-y-1">
              <div className="text-white font-sans font-semibold mb-1.5">
                Added Lines ({textual.added_lines?.length || 0})
              </div>
              {textual.added_lines?.map((ln, idx) => (
                <div key={idx} className="text-white break-words">
                  + {ln}
                </div>
              ))}
            </div>
          </div>
        )}
      </Card>

      {/* Confirmed Structural Changes */}
      <Card className="p-5 space-y-3">
        <div className="flex items-center justify-between">
          <h4 className="text-sm font-semibold text-white flex items-center gap-2">
            <Code2 className="w-4 h-4 text-white" />
            Confirmed Structural & Navigation Changes
          </h4>
          <Badge tone={structural.available ? 'purple' : 'neutral'}>
            {structural.available ? 'DOM Verified' : 'Unavailable'}
          </Badge>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
          <div className="p-3 rounded-xl bg-[#09090B] border border-[#242429]">
            <div className="text-[#63636E]">Links Added</div>
            <div className="text-base font-semibold text-white mt-0.5">
              +{structural.links_added_count || 0}
            </div>
          </div>
          <div className="p-3 rounded-xl bg-[#09090B] border border-[#242429]">
            <div className="text-[#63636E]">Links Removed</div>
            <div className="text-base font-semibold text-neutral-300 mt-0.5">
              -{structural.links_removed_count || 0}
            </div>
          </div>
          <div className="p-3 rounded-xl bg-[#09090B] border border-[#242429]">
            <div className="text-[#63636E]">Images Added</div>
            <div className="text-base font-semibold text-white mt-0.5">
              +{structural.images_added_count || 0}
            </div>
          </div>
          <div className="p-3 rounded-xl bg-[#09090B] border border-[#242429]">
            <div className="text-[#63636E]">Images Removed</div>
            <div className="text-base font-semibold text-neutral-300 mt-0.5">
              -{structural.images_removed_count || 0}
            </div>
          </div>
        </div>

        {(structural.nav_added?.length > 0 || structural.nav_removed?.length > 0) && (
          <div className="grid sm:grid-cols-2 gap-3 text-xs">
            <div className="p-3 rounded-xl bg-[#09090B] border border-[#242429]">
              <div className="text-[#A1A1AA] font-medium mb-1">Navigation Added</div>
              <div className="flex flex-wrap gap-1.5">
                {structural.nav_added.map((n, i) => (
                  <Badge key={i} tone="emerald">
                    + {n}
                  </Badge>
                ))}
              </div>
            </div>
            <div className="p-3 rounded-xl bg-[#09090B] border border-[#242429]">
              <div className="text-[#A1A1AA] font-medium mb-1">Navigation Removed</div>
              <div className="flex flex-wrap gap-1.5">
                {structural.nav_removed.map((n, i) => (
                  <Badge key={i} tone="rose">
                    - {n}
                  </Badge>
                ))}
              </div>
            </div>
          </div>
        )}
      </Card>

      {/* Visual Differences */}
      <Card className="p-5 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <ImageIcon className="w-4 h-4 text-white" />
          <div>
            <h4 className="text-sm font-semibold text-white">Visual Appearance Comparison</h4>
            <p className="text-xs text-[#A1A1AA]">
              {visual.available
                ? `Measured ${visual.pixel_difference_percent}% pixel variance between captured screenshots.`
                : visual.reason || 'Screenshots unavailable for visual diff.'}
            </p>
          </div>
        </div>
      </Card>
    </div>
  );
}
