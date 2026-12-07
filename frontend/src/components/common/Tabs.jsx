import React from 'react';

export default function Tabs({ tabs, activeTab, onChange, className = '' }) {
  return (
    <div className={`flex items-center gap-1 border-b border-[#242429] overflow-x-auto ${className}`}>
      {tabs.map((tab) => {
        const Icon = tab.icon;
        const active = tab.id === activeTab;
        return (
          <button
            key={tab.id}
            type="button"
            onClick={() => onChange(tab.id)}
            className={`relative flex items-center gap-2 px-4 py-2.5 text-sm font-medium whitespace-nowrap transition-colors ${
              active ? 'text-white' : 'text-[#A1A1AA] hover:text-white'
            }`}
          >
            {Icon && <Icon className={`w-4 h-4 ${active ? 'text-[#FF5500]' : ''}`} />}
            <span>{tab.label}</span>
            {tab.count !== undefined && (
              <span className="px-1.5 py-0.5 text-[11px] rounded-md bg-[#0E0E11] border border-[#242429] text-[#A1A1AA]">
                {tab.count}
              </span>
            )}
            {active && (
              <span className="absolute bottom-0 left-0 right-0 h-0.5 bg-[#FF5500]" />
            )}
          </button>
        );
      })}
    </div>
  );
}
