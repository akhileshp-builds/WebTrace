import React from 'react';
import { motion } from 'framer-motion';
import {
  Activity,
  Archive,
  Calendar,
  Compass,
  GitCompare,
  Layers,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import HeroSearchBar from '../components/search/HeroSearchBar';
import Card from '../components/common/Card';

const HOW_IT_WORKS = [
  {
    step: '01',
    title: 'Enter Any Domain or Inner Page',
    description:
      'Search a root domain like apple.com or a specific path like apple.com/pricing. WebTrace normalizes and validates every URL safely.',
    icon: Compass,
  },
  {
    step: '02',
    title: 'Query Multi-Source Archives',
    description:
      'Simultaneously discover historical snapshots across Wayback Machine, Arquivo.pt, and Common Crawl alongside live site status.',
    icon: Archive,
  },
  {
    step: '03',
    title: 'Capture, Compare & Monitor',
    description:
      'Build your own high-resolution WebTrace archive with Playwright, compare versions visually, and automate future change alerts.',
    icon: Activity,
  },
];

const CAPABILITIES = [
  {
    title: 'Website History Exploration',
    description:
      'Navigate decades of web design through an interactive chronological timeline and provider-coded capture calendar.',
    icon: Calendar,
  },
  {
    title: 'Inner-Page Discovery',
    description:
      'Uncover hidden pricing, product, and blog routes via CDX wildcards, sitemaps, and live link graphs—each with its own independent history.',
    icon: Layers,
  },
  {
    title: 'Compare Website Versions',
    description:
      'Inspect side-by-side layouts, drag-reveal screenshot sliders, and verified DOM/textual diffs between any two points in time.',
    icon: GitCompare,
  },
  {
    title: 'Monitor Website Changes',
    description:
      'Schedule hourly, daily, or weekly Celery workers to capture pages automatically, detect changes, and trigger instant notifications.',
    icon: Activity,
  },
  {
    title: 'AI-Powered Website Analysis',
    description:
      'Generate grounded Gemini change intelligence reports highlighting redesigns, navigation shifts, and pricing updates with real evidence.',
    icon: Sparkles,
  },
  {
    title: 'Strict Provenance & Security',
    description:
      'Clear separation between external archives, live fetches, and WebTrace captures—backed by SSRF network protection and sandboxed viewing.',
    icon: ShieldCheck,
  },
];

export default function HomePage() {
  return (
    <div className="wt-grid-bg">
      {/* Hero Section */}
      <section className="relative overflow-hidden pt-20 pb-24 px-4 sm:px-6">
        <div
          className="absolute top-0 left-1/2 -translate-x-1/2 w-[780px] h-[360px] blur-3xl pointer-events-none"
          style={{ background: 'radial-gradient(circle, rgba(255, 85, 0, 0.06) 0%, transparent 70%)' }}
        />

        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
          className="relative max-w-4xl mx-auto text-center space-y-6"
        >
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#121215] border border-[#242429] text-xs text-[#A1A1AA]">
            <span className="w-2 h-2 rounded-full bg-[#FF5500]" />
            <span>Multi-Source Web Archive & Live Change Intelligence</span>
          </div>

          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight text-white">
            Every Website Has a{' '}
            <span className="text-[#FF5500]">Story.</span>
          </h1>

          <p className="text-base sm:text-lg text-[#A1A1AA] max-w-2xl mx-auto leading-relaxed">
            Travel through time. Discover forgotten designs, explore website history, and see
            exactly how the web evolves.
          </p>

          <div className="pt-4">
            <HeroSearchBar />
          </div>
        </motion.div>
      </section>

      {/* How WebTrace Works */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-14">
        <div className="text-center max-w-2xl mx-auto mb-10">
          <h2 className="text-2xl font-semibold text-white">How WebTrace Works</h2>
          <p className="text-sm text-[#A1A1AA] mt-2">
            From historical archive discovery to continuous automated intelligence in three steps.
          </p>
        </div>
        <div className="grid md:grid-cols-3 gap-6">
          {HOW_IT_WORKS.map((item) => {
            const Icon = item.icon;
            return (
              <Card key={item.step} hover className="p-6 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="w-10 h-10 rounded-[10px] bg-[#121215] border border-[#242429] flex items-center justify-center">
                    <Icon className="w-5 h-5 text-[#FF5500]" />
                  </div>
                  <span className="px-2 py-0.5 rounded-md bg-[#121215] border border-[#242429] text-xs font-mono font-semibold text-[#FF5500]">
                    {item.step}
                  </span>
                </div>
                <h3 className="text-base font-semibold text-white">{item.title}</h3>
                <p className="text-sm text-[#A1A1AA] leading-relaxed">{item.description}</p>
              </Card>
            );
          })}
        </div>
      </section>

      {/* Feature Overview Grid */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-14">
        <div className="text-center max-w-2xl mx-auto mb-10">
          <h2 className="text-2xl font-semibold text-white">
            Built for Deep Web History & Change Intelligence
          </h2>
          <p className="text-sm text-[#A1A1AA] mt-2">
            Every capability is engineered around real archive APIs, headless browser captures, and
            verifiable diffs.
          </p>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {CAPABILITIES.map((cap) => {
            const Icon = cap.icon;
            return (
              <Card key={cap.title} hover className="p-6 space-y-3">
                <div className="w-9 h-9 rounded-[8px] bg-[#121215] border border-[#242429] flex items-center justify-center">
                  <Icon className="w-4 h-4 text-[#FF5500]" />
                </div>
                <h3 className="text-base font-semibold text-white">{cap.title}</h3>
                <p className="text-sm text-[#A1A1AA] leading-relaxed">{cap.description}</p>
              </Card>
            );
          })}
        </div>
      </section>
    </div>
  );
}
