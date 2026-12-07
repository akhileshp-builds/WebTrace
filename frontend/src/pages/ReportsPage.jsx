import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { FileText } from 'lucide-react';
import { comparisonService } from '../services/comparisonService';
import DashboardLayout from '../components/layout/DashboardLayout';
import Card from '../components/common/Card';
import Badge from '../components/common/Badge';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';
import { formatDateTime } from '../utils/dateUtils';

export default function ReportsPage() {
  const [comparisons, setComparisons] = useState([]);
  const [changelogs, setChangelogs] = useState([]);

  useEffect(() => {
    comparisonService
      .listComparisons()
      .then((d) => setComparisons(d.results || d || []))
      .catch(() => {});
    comparisonService
      .getChangeLogs()
      .then((d) => setChangelogs(d.results || d || []))
      .catch(() => {});
  }, []);

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <FileText className="w-6 h-6 text-white" />
            AI & Change Reports
          </h1>
          <p className="text-sm text-[#A1A1AA] mt-1">
            Saved comparisons, Gemini evolution reports, and automated ChangeLogs.
          </p>
        </div>

        <div className="space-y-4">
          <h2 className="text-sm font-semibold text-[#E4E4E7]">Saved & Recent Comparisons</h2>
          {comparisons.length === 0 ? (
            <EmptyState
              icon={FileText}
              title="No comparison reports yet"
              description="Compare two website snapshots and generate a Gemini AI report to see it here."
            />
          ) : (
            <div className="space-y-3">
              {comparisons.map((c) => (
                <Card key={c.id} className="p-5 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="text-sm font-semibold text-white">
                      {c.snapshot_a_detail?.domain} —{' '}
                      {formatDateTime(c.snapshot_a_detail?.captured_at)} vs{' '}
                      {formatDateTime(c.snapshot_b_detail?.captured_at)}
                    </div>
                    <div className="flex items-center gap-2">
                      {c.is_saved && <Badge tone="blue">Saved</Badge>}
                      <Link to={`/compare?a=${c.snapshot_a}&b=${c.snapshot_b}`}>
                        <Button variant="secondary" size="sm">
                          Open
                        </Button>
                      </Link>
                    </div>
                  </div>
                  {c.generated_report?.executive_summary && (
                    <p className="text-xs text-[#E4E4E7] leading-relaxed">
                      {c.generated_report.executive_summary}
                    </p>
                  )}
                </Card>
              ))}
            </div>
          )}
        </div>

        <div className="space-y-4">
          <h2 className="text-sm font-semibold text-[#E4E4E7]">Detected ChangeLogs</h2>
          {changelogs.length === 0 ? (
            <p className="text-xs text-[#63636E]">No monitoring ChangeLogs detected yet.</p>
          ) : (
            <div className="space-y-2.5">
              {changelogs.map((cl) => (
                <Card key={cl.id} className="p-4 flex items-start justify-between gap-4">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-semibold text-white">
                        {cl.domain}
                        <span className="font-mono text-[#A1A1AA]">{cl.path}</span>
                      </span>
                      <Badge tone="purple">{cl.change_type}</Badge>
                    </div>
                    <p className="text-xs text-[#A1A1AA]">{cl.change_summary}</p>
                  </div>
                  <span className="text-[11px] text-[#63636E] shrink-0">
                    {formatDateTime(cl.detected_at)}
                  </span>
                </Card>
              ))}
            </div>
          )}
        </div>
      </div>
    </DashboardLayout>
  );
}
