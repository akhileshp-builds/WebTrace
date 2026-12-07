import React from 'react';
import { Cpu, Globe, Play } from 'lucide-react';
import Button from '../common/Button';
import Card from '../common/Card';
import Badge from '../common/Badge';
import EmptyState from '../common/EmptyState';

export default function TechnologyPanel({ profile, loading, onRun }) {
  const techs = profile?.detected_technologies || [];
  const intel = profile?.domain_intelligence || {};
  const dns = intel.dns || {};
  const rdap = intel.rdap || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-white">
            Technology Stack &amp; Domain Infrastructure Intelligence
          </h3>
          <p className="text-xs text-[#A1A1AA]">
            Evidence-backed stack detection alongside DNS, RDAP registration, and CDN indicators.
          </p>
        </div>
        <Button size="sm" loading={loading} onClick={onRun}>
          <Play className="w-3.5 h-3.5" />
          Detect Stack &amp; DNS
        </Button>
      </div>

      {!profile ? (
        <EmptyState
          icon={Cpu}
          title="No technology profile detected yet"
          description="Analyze HTML/JS/CSS patterns, response headers, DNS records, and RDAP registration data."
          actions={<Button onClick={onRun} loading={loading}>Detect Stack &amp; DNS</Button>}
        />
      ) : (
        <>
          <Card className="p-5 space-y-4">
            <h4 className="text-sm font-semibold text-white">
              Detected Technologies ({techs.length})
            </h4>
            {techs.length === 0 ? (
              <p className="text-xs text-[#63636E]">No known frontend/CMS signatures matched.</p>
            ) : (
              <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
                {techs.map((t, idx) => (
                  <div key={idx} className="p-3.5 rounded-xl bg-[#0E0E11] border border-[#242429] space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-semibold text-white">{t.name}</span>
                      <Badge tone={t.confidence === 'High' ? 'signal' : 'neutral'}>
                        {t.confidence}
                      </Badge>
                    </div>
                    <div className="text-[11px] text-[#FF5500]">{t.category}</div>
                    <div className="text-[11px] text-[#A1A1AA]">{t.evidence}</div>
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card className="p-5 space-y-4">
            <h4 className="text-sm font-semibold text-white flex items-center gap-2">
              <Globe className="w-4 h-4 text-[#FF5500]" />
              Domain &amp; Infrastructure Intelligence
            </h4>
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
              <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
                <div className="text-[#63636E]">Public IPv4 (A)</div>
                <div className="text-white font-mono mt-1">{(dns.A || []).join(', ') || 'Not Available'}</div>
              </div>
              <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
                <div className="text-[#63636E]">Registrar (RDAP)</div>
                <div className="text-white mt-1">{rdap.registrar || rdap.note || 'Not Available'}</div>
              </div>
              <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
                <div className="text-[#63636E]">CDN / Edge Indicators</div>
                <div className="text-white mt-1">{(intel.cdn_indicators || []).join(', ') || 'None detected'}</div>
              </div>
              <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
                <div className="text-[#63636E]">Nameservers (NS)</div>
                <div className="text-[#A1A1AA] font-mono mt-1 break-words">{(dns.NS || []).join(', ') || '—'}</div>
              </div>
              <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
                <div className="text-[#63636E]">Registration / Expiry</div>
                <div className="text-[#A1A1AA] mt-1">
                  {rdap.registration_date ? rdap.registration_date.slice(0, 10) : '—'} →{' '}
                  {rdap.expiration_date ? rdap.expiration_date.slice(0, 10) : '—'}
                </div>
              </div>
              <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
                <div className="text-[#63636E]">Server Header</div>
                <div className="text-white font-mono mt-1">{intel.server_header || 'Not disclosed'}</div>
              </div>
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
