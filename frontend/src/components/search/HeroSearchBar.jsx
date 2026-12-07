import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Clock, Globe, Loader2, Search, Sparkles } from 'lucide-react';
import { validateAndNormalizeInput } from '../../utils/urlUtils';
import { websiteService } from '../../services/websiteService';

const EXAMPLE_SITES = [
  { label: 'apple.com', url: 'apple.com', type: 'Domain' },
  { label: 'google.com', url: 'google.com', type: 'Domain' },
  { label: 'amazon.com', url: 'amazon.com', type: 'Domain' },
  { label: 'example.com/pricing', url: 'example.com/pricing', type: 'Inner Page' },
  { label: 'example.com/about', url: 'example.com/about', type: 'Inner Page' },
  { label: 'example.com/blog/article', url: 'example.com/blog/article', type: 'Inner Page' },
];

export default function HeroSearchBar({ compact = false, initialValue = '' }) {
  const [input, setInput] = useState(initialValue);
  const [scanMode, setScanMode] = useState('quick');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [recentSearches, setRecentSearches] = useState([]);
  const submittingRef = useRef(false);
  const navigate = useNavigate();

  useEffect(() => {
    websiteService
      .getRecentSearches()
      .then((data) => setRecentSearches(data.searches || []))
      .catch(() => { });
  }, []);

  const submitSearch = async (rawValue) => {
    if (submittingRef.current) return;
    const candidate = rawValue ?? input;
    const check = validateAndNormalizeInput(candidate);
    if (!check.valid) {
      setError(check.error);
      return;
    }

    setError('');
    setLoading(true);
    submittingRef.current = true;

    try {
      const res = await websiteService.searchWebsite(check.normalizedUrl);
      const websiteId = res.website?.id;
      const pageId = res.selected_path?.id;
      if (websiteId) {
        navigate(
          `/explore/${websiteId}?${pageId ? `page=${pageId}&` : ''}mode=${scanMode}`,
          { state: { initialSearchResult: res, scanMode } }
        );
      }
    } catch (err) {
      const apiMsg = err.response?.data?.message || err.response?.data?.detail;
      if (apiMsg) {
        setError(apiMsg);
      } else if (err.code === 'ECONNABORTED') {
        setError('Archive search timed out. Please try again.');
      } else if (!err.response || err.response.status >= 500) {
        setError('Cannot reach WebTrace backend API (127.0.0.1:8000). Ensure the Django server is running.');
      } else {
        setError('Unable to search that URL right now. Please verify the domain and try again.');
      }
    } finally {
      setLoading(false);
      submittingRef.current = false;
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    submitSearch();
  };

  return (
    <div className="w-full max-w-3xl mx-auto">
      <form onSubmit={handleSubmit}>
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2 p-2 bg-[#0E0E11] border border-[#27272A] focus-within:border-[#FF5500] focus-within:shadow-[0_0_0_3px_rgba(255,85,0,0.15)] rounded-[12px] transition-all duration-150">
          <div className="flex items-center flex-1 gap-3 px-3">
            <Search className="w-5 h-5 text-[#63636E] shrink-0" />
            <input
              type="text"
              value={input}
              onChange={(e) => {
                setInput(e.target.value);
                if (error) setError('');
              }}
              placeholder="Enter any website URL (e.g. apple.com)"
              aria-label="Website URL"
              disabled={loading}
              className="w-full bg-transparent text-white placeholder-[#63636E] text-sm sm:text-base py-2.5 focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-[9px] bg-[#FF5500] hover:bg-[#FF6A1A] active:bg-[#E04800] text-white text-sm font-semibold hover:shadow-[0_4px_20px_rgba(255,85,0,0.25)] transition-all duration-150 disabled:opacity-60 shrink-0"
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Analyzing...</span>
              </>
            ) : (
              <>
                <span>Analyze Website</span>
                <ArrowRight className="w-4 h-4" />
              </>
            )}
          </button>
        </div>
      </form>

      {!compact && (
        <div className="mt-3 flex flex-wrap items-center justify-center gap-2">
          {[
            { id: 'quick', label: 'Quick Website Overview' },
            { id: 'complete', label: 'Complete Website Intelligence Report' },
          ].map((m) => (
            <button
              key={m.id}
              type="button"
              onClick={() => setScanMode(m.id)}
              className={`px-3 py-1 rounded-full text-xs font-medium border transition-colors ${
                scanMode === m.id
                  ? 'bg-[rgba(255,85,0,0.12)] border-[rgba(255,85,0,0.35)] text-white'
                  : 'bg-[#121215] border-[#242429] text-[#A1A1AA] hover:text-white'
              }`}
            >
              {m.label}
            </button>
          ))}
        </div>
      )}

      {error && (
        <p className="mt-2.5 text-xs sm:text-sm text-[#FF5500] text-left px-2">{error}</p>
      )}

      {!compact && (
        <div className="mt-5 space-y-3">
          <div className="flex flex-wrap items-center justify-center gap-2">
            <span className="inline-flex items-center gap-1 text-xs text-[#63636E] mr-1">
              <Sparkles className="w-3.5 h-3.5 text-[#FF5500]" />
              Examples:
            </span>
            {EXAMPLE_SITES.map((item) => (
              <button
                key={item.url}
                type="button"
                disabled={loading}
                onClick={() => {
                  setInput(item.url);
                  submitSearch(item.url);
                }}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-[8px] bg-[#121215] border border-[#242429] hover:border-[#FF5500] text-xs text-[#E4E4E7] hover:text-white hover:shadow-[0_2px_10px_rgba(0,0,0,0.35)] transition-all duration-150"
              >
                <Globe className="w-3 h-3 text-[#FF5500]" />
                <span>{item.label}</span>
              </button>
            ))}
          </div>

          {recentSearches.length > 0 && (
            <div className="flex flex-wrap items-center justify-center gap-2">
              <span className="inline-flex items-center gap-1 text-xs text-[#63636E] mr-1">
                <Clock className="w-3.5 h-3.5 text-[#A1A1AA]" />
                Recent:
              </span>
              {recentSearches.slice(0, 5).map((item) => (
                <button
                  key={item.id}
                  type="button"
                  disabled={loading}
                  onClick={() => {
                    setInput(item.normalized_url);
                    submitSearch(item.normalized_url);
                  }}
                  className="px-2.5 py-1 rounded-[8px] bg-[#121215] border border-[#242429] hover:border-[#FF5500] text-xs text-[#A1A1AA] hover:text-white transition-all duration-150"
                >
                  {item.domain || item.query}
                </button>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
