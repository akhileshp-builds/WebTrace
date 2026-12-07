import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useAuth } from '../context/AuthContext';
import { analyticsService } from '../services/analyticsService';
import { websiteService } from '../services/websiteService';
import DashboardLayout from '../components/layout/DashboardLayout';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import EmptyState from '../components/common/EmptyState';
import { formatRelativeTime } from '../utils/dateUtils';

export default function UserDashboard() {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [websites, setWebsites] = useState([]);
  const [searches, setSearches] = useState([]);

  useEffect(() => {
    if (!user) return;
    analyticsService.getDashboardAnalytics().then(setStats).catch(() => {});
    websiteService
      .getWebsites(true)
      .then((d) => setWebsites(d.results || d || []))
      .catch(() => {});
    websiteService
      .getRecentSearches()
      .then((d) => setSearches(d.searches || []))
      .catch(() => {});
  }, [user]);

  if (!user) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-16">
        <EmptyState
          title="Sign in to view your Dashboard"
          description="Track your websites, saved snapshots, and automated change reports."
          actions={
            <Link to="/login">
              <Button>Sign In</Button>
            </Link>
          }
        />
      </div>
    );
  }

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Welcome back, {user.username}</h1>
          <p className="text-sm text-[#A1A1AA] mt-0.5">
            Overview of your tracked websites, captures, and evolution intelligence.
          </p>
        </div>

        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="p-5">
            <div className="text-xs text-[#A1A1AA]">Websites Tracked</div>
            <div className="text-2xl font-bold text-white mt-1">{stats?.websites_tracked || 0}</div>
          </Card>
          <Card className="p-5">
            <div className="text-xs text-[#A1A1AA]">Inner Pages Tracked</div>
            <div className="text-2xl font-bold text-white mt-1">
              {stats?.inner_pages_tracked || 0}
            </div>
          </Card>
          <Card className="p-5">
            <div className="text-xs text-[#A1A1AA]">Snapshots Captured</div>
            <div className="text-2xl font-bold text-white mt-1">
              {stats?.snapshots_captured || 0}
            </div>
          </Card>
          <Card className="p-5">
            <div className="text-xs text-[#A1A1AA]">Changes Detected</div>
            <div className="text-2xl font-bold text-white mt-1">
              {stats?.changes_detected || 0}
            </div>
          </Card>
        </div>

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Capture Activity</h3>
          {!stats?.capture_activity?.length ? (
            <p className="text-xs text-[#63636E] py-10 text-center">
              No WebTrace captures recorded yet.
            </p>
          ) : (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={stats.capture_activity}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                  <XAxis dataKey="month" stroke="#94A3B8" fontSize={11} />
                  <YAxis stroke="#94A3B8" fontSize={11} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0B0F1A',
                      borderColor: '#1E293B',
                      borderRadius: '12px',
                      fontSize: '12px',
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="count"
                    stroke="#3B82F6"
                    fill="#3B82F6"
                    fillOpacity={0.2}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <div className="grid md:grid-cols-2 gap-6">
          <Card className="p-5 space-y-3">
            <h3 className="text-sm font-semibold text-white">My Tracked & Favorite Websites</h3>
            {websites.length === 0 ? (
              <p className="text-xs text-[#63636E]">No tracked or favorited websites yet.</p>
            ) : (
              <div className="space-y-2">
                {websites.slice(0, 6).map((w) => (
                  <Link
                    key={w.id}
                    to={`/explore/${w.id}`}
                    className="flex items-center justify-between p-3 rounded-xl bg-[#0E0E11] border border-[#242429] hover:border-[rgba(255,85,0,0.4)] transition-colors"
                  >
                    <span className="text-xs font-medium text-white">{w.normalized_domain}</span>
                    <span className="text-[11px] text-[#A1A1AA]">
                      {w.total_snapshots} snapshots
                    </span>
                  </Link>
                ))}
              </div>
            )}
          </Card>

          <Card className="p-5 space-y-3">
            <h3 className="text-sm font-semibold text-white">Recent Searches</h3>
            {searches.length === 0 ? (
              <p className="text-xs text-[#63636E]">No recent searches yet.</p>
            ) : (
              <div className="space-y-2">
                {searches.slice(0, 6).map((s) => (
                  <Link
                    key={s.id}
                    to={s.website_id ? `/explore/${s.website_id}` : '/'}
                    className="flex items-center justify-between p-3 rounded-xl bg-[#0E0E11] border border-[#242429] hover:border-[#242429]"
                  >
                    <span className="text-xs text-white truncate">{s.normalized_url}</span>
                    <span className="text-[11px] text-[#63636E] shrink-0 ml-2">
                      {formatRelativeTime(s.created_at)}
                    </span>
                  </Link>
                ))}
              </div>
            )}
          </Card>
        </div>
      </div>
    </DashboardLayout>
  );
}
