import React, { useMemo, useState } from 'react';
import { Gauge, Play } from 'lucide-react';
import Button from '../common/Button';
import Card from '../common/Card';
import Badge from '../common/Badge';
import EmptyState from '../common/EmptyState';
import ScoreCard from './ScoreCard';

const WATERFALL_FILTERS = [
  { id: 'all', label: 'All' },
  { id: 'image', label: 'Images' },
  { id: 'script', label: 'JavaScript' },
  { id: 'stylesheet', label: 'CSS' },
  { id: 'font', label: 'Fonts' },
  { id: 'third_party', label: 'Third-party' },
];

export default function PerformancePanel({ report, loading, onRun }) {
  const [strategy, setStrategy] = useState('mobile');
  const [wfFilter, setWfFilter] = useState('all');

  const activeData = strategy === 'mobile' ? report?.mobile_data : report?.desktop_data;
  const metrics = activeData?.metrics || {};
  const crux = report?.crux_data || {};
  const waterfall = report?.network_waterfall || [];
  const diag = report?.browser_diagnostics || {};

  const filteredWaterfall = useMemo(() => {
    return waterfall.filter((req) => {
      if (wfFilter === 'all') return true;
      if (wfFilter === 'third_party') return req.is_third_party;
      return req.resource_type === wfFilter;
    });
  }, [waterfall, wfFilter]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-white">
            Performance, Core Web Vitals &amp; Network Waterfall
          </h3>
          <p className="text-xs text-[#A1A1AA]">
            Distinguishes Google PageSpeed Lab Data, Chrome UX Field Data, and Playwright Resource Timing.
          </p>
        </div>
        <Button size="sm" loading={loading} onClick={onRun}>
          <Play className="w-3.5 h-3.5" />
          Run Performance Audit
        </Button>
      </div>

      {!report ? (
        <EmptyState
          icon={Gauge}
          title="No performance audit run yet"
          description="Run Mobile & Desktop Google PageSpeed Insights, CrUX Field Data, and a Playwright network waterfall."
          actions={<Button onClick={onRun} loading={loading}>Run Performance Audit</Button>}
        />
      ) : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <ScoreCard title="Mobile Performance" score={report.mobile_score} source="Lighthouse Lab Data" />
            <ScoreCard title="Desktop Performance" score={report.desktop_score} source="Lighthouse Lab Data" />
            <ScoreCard title="Accessibility (LH)" score={report.accessibility_score} source="Lighthouse Audit" />
            <ScoreCard title="Best Practices (LH)" score={report.best_practices_score} source="Lighthouse Audit" />
          </div>

          {/* Strategy Switcher & Lab Metrics */}
          <Card className="p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Badge tone="blue">LAB DATA</Badge>
                <span className="text-sm font-semibold text-white">Lighthouse Core Metrics</span>
              </div>
              <div className="flex items-center gap-1 bg-[#09090B] border border-[#242429] rounded-lg p-1">
                {['mobile', 'desktop'].map((s) => (
                  <button
                    key={s}
                    type="button"
                    onClick={() => setStrategy(s)}
                    className={`px-3 py-1 rounded-md text-xs font-medium capitalize ${
                      strategy === s ? 'bg-[#FF5500] text-white' : 'text-[#A1A1AA] hover:text-white'
                    }`}
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>

            {!activeData?.available ? (
              <p className="text-xs text-[#A1A1AA]">
                {activeData?.error || 'PageSpeed Lab Data unavailable for this strategy.'}
              </p>
            ) : (
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {Object.entries(metrics).map(([k, m]) => (
                  <div key={k} className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
                    <div className="text-[11px] text-[#63636E] uppercase">{k}</div>
                    <div className="text-base font-semibold text-white mt-0.5">
                      {m?.display_value || 'Not Available'}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>

          {/* CrUX Field Data */}
          <Card className="p-5 space-y-3">
            <div className="flex items-center gap-2">
              <Badge tone="purple">FIELD DATA</Badge>
              <span className="text-sm font-semibold text-white">
                Chrome UX Report (Real-User Experience)
              </span>
              {crux.scope && <Badge tone="neutral">Scope: {crux.scope}</Badge>}
            </div>

            {!crux.available ? (
              <p className="text-xs text-[#A1A1AA]">
                {crux.message || 'Not enough real-user data is available for this website.'}
              </p>
            ) : (
              <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
                {Object.entries(crux.metrics || {}).map(([k, val]) => (
                  <div key={k} className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
                    <div className="text-[11px] text-[#63636E] uppercase">{k} (p75)</div>
                    <div className="text-base font-semibold text-white mt-0.5">{val.p75 ?? 'N/A'}</div>
                    {val.good_ratio !== null && (
                      <div className="text-[11px] text-[#FF5500]">{val.good_ratio}% Good</div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </Card>

          {/* Opportunities */}
          {report.lighthouse_data?.opportunities?.length > 0 && (
            <Card className="p-5 space-y-3">
              <h4 className="text-sm font-semibold text-white">Lighthouse Opportunities</h4>
              <div className="space-y-2">
                {report.lighthouse_data.opportunities.map((op) => (
                  <div key={op.id} className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429] flex items-center justify-between gap-4">
                    <div>
                      <div className="text-xs font-semibold text-white">{op.title}</div>
                      <div className="text-[11px] text-[#A1A1AA]">{op.display_value}</div>
                    </div>
                    {op.overall_savings_ms && (
                      <Badge tone="signal">Save ~{Math.round(op.overall_savings_ms)}ms</Badge>
                    )}
                  </div>
                ))}
              </div>
            </Card>
          )}

          {/* Playwright Network Waterfall */}
          <Card className="p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h4 className="text-sm font-semibold text-white">
                  Browser Network Waterfall (Playwright Resource Timing)
                </h4>
                <p className="text-xs text-[#63636E]">
                  Requests: {diag.total_requests || waterfall.length} • Doc Load:{' '}
                  {diag.document_load_ms ? `${diag.document_load_ms}ms` : 'N/A'} • Third-Party:{' '}
                  {diag.third_party_requests ?? 0}
                </p>
              </div>
              <div className="flex flex-wrap gap-1">
                {WATERFALL_FILTERS.map((f) => (
                  <button
                    key={f.id}
                    type="button"
                    onClick={() => setWfFilter(f.id)}
                    className={`px-2.5 py-1 rounded-lg text-[11px] font-medium border ${
                      wfFilter === f.id
                        ? 'bg-[rgba(255,85,0,0.12)] border-[#FF5500] text-white'
                        : 'bg-[#0E0E11] border-[#242429] text-[#A1A1AA]'
                    }`}
                  >
                    {f.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="overflow-x-auto max-h-80">
              <table className="w-full text-left text-xs">
                <thead className="text-[#63636E] border-b border-[#242429]">
                  <tr>
                    <th className="py-2 pr-3">Resource</th>
                    <th className="py-2 px-2">Type</th>
                    <th className="py-2 px-2">Status</th>
                    <th className="py-2 px-2">Size</th>
                    <th className="py-2 pl-2">Duration</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#242429]">
                  {filteredWaterfall.slice(0, 60).map((r, i) => (
                    <tr key={i} className="hover:bg-[#1A1A1E]">
                      <td className="py-2 pr-3 font-mono text-white max-w-xs truncate">{r.url}</td>
                      <td className="py-2 px-2 text-[#A1A1AA]">{r.resource_type}</td>
                      <td className="py-2 px-2 text-[#A1A1AA]">{r.status ?? '—'}</td>
                      <td className="py-2 px-2 text-[#A1A1AA]">
                        {r.transfer_size ? `${(r.transfer_size / 1024).toFixed(1)} KB` : '0 B'}
                      </td>
                      <td className="py-2 pl-2 text-[#FF5500]">{r.duration_ms} ms</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
