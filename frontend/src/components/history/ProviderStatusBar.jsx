import React from 'react';
import { AlertCircle, CheckCircle2, ExternalLink } from 'lucide-react';
import { getProviderMeta } from '../../utils/formatUtils';

export default function ProviderStatusBar({ providerStatuses = {}, externalLinks = [] }) {
  const entries = Object.values(providerStatuses);
  if (entries.length === 0 && externalLinks.length === 0) return null;

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 bg-[#121215] border border-[#242429] rounded-2xl">
      <div className="flex flex-wrap items-center gap-2.5">
        <span className="text-xs font-medium text-[#A1A1AA]">Archive Sources:</span>
        {entries.map((p) => {
          const meta = getProviderMeta(p.provider);
          const ok = p.status === 'ok';
          return (
            <div
              key={p.provider}
              title={p.message}
              className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border text-xs ${
                ok ? meta.bg : 'bg-[rgba(255,85,0,0.12)] border-[rgba(255,85,0,0.3)] text-[#FF5500]'
              }`}
            >
              {ok ? (
                <CheckCircle2 className={`w-3.5 h-3.5 ${meta.color}`} />
              ) : (
                <AlertCircle className="w-3.5 h-3.5 text-neutral-300" />
              )}
              <span className="font-medium text-slate-100">{meta.label}</span>
              <span className="text-[#A1A1AA]">
                {ok ? `(${p.count})` : 'Unavailable'}
              </span>
            </div>
          );
        })}
      </div>

      {externalLinks.length > 0 && (
        <div className="flex items-center gap-2 text-xs">
          <span className="text-[#63636E]">External Lookup:</span>
          {externalLinks.map((lnk) => (
            <a
              key={lnk.id}
              href={lnk.url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-slate-800/70 hover:bg-slate-800 text-[#E4E4E7] hover:text-white border border-[#242429] transition-colors"
            >
              <span>{lnk.name}</span>
              <ExternalLink className="w-3 h-3" />
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
