import React, { useMemo } from 'react';
import { ChevronLeft, ChevronRight, Clock } from 'lucide-react';

export default function TimelineBar({ snapshots = [], selectedYear, onSelectYear }) {
  const yearStats = useMemo(() => {
    const map = {};
    snapshots.forEach((s) => {
      if (!s.captured_at) return;
      const y = new Date(s.captured_at).getUTCFullYear();
      if (Number.isNaN(y)) return;
      if (!map[y]) map[y] = { year: y, count: 0, providers: new Set() };
      map[y].count += 1;
      map[y].providers.add(s.provider);
    });
    return Object.values(map).sort((a, b) => a.year - b.year);
  }, [snapshots]);

  if (yearStats.length === 0) return null;

  const currentIdx = yearStats.findIndex((y) => y.year === selectedYear);

  return (
    <div className="bg-[#121215] border border-[#242429] rounded-2xl p-4">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <Clock className="w-4 h-4 text-white" />
          <span className="text-xs font-semibold uppercase tracking-wider text-[#E4E4E7]">
            Chronological Timeline
          </span>
          <span className="text-xs text-[#63636E]">
            ({yearStats[0].year} → {yearStats[yearStats.length - 1].year})
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          {selectedYear && (
            <button
              type="button"
              onClick={() => onSelectYear(null)}
              className="px-2 py-1 rounded-lg text-[11px] bg-slate-800 text-[#E4E4E7] hover:text-white"
            >
              All Years
            </button>
          )}
          <button
            type="button"
            disabled={currentIdx <= 0}
            onClick={() => currentIdx > 0 && onSelectYear(yearStats[currentIdx - 1].year)}
            className="p-1 rounded-lg bg-[#0E0E11] border border-[#242429] text-[#A1A1AA] hover:text-white disabled:opacity-30"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
          <button
            type="button"
            disabled={currentIdx === -1 || currentIdx >= yearStats.length - 1}
            onClick={() =>
              currentIdx >= 0 &&
              currentIdx < yearStats.length - 1 &&
              onSelectYear(yearStats[currentIdx + 1].year)
            }
            className="p-1 rounded-lg bg-[#0E0E11] border border-[#242429] text-[#A1A1AA] hover:text-white disabled:opacity-30"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      </div>

      <div className="flex items-center gap-2 overflow-x-auto pb-1">
        {yearStats.map((item) => {
          const active = selectedYear === item.year;
          return (
            <button
              key={item.year}
              type="button"
              onClick={() => onSelectYear(active ? null : item.year)}
              className={`shrink-0 px-3 py-2 rounded-xl border text-left transition-all ${
                active
                  ? 'bg-gradient-to-br bg-[rgba(255,85,0,0.12)] border-[#FF5500] text-white'
                  : 'bg-[#0E0E11] border-[#242429] hover:border-[#242429] text-[#E4E4E7]'
              }`}
            >
              <div className="text-sm font-semibold">{item.year}</div>
              <div className="text-[11px] text-[#A1A1AA]">{item.count} captures</div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
