import React, { useState } from 'react';
import { Network, Play, Smartphone } from 'lucide-react';
import Button from '../common/Button';
import Card from '../common/Card';
import Badge from '../common/Badge';
import EmptyState from '../common/EmptyState';

export default function CrawlerMobilePanel({
  crawlJob,
  mobileReport,
  crawling,
  checkingMobile,
  onStartCrawl,
  onCheckMobile,
}) {
  const [search, setSearch] = useState('');
  const pages = (crawlJob?.results || []).filter((p) =>
    !search.trim() ||
    p.path.toLowerCase().includes(search.toLowerCase()) ||
    (p.title || '').toLowerCase().includes(search.toLowerCase())
  );
  const summary = crawlJob?.summary || {};
  const mMetrics = mobileReport?.metrics || {};

  return (
    <div className="space-y-8">
      {/* Website Crawler Section */}
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-base font-semibold text-white">
              Internal Website Crawler &amp; Link Analyzer
            </h3>
            <p className="text-xs text-[#A1A1AA]">
              Respects robots.txt to audit internal links, status codes, duplicate titles, and missing H1/alt tags.
            </p>
          </div>
          <Button size="sm" loading={crawling} onClick={onStartCrawl}>
            <Play className="w-3.5 h-3.5" />
            Run Site Crawl
          </Button>
        </div>

        {!crawlJob ? (
          <EmptyState
            icon={Network}
            title="No crawl results yet"
            description="Crawl internal routes to inspect HTTP status codes, link counts, duplicate metadata, and missing H1s."
            actions={<Button onClick={onStartCrawl} loading={crawling}>Start Site Crawl</Button>}
          />
        ) : (
          <Card className="p-5 space-y-4">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
                <div className="text-xs text-[#63636E]">Pages Crawled</div>
                <div className="text-xl font-bold text-white">{summary.pages_crawled || 0}</div>
              </div>
              <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
                <div className="text-xs text-[#63636E]">Internal Links</div>
                <div className="text-xl font-bold text-white">{summary.total_internal_links || 0}</div>
              </div>
              <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
                <div className="text-xs text-[#63636E]">Broken Links</div>
                <div className="text-xl font-bold text-[#FF5500]">{summary.broken_links?.length || 0}</div>
              </div>
              <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
                <div className="text-xs text-[#63636E]">Missing H1 Pages</div>
                <div className="text-xl font-bold text-white">{summary.missing_h1_pages?.length || 0}</div>
              </div>
            </div>

            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter crawled pages by path or title..."
              className="w-full bg-[#0E0E11] border border-[#242429] rounded-xl px-3 py-2 text-xs text-white placeholder-[#63636E] focus:outline-none focus:border-[#FF5500]"
            />

            <div className="overflow-x-auto max-h-72">
              <table className="w-full text-left text-xs">
                <thead className="text-[#63636E] border-b border-[#242429]">
                  <tr>
                    <th className="py-2 pr-3">Path</th>
                    <th className="py-2 px-2">Status</th>
                    <th className="py-2 px-2">Title</th>
                    <th className="py-2 px-2">H1</th>
                    <th className="py-2 pl-2">Depth</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#242429]">
                  {pages.map((p, i) => (
                    <tr key={i} className="hover:bg-[#1A1A1E]">
                      <td className="py-2 pr-3 font-mono text-white">{p.path}</td>
                      <td className="py-2 px-2">
                        <Badge tone={p.status_code < 400 ? 'emerald' : 'rose'}>{p.status_code}</Badge>
                      </td>
                      <td className="py-2 px-2 text-[#A1A1AA] max-w-xs truncate">{p.title || '—'}</td>
                      <td className="py-2 px-2 text-[#A1A1AA]">{p.h1_count}</td>
                      <td className="py-2 pl-2 text-[#63636E]">{p.depth}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        )}
      </div>

      {/* Mobile Responsiveness Section */}
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-base font-semibold text-white">
              Mobile Responsiveness &amp; Viewport Comparison
            </h3>
            <p className="text-xs text-[#A1A1AA]">
              Playwright Desktop (1440×900) vs Mobile (390×844) screenshot &amp; overflow check.
            </p>
          </div>
          <Button variant="secondary" size="sm" loading={checkingMobile} onClick={onCheckMobile}>
            <Smartphone className="w-3.5 h-3.5" />
            Check Mobile Experience
          </Button>
        </div>

        {mobileReport && (
          <Card className="p-5 space-y-4">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
                <div className="text-[#63636E]">Viewport Meta</div>
                <div className="text-white font-semibold mt-1">
                  {mMetrics.has_viewport_meta ? 'Configured' : 'Missing'}
                </div>
              </div>
              <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
                <div className="text-[#63636E]">Horizontal Overflow</div>
                <div className="text-white font-semibold mt-1">
                  {mMetrics.horizontal_overflow ? 'Detected' : 'None'}
                </div>
              </div>
              <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
                <div className="text-[#63636E]">Body Font Size</div>
                <div className="text-white font-semibold mt-1">
                  {mMetrics.body_font_size_px ? `${mMetrics.body_font_size_px}px` : '—'}
                </div>
              </div>
              <div className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429]">
                <div className="text-[#63636E]">Small Touch Targets</div>
                <div className="text-[#FF5500] font-semibold mt-1">
                  {mMetrics.small_touch_targets ?? 0}
                </div>
              </div>
            </div>

            <div className="grid md:grid-cols-2 gap-4">
              {mobileReport.desktop_screenshot_url && (
                <div className="space-y-2">
                  <div className="text-xs text-[#A1A1AA]">Desktop (1440×900)</div>
                  <img
                    src={mobileReport.desktop_screenshot_url}
                    alt="Desktop preview"
                    className="w-full rounded-xl border border-[#242429]"
                  />
                </div>
              )}
              {mobileReport.mobile_screenshot_url && (
                <div className="space-y-2">
                  <div className="text-xs text-[#A1A1AA]">Mobile (390×844)</div>
                  <img
                    src={mobileReport.mobile_screenshot_url}
                    alt="Mobile preview"
                    className="max-w-[320px] rounded-xl border border-[#242429]"
                  />
                </div>
              )}
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}
