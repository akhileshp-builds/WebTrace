import React from 'react';
import { Archive } from 'lucide-react';

export default function EmptyState({
  icon: Icon = Archive,
  title,
  description,
  actions = null,
}) {
  return (
    <div className="flex flex-col items-center justify-center text-center py-12 px-6 bg-[#121215] border border-dashed border-[#242429] rounded-xl">
      <div className="w-12 h-12 rounded-xl bg-[#0E0E11] border border-[#242429] flex items-center justify-center mb-4">
        <Icon className="w-6 h-6 text-[#FF5500]" />
      </div>
      <h3 className="text-base font-semibold text-white mb-1.5">{title}</h3>
      {description && <p className="text-sm text-[#A1A1AA] max-w-md mb-5">{description}</p>}
      {actions && <div className="flex flex-wrap items-center justify-center gap-2.5">{actions}</div>}
    </div>
  );
}
