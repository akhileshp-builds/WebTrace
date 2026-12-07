import React from 'react';

const TONES = {
  neutral: 'bg-[#121215] text-[#A1A1AA] border-[#242429]',
  blue: 'bg-[rgba(255,85,0,0.12)] text-[#FF5500] border-[rgba(255,85,0,0.3)]',
  purple: 'bg-[#FF5500] text-white border-[#FF5500]',
  emerald: 'bg-[#1A1A1E] text-white border-[#3A3A42]',
  amber: 'bg-[#0E0E11] text-[#E4E4E7] border-[#242429] border-dashed',
  rose: 'bg-[rgba(255,85,0,0.12)] text-[#FF6A1A] border-[rgba(255,85,0,0.3)]',
  signal: 'bg-[rgba(255,85,0,0.12)] text-[#FF5500] border-[rgba(255,85,0,0.3)]',
};

export default function Badge({ children, tone = 'neutral', className = '' }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium border ${TONES[tone] || TONES.neutral
        } ${className}`}
    >
      {children}
    </span>
  );
}
