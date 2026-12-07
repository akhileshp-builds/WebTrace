import React, { useEffect, useMemo, useState } from 'react';
import { Calendar as CalendarIcon, ChevronLeft, ChevronRight } from 'lucide-react';
import { getProviderMeta } from '../../utils/formatUtils';

const MONTH_NAMES = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December',
];

const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

export default function InteractiveCalendar({
  snapshots = [],
  selectedDate,
  onSelectDate,
  selectedYear,
}) {
  const availableYears = useMemo(() => {
    const years = new Set();
    snapshots.forEach((s) => {
      if (s.capture_date) years.add(Number(s.capture_date.slice(0, 4)));
    });
    if (years.size === 0) years.add(new Date().getFullYear());
    return Array.from(years).sort((a, b) => b - a);
  }, [snapshots]);

  const latestDate = snapshots[0]?.capture_date;
  const [viewYear, setViewYear] = useState(() =>
    latestDate ? Number(latestDate.slice(0, 4)) : new Date().getFullYear()
  );
  const [viewMonth, setViewMonth] = useState(() =>
    latestDate ? Number(latestDate.slice(5, 7)) - 1 : new Date().getMonth()
  );

  useEffect(() => {
    if (selectedYear) {
      setViewYear(selectedYear);
      const firstInYear = snapshots.find((s) => s.capture_date?.startsWith(String(selectedYear)));
      if (firstInYear) {
        setViewMonth(Number(firstInYear.capture_date.slice(5, 7)) - 1);
      }
    } else if (latestDate) {
      setViewYear(Number(latestDate.slice(0, 4)));
      setViewMonth(Number(latestDate.slice(5, 7)) - 1);
    }
  }, [selectedYear, latestDate]);

  // Group snapshots by YYYY-MM-DD
  const byDate = useMemo(() => {
    const map = {};
    snapshots.forEach((s) => {
      const key = s.capture_date;
      if (!key) return;
      if (!map[key]) map[key] = { count: 0, providers: new Set() };
      map[key].count += 1;
      map[key].providers.add(s.provider);
    });
    return map;
  }, [snapshots]);

  const firstDayOfMonth = new Date(viewYear, viewMonth, 1).getDay();
  const daysInMonth = new Date(viewYear, viewMonth + 1, 0).getDate();

  const cells = [];
  for (let i = 0; i < firstDayOfMonth; i++) cells.push(null);
  for (let d = 1; d <= daysInMonth; d++) cells.push(d);

  const prevMonth = () => {
    if (viewMonth === 0) {
      setViewMonth(11);
      setViewYear((y) => y - 1);
    } else {
      setViewMonth((m) => m - 1);
    }
  };

  const nextMonth = () => {
    if (viewMonth === 11) {
      setViewMonth(0);
      setViewYear((y) => y + 1);
    } else {
      setViewMonth((m) => m + 1);
    }
  };

  return (
    <div className="bg-[#121215] border border-[#242429] rounded-2xl p-4 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <CalendarIcon className="w-4 h-4 text-white" />
          <h3 className="text-sm font-semibold text-white">Capture Calendar</h3>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={prevMonth}
            aria-label="Previous month"
            className="p-1.5 rounded-lg bg-[#0E0E11] border border-[#242429] text-[#A1A1AA] hover:text-white"
          >
            <ChevronLeft className="w-3.5 h-3.5" />
          </button>

          <select
            value={viewMonth}
            onChange={(e) => setViewMonth(Number(e.target.value))}
            aria-label="Select month"
            className="bg-[#0E0E11] border border-[#242429] rounded-lg px-2 py-1 text-xs text-white focus:outline-none"
          >
            {MONTH_NAMES.map((m, idx) => (
              <option key={m} value={idx}>
                {m}
              </option>
            ))}
          </select>

          <select
            value={viewYear}
            onChange={(e) => setViewYear(Number(e.target.value))}
            aria-label="Select year"
            className="bg-[#0E0E11] border border-[#242429] rounded-lg px-2 py-1 text-xs text-white focus:outline-none"
          >
            {availableYears.map((y) => (
              <option key={y} value={y}>
                {y}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={nextMonth}
            aria-label="Next month"
            className="p-1.5 rounded-lg bg-[#0E0E11] border border-[#242429] text-[#A1A1AA] hover:text-white"
          >
            <ChevronRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      <div className="grid grid-cols-7 gap-1 text-center">
        {WEEKDAYS.map((wd) => (
          <div key={wd} className="text-[11px] font-medium text-[#63636E] py-1">
            {wd}
          </div>
        ))}
        {cells.map((day, idx) => {
          if (!day) {
            return <div key={`empty-${idx}`} className="h-12" />;
          }
          const mm = String(viewMonth + 1).padStart(2, '0');
          const dd = String(day).padStart(2, '0');
          const dateKey = `${viewYear}-${mm}-${dd}`;
          const info = byDate[dateKey];
          const isSelected = selectedDate === dateKey;

          return (
            <button
              key={dateKey}
              type="button"
              disabled={!info}
              onClick={() => onSelectDate(isSelected ? null : dateKey)}
              title={
                info
                  ? `${dateKey}: ${info.count} snapshot(s) from ${Array.from(info.providers).join(', ')}`
                  : `${dateKey}: No captures`
              }
              className={`h-12 rounded-xl border flex flex-col items-center justify-center gap-1 transition-all ${
                isSelected
                  ? 'bg-[rgba(255,85,0,0.18)] border-white text-white ring-1 ring-white/40'
                  : info
                  ? 'bg-[#0E0E11] border-[#242429] hover:border-[#FF5500] text-slate-100 cursor-pointer'
                  : 'bg-transparent border-transparent text-slate-600 cursor-default'
              }`}
            >
              <span className="text-xs font-medium">{day}</span>
              {info && (
                <div className="flex items-center gap-0.5">
                  {Array.from(info.providers).map((prov) => {
                    const meta = getProviderMeta(prov);
                    return <span key={prov} className={`w-1.5 h-1.5 rounded-full ${meta.dot}`} />;
                  })}
                  {info.count > 1 && (
                    <span className="text-[9px] text-[#A1A1AA] ml-0.5">{info.count}</span>
                  )}
                </div>
              )}
            </button>
          );
        })}
      </div>

      {/* Accessible Legend */}
      <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-[#242429] text-[11px] text-[#A1A1AA]">
        <div className="flex flex-wrap items-center gap-3">
          {['wayback', 'arquivo', 'commoncrawl', 'webtrace'].map((prov) => {
            const meta = getProviderMeta(prov);
            return (
              <span key={prov} className="inline-flex items-center gap-1.5">
                <span className={`w-2 h-2 rounded-full ${meta.dot}`} />
                <span>{meta.short}</span>
              </span>
            );
          })}
        </div>
        {selectedDate && (
          <button
            type="button"
            onClick={() => onSelectDate(null)}
            className="text-white hover:underline"
          >
            Clear date ({selectedDate})
          </button>
        )}
      </div>
    </div>
  );
}
