import React, { useMemo, useState } from 'react';
import {
  Activity,
  ChevronDown,
  ChevronRight,
  Compass,
  FileText,
  Folder,
  Globe,
  Search,
} from 'lucide-react';
import Button from '../common/Button';
import Badge from '../common/Badge';
import { formatShortDate } from '../../utils/dateUtils';

const FILTERS = [
  { id: 'all', label: 'All Pages' },
  { id: 'with_archives', label: 'With Archives' },
  { id: 'without_archives', label: 'No Archives Yet' },
  { id: 'monitored', label: 'Monitored' },
];

const SOURCE_LABELS = {
  user_search: 'Direct Search',
  wayback: 'Wayback CDX',
  arquivo: 'Arquivo.pt',
  commoncrawl: 'Common Crawl',
  sitemap: 'Sitemap XML',
  robots: 'Robots.txt',
  playwright: 'Live Links',
};

export default function InnerPageExplorer({
  pages = [],
  selectedPage,
  onSelectPage,
  onDiscover,
  discovering = false,
}) {
  const [filter, setFilter] = useState('all');
  const [query, setQuery] = useState('');
  const [collapsedGroups, setCollapsedGroups] = useState({});

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return pages.filter((p) => {
      if (filter === 'with_archives' && !(p.snapshot_count > 0)) return false;
      if (filter === 'without_archives' && p.snapshot_count > 0) return false;
      if (filter === 'monitored' && !p.is_monitored) return false;
      if (q) {
        const matchPath = p.path.toLowerCase().includes(q);
        const matchTitle = (p.page_title || '').toLowerCase().includes(q);
        if (!matchPath && !matchTitle) return false;
      }
      return true;
    });
  }, [pages, filter, query]);

  const groupedTree = useMemo(() => {
    const groups = {};
    filtered.forEach((p) => {
      if (p.is_homepage || p.path === '/') {
        groups['__root__'] = groups['__root__'] || [];
        groups['__root__'].push(p);
        return;
      }
      const segments = p.path.split('/').filter(Boolean);
      const top = segments.length > 1 ? `/${segments[0]}` : '/ (Top-level)';
      groups[top] = groups[top] || [];
      groups[top].push(p);
    });
    return groups;
  }, [filtered]);

  const toggleGroup = (key) => {
    setCollapsedGroups((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  return (
    <div className="bg-[#121215] border border-[#242429] rounded-2xl overflow-hidden">
      <div className="p-4 border-b border-[#242429] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Compass className="w-4 h-4 text-white" />
            Inner-Page Explorer & Sitemap Tree
          </h3>
          <p className="text-xs text-[#A1A1AA] mt-0.5">
            Select any route to view its independent archive timeline and captures.
          </p>
        </div>
        <Button
          variant="secondary"
          size="sm"
          loading={discovering}
          onClick={onDiscover}
        >
          Discover Inner Pages
        </Button>
      </div>

      <div className="p-3 border-b border-[#242429] space-y-2.5 bg-[#09090B]/60">
        <div className="relative">
          <Search className="w-3.5 h-3.5 text-[#63636E] absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter discovered routes (e.g. /pricing, /blog)..."
            className="w-full pl-8 pr-3 py-1.5 text-xs bg-[#121215] border border-[#242429] rounded-lg text-white placeholder-[#63636E] focus:outline-none focus:border-white/60"
          />
        </div>
        <div className="flex flex-wrap gap-1.5">
          {FILTERS.map((f) => (
            <button
              key={f.id}
              type="button"
              onClick={() => setFilter(f.id)}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-medium transition-colors ${
                filter === f.id
                  ? 'bg-[rgba(255,85,0,0.12)] text-white border border-[rgba(255,85,0,0.4)]'
                  : 'bg-[#121215] text-[#A1A1AA] border border-[#242429] hover:text-white'
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>
      </div>

      <div className="max-h-[480px] overflow-y-auto p-2 space-y-1">
        {filtered.length === 0 ? (
          <div className="py-8 text-center text-xs text-[#63636E]">
            No routes match the current filter. Try running "Discover Inner Pages".
          </div>
        ) : (
          Object.entries(groupedTree).map(([groupKey, items]) => {
            if (groupKey === '__root__') {
              return items.map((page) => (
                <PageTreeRow
                  key={page.id}
                  page={page}
                  selected={selectedPage?.id === page.id}
                  onSelect={() => onSelectPage(page)}
                  isRoot
                />
              ));
            }
            const isCollapsed = !!collapsedGroups[groupKey];
            return (
              <div key={groupKey} className="space-y-0.5">
                <button
                  type="button"
                  onClick={() => toggleGroup(groupKey)}
                  className="w-full flex items-center gap-2 px-2.5 py-1.5 rounded-lg text-xs font-medium text-[#E4E4E7] hover:bg-slate-800/50"
                >
                  {isCollapsed ? (
                    <ChevronRight className="w-3.5 h-3.5 text-[#63636E]" />
                  ) : (
                    <ChevronDown className="w-3.5 h-3.5 text-[#63636E]" />
                  )}
                  <Folder className="w-3.5 h-3.5 text-white" />
                  <span>{groupKey}</span>
                  <span className="ml-auto text-[10px] text-[#63636E]">{items.length}</span>
                </button>
                {!isCollapsed && (
                  <div className="pl-4 space-y-0.5">
                    {items.map((page) => (
                      <PageTreeRow
                        key={page.id}
                        page={page}
                        selected={selectedPage?.id === page.id}
                        onSelect={() => onSelectPage(page)}
                      />
                    ))}
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}

function PageTreeRow({ page, selected, onSelect, isRoot = false }) {
  return (
    <button
      type="button"
      onClick={onSelect}
      className={`w-full text-left px-3 py-2 rounded-xl border transition-all ${
        selected
          ? 'bg-white/10 border-[rgba(255,85,0,0.4)] text-white'
          : 'bg-transparent border-transparent hover:bg-slate-800/50 text-[#E4E4E7]'
      }`}
    >
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          {isRoot ? (
            <Globe className="w-3.5 h-3.5 text-white shrink-0" />
          ) : (
            <FileText className="w-3.5 h-3.5 text-[#A1A1AA] shrink-0" />
          )}
          <span className="text-xs font-mono truncate">
            {isRoot ? '/ (Homepage)' : page.path}
          </span>
        </div>
        <div className="flex items-center gap-1.5 shrink-0">
          {page.is_monitored && (
            <Badge tone="emerald" className="text-[10px] px-1.5 py-0">
              <Activity className="w-2.5 h-2.5" />
              Live
            </Badge>
          )}
          <span
            className={`px-1.5 py-0.5 rounded text-[10px] font-medium ${
              page.snapshot_count > 0
                ? 'bg-[rgba(255,85,0,0.12)] text-white'
                : 'bg-slate-800 text-[#63636E]'
            }`}
          >
            {page.snapshot_count || 0}
          </span>
        </div>
      </div>

      <div className="flex items-center justify-between gap-2 mt-1 text-[10px] text-[#63636E] pl-5">
        <span className="truncate">
          {page.page_title || SOURCE_LABELS[page.discovery_source] || page.discovery_source}
        </span>
        {page.first_capture && (
          <span className="shrink-0">
            {formatShortDate(page.first_capture)} – {formatShortDate(page.latest_capture)}
          </span>
        )}
      </div>
    </button>
  );
}
