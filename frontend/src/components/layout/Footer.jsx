import React from 'react';
import { Link } from 'react-router-dom';
import { Clock } from 'lucide-react';

export default function Footer() {
  return (
    <footer className="border-t border-[#1E1E22] bg-[#09090B] py-10 mt-16">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 flex flex-col md:flex-row items-center justify-between gap-6">
        <div className="flex items-center gap-2.5">
          <div className="w-7 h-7 rounded-[7px] bg-[#FF5500] flex items-center justify-center">
            <Clock className="w-3.5 h-3.5 text-white" />
          </div>
          <div>
            <span className="text-sm font-semibold text-white">
              Web<span className="text-[#FF5500]">Trace</span>
            </span>
            <p className="text-xs text-[#63636E]">Explore the Evolution of the Web.</p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-6 text-xs text-[#A1A1AA]">
          <Link to="/" className="hover:text-[#FF5500] transition-colors">
            Archive Explorer
          </Link>
          <Link to="/compare" className="hover:text-[#FF5500] transition-colors">
            Version Comparison
          </Link>
          <Link to="/monitoring" className="hover:text-[#FF5500] transition-colors">
            Live Monitoring
          </Link>
          <a
            href="https://web.archive.org/"
            target="_blank"
            rel="noreferrer"
            className="hover:text-white transition-colors"
          >
            Wayback Machine
          </a>
          <a
            href="https://arquivo.pt/"
            target="_blank"
            rel="noreferrer"
            className="hover:text-white transition-colors"
          >
            Arquivo.pt
          </a>
          <a
            href="https://commoncrawl.org/"
            target="_blank"
            rel="noreferrer"
            className="hover:text-white transition-colors"
          >
            Common Crawl
          </a>
        </div>

        <p className="text-xs text-[#63636E]">
          Publicly accessible web intelligence. Never fabricates historical data.
        </p>
      </div>
    </footer>
  );
}
