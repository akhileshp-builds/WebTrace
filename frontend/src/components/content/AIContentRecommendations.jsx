import React from 'react';
import { Sparkles } from 'lucide-react';
import Button from '../common/Button';
import Card from '../common/Card';
import Badge from '../common/Badge';
import EmptyState from '../common/EmptyState';

export default function AIContentRecommendations({ aiData, loading, onGenerate }) {
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h4 className="text-sm font-semibold text-white flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-[#FF5500]" />
            Gemini AI Content Recommendations
          </h4>
          <p className="text-xs text-[#A1A1AA]">
            Grounded in extracted content, duplicate findings, keywords, and quality checks.
          </p>
        </div>
        <Button size="sm" loading={loading} onClick={onGenerate}>
          <Sparkles className="w-3.5 h-3.5" />
          Generate AI Recommendations
        </Button>
      </div>

      {!aiData || Object.keys(aiData).length === 0 ? (
        <EmptyState
          icon={Sparkles}
          title="No AI content recommendations generated yet"
          description="Generate an evidence-backed improvement plan from your analyzed pages."
          actions={<Button onClick={onGenerate} loading={loading}>Generate AI Recommendations</Button>}
        />
      ) : (
        <Card className="p-5 space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-sm font-semibold text-white">Executive Summary</span>
            {aiData.model && <Badge tone="purple">{aiData.model}</Badge>}
          </div>
          <p className="text-sm text-[#E4E4E7] leading-relaxed">{aiData.summary}</p>

          {aiData.recommendations?.length > 0 && (
            <div className="space-y-3">
              {aiData.recommendations.map((rec, idx) => (
                <div key={idx} className="p-4 rounded-xl bg-[#0E0E11] border border-[#242429] space-y-1.5 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-white">{rec.problem_identified}</span>
                    <Badge tone={rec.priority === 'High' ? 'signal' : 'neutral'}>{rec.priority}</Badge>
                  </div>
                  <div className="text-[#63636E]">Evidence: {rec.supporting_evidence}</div>
                  <div className="text-[#A1A1AA]">Why it matters: {rec.why_it_matters}</div>
                  <div className="text-[#FF5500]">Suggested improvement: {rec.suggested_improvement}</div>
                </div>
              ))}
            </div>
          )}
        </Card>
      )}
    </div>
  );
}
