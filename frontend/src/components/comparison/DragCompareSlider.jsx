import React, { useRef, useState } from 'react';
import { MoveHorizontal, RotateCcw } from 'lucide-react';
import Button from '../common/Button';
import { formatDateTime } from '../../utils/dateUtils';

export default function DragCompareSlider({ snapshotA, snapshotB }) {
  const [position, setPosition] = useState(50);
  const containerRef = useRef(null);

  const imgA = snapshotA?.screenshot_url;
  const imgB = snapshotB?.screenshot_url;

  const updateFromClientX = (clientX) => {
    if (!containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    const pct = ((clientX - rect.left) / rect.width) * 100;
    setPosition(Math.max(0, Math.min(100, pct)));
  };

  if (!imgA || !imgB) {
    return (
      <div className="p-10 text-center bg-[#121215] border border-dashed border-[#242429] rounded-2xl">
        <p className="text-sm text-[#E4E4E7] font-medium">
          Drag slider requires captured screenshots for both snapshots.
        </p>
        <p className="text-xs text-[#63636E] mt-1">
          Use "Capture Now" on a page to create WebTrace screenshots, or switch to Side-by-Side / Difference Report modes.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#A1A1AA]">
        <div className="flex items-center gap-4">
          <span>
            Left (Before): <strong className="text-white">{formatDateTime(snapshotA.captured_at)}</strong>
          </span>
          <span>
            Right (After): <strong className="text-white">{formatDateTime(snapshotB.captured_at)}</strong>
          </span>
        </div>
        <Button variant="secondary" size="sm" onClick={() => setPosition(50)}>
          <RotateCcw className="w-3.5 h-3.5" />
          Reset (50%)
        </Button>
      </div>

      <div
        ref={containerRef}
        onMouseMove={(e) => {
          if (e.buttons === 1) updateFromClientX(e.clientX);
        }}
        onTouchMove={(e) => {
          if (e.touches[0]) updateFromClientX(e.touches[0].clientX);
        }}
        onClick={(e) => updateFromClientX(e.clientX)}
        className="relative w-full h-[540px] bg-[#09090B] border border-[#242429] rounded-2xl overflow-hidden select-none cursor-ew-resize"
      >
        {/* Right / New Screenshot */}
        <img
          src={imgB}
          alt="After snapshot"
          className="absolute inset-0 w-full h-full object-contain object-top"
          draggable={false}
        />

        {/* Left / Old Screenshot clipped */}
        <div
          className="absolute inset-0 overflow-hidden"
          style={{ clipPath: `inset(0 ${100 - position}% 0 0)` }}
        >
          <img
            src={imgA}
            alt="Before snapshot"
            className="w-full h-full object-contain object-top"
            draggable={false}
          />
        </div>

        {/* Vertical Divider */}
        <div
          className="absolute top-0 bottom-0 w-0.5 bg-[#FF5500] shadow-[0_0_12px_rgba(255,85,0,0.8)]"
          style={{ left: `${position}%` }}
        >
          <div className="absolute top-1/2 -translate-x-1/2 -translate-y-1/2 w-9 h-9 rounded-full bg-[#FF5500] border-2 border-white shadow-xl flex items-center justify-center">
            <MoveHorizontal className="w-4 h-4 text-white" />
          </div>
        </div>
      </div>

      <input
        type="range"
        min={0}
        max={100}
        value={Math.round(position)}
        onChange={(e) => setPosition(Number(e.target.value))}
        aria-label="Comparison slider position"
        className="w-full accent-[#FF5500]"
      />
    </div>
  );
}
