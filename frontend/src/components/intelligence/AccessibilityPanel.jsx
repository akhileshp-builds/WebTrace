import React from 'react';
import { Accessibility, AlertTriangle, CheckCircle2, Play } from 'lucide-react';
import Button from '../common/Button';
import Card from '../common/Card';
import Badge from '../common/Badge';
import EmptyState from '../common/EmptyState';
import ScoreCard from './ScoreCard';

export default function AccessibilityPanel({ report, loading, onRun }) {
  const audit = report?.audit_results || {};
  const checks = audit.checks || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-white">
            Accessibility &amp; WCAG Indicators
          </h3>
          <p className="text-xs text-[#A1A1AA]">
            Automated DOM inspection for alt text, form labels, accessible names, landmarks, and lang attributes.
          </p>
        </div>
        <Button size="sm" loading={loading} onClick={onRun}>
          <Play className="w-3.5 h-3.5" />
          Run Accessibility Scan
        </Button>
      </div>

      {!report ? (
        <EmptyState
          icon={Accessibility}
          title="No accessibility scan run yet"
          description="Check image alt attributes, button/link names, form labels, landmarks, and WCAG references."
          actions={<Button onClick={onRun} loading={loading}>Run Accessibility Scan</Button>}
        />
      ) : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <ScoreCard title="Accessibility Score" score={report.score} source="Automated DOM Checks" />
            <Card className="p-4">
              <div className="text-xs text-[#A1A1AA]">Passed Checks</div>
              <div className="text-2xl font-bold text-white mt-1">{audit.passed_count || 0}</div>
            </Card>
            <Card className="p-4">
              <div className="text-xs text-[#A1A1AA]">Failed / Warnings</div>
              <div className="text-2xl font-bold text-[#FF5500] mt-1">
                {(audit.failed_count || 0) + (audit.warning_count || 0)}
              </div>
            </Card>
            <Card className="p-4">
              <div className="text-xs text-[#A1A1AA]">ARIA Elements</div>
              <div className="text-2xl font-bold text-white mt-1">{audit.aria_elements_count || 0}</div>
            </Card>
          </div>

          <Card className="p-5 space-y-3">
            {checks.map((c) => (
              <div key={c.id} className="p-3.5 rounded-xl bg-[#0E0E11] border border-[#242429] space-y-1">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    {c.status === 'passed' ? (
                      <CheckCircle2 className="w-4 h-4 text-white" />
                    ) : (
                      <AlertTriangle className="w-4 h-4 text-[#FF5500]" />
                    )}
                    <span className="text-xs font-semibold text-white">{c.title}</span>
                  </div>
                  <Badge tone="neutral">{c.wcag}</Badge>
                </div>
                <p className="text-xs text-[#A1A1AA] pl-6">{c.detail}</p>
                {c.status !== 'passed' && (
                  <p className="text-[11px] text-[#FF5500] pl-6">Fix: {c.fix}</p>
                )}
              </div>
            ))}
          </Card>

          {audit.disclaimer && <p className="text-xs text-[#63636E]">{audit.disclaimer}</p>}
        </>
      )}
    </div>
  );
}
