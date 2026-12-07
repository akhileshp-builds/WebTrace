import React, { useEffect, useState } from 'react';
import { AlertTriangle, ExternalLink, RotateCcw, Shield } from 'lucide-react';
import Button from '../common/Button';

const STATUS_MESSAGES = [
  'Connecting to archive source...',
  'Fetching historical snapshot...',
  'Rendering sandboxed preview...',
];

export default function SandboxedIframePreview({
  src,
  viewportWidth = '100%',
  originalArchiveUrl = '',
  timeoutMs = 20000,
}) {
  const [embedState, setEmbedState] = useState('loading');
  const [statusIndex, setStatusIndex] = useState(0);
  const [retryKey, setRetryKey] = useState(0);

  // Reset state whenever src or retryKey changes
  useEffect(() => {
    setEmbedState('loading');
    setStatusIndex(0);
  }, [src, retryKey]);

  // Cycle status messages every 2.5s while loading
  useEffect(() => {
    if (embedState !== 'loading') return undefined;
    const interval = setInterval(() => {
      setStatusIndex((prev) => (prev + 1) % STATUS_MESSAGES.length);
    }, 2500);
    return () => clearInterval(interval);
  }, [embedState]);

  // Timeout fallback for silent X-Frame-Options / CSP blocks or stalled archives
  useEffect(() => {
    if (embedState !== 'loading') return undefined;
    const timer = setTimeout(() => {
      setEmbedState((current) => (current === 'loading' ? 'timeout_or_blocked' : current));
    }, timeoutMs);
    return () => clearTimeout(timer);
  }, [embedState, timeoutMs, src, retryKey]);

  const handleRetry = () => {
    setEmbedState('loading');
    setStatusIndex(0);
    setRetryKey((k) => k + 1);
  };

  const externalTarget = originalArchiveUrl || src;

  return (
    <div
      style={{ width: viewportWidth, maxWidth: '100%' }}
      className="relative h-[620px] rounded-lg border border-[#242429] bg-[#0B0D10] overflow-hidden transition-all duration-200"
    >
      {/* Sandboxed Iframe (kept mounted during loading so onLoad can fire) */}
      {embedState !== 'timeout_or_blocked' && (
        <iframe
          key={`${src}-${retryKey}`}
          title="Sandboxed Snapshot Viewer"
          sandbox=""
          src={src}
          onLoad={() => setEmbedState('loaded')}
          onError={() => setEmbedState('timeout_or_blocked')}
          className={`w-full h-full bg-white transition-opacity duration-300 ${
            embedState === 'loaded' ? 'opacity-100' : 'opacity-0'
          }`}
        />
      )}

      {/* Animated Preloader Overlay */}
      <div
        aria-hidden={embedState === 'loaded'}
        className={`absolute inset-0 z-10 flex flex-col items-center justify-center p-6 bg-[#0B0D10] transition-opacity duration-300 ${
          embedState === 'loading'
            ? 'opacity-100 pointer-events-auto'
            : 'opacity-0 pointer-events-none'
        }`}
      >
        <div className="w-full max-w-md space-y-6">
          {/* Radar / Orbital Ring */}
          <div className="relative w-16 h-16 mx-auto flex items-center justify-center">
            <span className="absolute inset-0 rounded-full border border-[#FF5500]/30 animate-ping" />
            <span className="absolute inset-1 rounded-full border-2 border-transparent border-t-[#FF5500] border-r-[#FF5500]/50 animate-spin" />
            <span className="w-8 h-8 rounded-full bg-[#13161C] border border-[#242429] flex items-center justify-center">
              <Shield className="w-4 h-4 text-[#FF5500]" />
            </span>
          </div>

          {/* Browser Wireframe Skeleton with Shimmer */}
          <div className="rounded-xl border border-[#242429] bg-[#13161C] p-3 space-y-2.5">
            <div className="flex items-center gap-1.5 pb-2 border-b border-[#242429]">
              <span className="w-2 h-2 rounded-full bg-[#FF5500]/70" />
              <span className="w-2 h-2 rounded-full bg-[#242429]" />
              <span className="w-2 h-2 rounded-full bg-[#242429]" />
              <div className="ml-2 h-2.5 flex-1 rounded bg-[#0B0D10] wt-shimmer-bar" />
            </div>
            <div className="h-4 w-2/3 rounded bg-[#0B0D10] wt-shimmer-bar" />
            <div className="h-16 w-full rounded bg-[#0B0D10] wt-shimmer-bar" />
            <div className="grid grid-cols-3 gap-2">
              <div className="h-10 rounded bg-[#0B0D10] wt-shimmer-bar" />
              <div className="h-10 rounded bg-[#0B0D10] wt-shimmer-bar" />
              <div className="h-10 rounded bg-[#0B0D10] wt-shimmer-bar" />
            </div>
          </div>

          {/* Cycling Status Text */}
          <div className="text-center space-y-1">
            <p className="text-sm font-medium text-white transition-opacity duration-200">
              {STATUS_MESSAGES[statusIndex]}
            </p>
            <p className="text-xs text-[#63636E]">
              Isolated sandboxed preview • Scripts &amp; cookies disabled
            </p>
          </div>
        </div>
      </div>

      {/* Timeout or Blocked Embed Fallback Card */}
      {embedState === 'timeout_or_blocked' && (
        <div className="absolute inset-0 z-20 flex items-center justify-center p-6 bg-[#0B0D10]">
          <div className="w-full max-w-md rounded-xl border border-[#242429] bg-[#13161C] p-6 text-center space-y-4">
            <div className="w-12 h-12 rounded-xl bg-[rgba(255,85,0,0.12)] border border-[rgba(255,85,0,0.3)] flex items-center justify-center mx-auto">
              <AlertTriangle className="w-6 h-6 text-[#FF5500]" />
            </div>

            <div className="space-y-1.5">
              <h3 className="text-base font-semibold text-white">
                Preview Blocked or Timed Out
              </h3>
              <p className="text-xs text-[#A1A1AA] leading-relaxed">
                This archive source is taking too long to respond or restricts embedded framing via{' '}
                <span className="font-mono text-white">X-Frame-Options</span> /{' '}
                <span className="font-mono text-white">Content-Security-Policy</span>.
              </p>
            </div>

            <div className="flex flex-wrap items-center justify-center gap-2.5 pt-2">
              {externalTarget && (
                <a href={externalTarget} target="_blank" rel="noreferrer">
                  <Button variant="primary" size="sm">
                    Open Original Snapshot
                    <ExternalLink className="w-3.5 h-3.5" />
                  </Button>
                </a>
              )}
              <Button variant="secondary" size="sm" onClick={handleRetry}>
                <RotateCcw className="w-3.5 h-3.5" />
                Retry Preview
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
