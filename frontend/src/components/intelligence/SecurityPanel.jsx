import React from 'react';
import { CheckCircle2, Lock, Play, ShieldAlert } from 'lucide-react';
import Button from '../common/Button';
import Card from '../common/Card';
import Badge from '../common/Badge';
import EmptyState from '../common/EmptyState';
import ScoreCard from './ScoreCard';

export default function SecurityPanel({ report, loading, onRun }) {
  const headers = report?.security_headers || {};
  const tls = report?.tls_data || {};
  const dns = report?.dns_data || {};
  const audit = report?.audit_results || {};
  const cookies = report?.cookie_audit || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-white">
            Security Headers, TLS &amp; Email DNS Configuration
          </h3>
          <p className="text-xs text-[#A1A1AA]">
            Passive analysis of publicly observable HTTP headers, TLS validity, cookies, and SPF/DMARC.
          </p>
        </div>
        <Button size="sm" loading={loading} onClick={onRun}>
          <Play className="w-3.5 h-3.5" />
          Run Security Scan
        </Button>
      </div>

      {!report ? (
        <EmptyState
          icon={Lock}
          title="No security configuration scan yet"
          description="Inspect HSTS, CSP, X-Frame-Options, TLS certificate expiry, cookie flags, and SPF/DMARC records."
          actions={<Button onClick={onRun} loading={loading}>Run Security Scan</Button>}
        />
      ) : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <ScoreCard title="Security Score" score={report.score} source="Headers + TLS + Email DNS" />
            <Card className="p-4">
              <div className="text-xs text-[#A1A1AA]">TLS Certificate</div>
              <div className="text-lg font-bold text-white mt-1">
                {tls.valid ? 'Valid' : 'Unavailable'}
              </div>
              <div className="text-[11px] text-[#63636E]">
                {tls.days_remaining !== undefined && tls.days_remaining !== null
                  ? `${tls.days_remaining} days remaining`
                  : tls.issuer || '—'}
              </div>
            </Card>
            <Card className="p-4">
              <div className="text-xs text-[#A1A1AA]">HTTPS Redirect</div>
              <div className="text-lg font-bold text-white mt-1">
                {audit.http_redirects_to_https ? 'Enforced' : 'Not Detected'}
              </div>
              <div className="text-[11px] text-[#63636E]">
                Mixed content: {audit.mixed_content?.length || 0}
              </div>
            </Card>
            <Card className="p-4">
              <div className="text-xs text-[#A1A1AA]">Email DNS</div>
              <div className="text-sm font-semibold text-white mt-1">
                SPF: {dns.spf_present ? 'Yes' : 'No'} • DMARC: {dns.dmarc_present ? 'Yes' : 'No'}
              </div>
              <div className="text-[11px] text-[#63636E]">
                MX records: {dns.mx_records?.length || 0}
              </div>
            </Card>
          </div>

          <Card className="p-5 space-y-3">
            <h4 className="text-sm font-semibold text-white">HTTP Security Headers</h4>
            <div className="divide-y divide-[#242429]">
              {Object.entries(headers).map(([name, info]) => (
                <div key={name} className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div className="flex items-start gap-2.5">
                    {info.present ? (
                      <CheckCircle2 className="w-4 h-4 text-white shrink-0 mt-0.5" />
                    ) : (
                      <ShieldAlert className="w-4 h-4 text-[#FF5500] shrink-0 mt-0.5" />
                    )}
                    <div>
                      <div className="text-xs font-mono font-semibold text-white">{name}</div>
                      <div className="text-[11px] text-[#A1A1AA]">{info.description}</div>
                    </div>
                  </div>
                  <Badge tone={info.present ? 'emerald' : 'rose'}>
                    {info.present ? 'Configured' : 'Missing'}
                  </Badge>
                </div>
              ))}
            </div>
          </Card>

          {cookies.length > 0 && (
            <Card className="p-5 space-y-3">
              <h4 className="text-sm font-semibold text-white">Observed Cookie Flags</h4>
              <div className="flex flex-wrap gap-2">
                {cookies.map((c, idx) => (
                  <div key={idx} className="px-3 py-2 rounded-xl bg-[#0E0E11] border border-[#242429] text-xs">
                    <span className="font-mono text-white">{c.name}</span>
                    <span className="text-[#63636E] ml-2">
                      Secure: {c.secure ? 'Yes' : 'No'} • HttpOnly: {c.http_only ? 'Yes' : 'No'} • SameSite: {c.same_site}
                    </span>
                  </div>
                ))}
              </div>
            </Card>
          )}

          {audit.disclaimer && (
            <p className="text-xs text-[#63636E]">{audit.disclaimer}</p>
          )}
        </>
      )}
    </div>
  );
}
