import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  Pause,
  Play,
  Plus,
  RefreshCw,
  Trash2,
  Users,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { useMonitoring } from '../hooks/useMonitoring';
import { monitoringService } from '../services/monitoringService';
import { websiteService } from '../services/websiteService';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import Badge from '../components/common/Badge';
import EmptyState from '../components/common/EmptyState';
import { formatDateTime, formatRelativeTime } from '../utils/dateUtils';

export default function MonitoringDashboard() {
  const { user } = useAuth();
  const { addToast } = useToast();
  const { monitors, summary, loading, fetchMonitoring, setMonitors } = useMonitoring();
  const [runningId, setRunningId] = useState(null);
  const [competitorGroups, setCompetitorGroups] = useState([]);
  const [newGroupName, setNewGroupName] = useState('');

  useEffect(() => {
    if (user) {
      fetchMonitoring();
      websiteService
        .getCompetitorGroups()
        .then((d) => setCompetitorGroups(d.results || d || []))
        .catch(() => {});
    }
  }, [user, fetchMonitoring]);

  if (!user) {
    return (
      <div className="max-w-4xl mx-auto px-4 sm:px-6 py-16">
        <EmptyState
          icon={Activity}
          title="Sign in to access Automated Monitoring"
          description="Schedule hourly, daily, or weekly Celery background captures and receive instant change alerts."
          actions={
            <>
              <Link to="/login">
                <Button>Sign In</Button>
              </Link>
              <Link to="/register">
                <Button variant="secondary">Create Account</Button>
              </Link>
            </>
          }
        />
      </div>
    );
  }

  const handleToggleActive = async (cfg) => {
    try {
      const updated = await monitoringService.updateMonitor(cfg.id, {
        is_active: !cfg.is_active,
      });
      setMonitors((prev) => prev.map((m) => (m.id === cfg.id ? updated : m)));
      addToast(updated.is_active ? 'Monitoring resumed.' : 'Monitoring paused.', 'success');
    } catch {
      addToast('Could not update monitoring state.', 'error');
    }
  };

  const handleFrequencyChange = async (cfg, freq) => {
    try {
      const updated = await monitoringService.updateMonitor(cfg.id, { frequency: freq });
      setMonitors((prev) => prev.map((m) => (m.id === cfg.id ? updated : m)));
      addToast(`Frequency updated to ${freq}.`, 'success');
    } catch {
      addToast('Failed to update frequency.', 'error');
    }
  };

  const handleRunNow = async (cfg) => {
    setRunningId(cfg.id);
    try {
      const res = await monitoringService.runNow(cfg.id);
      setMonitors((prev) => prev.map((m) => (m.id === cfg.id ? res.monitoring : m)));
      addToast(`Check complete (${res.result?.status || 'ok'}).`, 'success');
      fetchMonitoring();
    } catch {
      addToast('Monitoring check failed.', 'error');
    } finally {
      setRunningId(null);
    }
  };

  const handleDelete = async (cfg) => {
    try {
      await monitoringService.deleteMonitor(cfg.id);
      setMonitors((prev) => prev.filter((m) => m.id !== cfg.id));
      addToast('Monitoring configuration removed. Historical snapshots preserved.', 'info');
    } catch {
      addToast('Could not remove monitor.', 'error');
    }
  };

  const handleCreateCompetitorGroup = async (e) => {
    e.preventDefault();
    if (!newGroupName.trim()) return;
    try {
      const grp = await websiteService.createCompetitorGroup({ name: newGroupName.trim() });
      setCompetitorGroups((prev) => [grp, ...prev]);
      setNewGroupName('');
      addToast('Competitor tracking group created.', 'success');
    } catch {
      addToast('Could not create competitor group.', 'error');
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
            <Activity className="w-6 h-6 text-white" />
            Automated Website Monitoring
          </h1>
          <p className="text-sm text-[#A1A1AA] mt-1">
            Continuous Celery + Redis scheduled captures and change intelligence.
          </p>
        </div>
        <Button variant="secondary" size="sm" loading={loading} onClick={fetchMonitoring}>
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh
        </Button>
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-5">
          <div className="text-xs text-[#A1A1AA]">Tracked Websites</div>
          <div className="text-2xl font-bold text-white mt-1">
            {summary?.total_tracked_websites || 0}
          </div>
        </Card>
        <Card className="p-5">
          <div className="text-xs text-[#A1A1AA]">Tracked Pages</div>
          <div className="text-2xl font-bold text-white mt-1">
            {summary?.total_tracked_pages || 0}
          </div>
        </Card>
        <Card className="p-5">
          <div className="text-xs text-[#A1A1AA]">Active Jobs</div>
          <div className="text-2xl font-bold text-white mt-1">
            {summary?.active_jobs || 0}
          </div>
        </Card>
        <Card className="p-5">
          <div className="text-xs text-[#A1A1AA]">Failed Captures</div>
          <div className="text-2xl font-bold text-neutral-300 mt-1">
            {summary?.failed_jobs || 0}
          </div>
        </Card>
      </div>

      {/* Monitors List */}
      <Card className="overflow-hidden">
        <div className="px-6 py-4 border-b border-[#242429] flex items-center justify-between">
          <h2 className="text-sm font-semibold text-white">Configured Monitors</h2>
          <span className="text-xs text-[#63636E]">{monitors.length} total</span>
        </div>

        {monitors.length === 0 ? (
          <div className="p-8 text-center text-sm text-[#A1A1AA]">
            No pages are being monitored yet. Search any website and click &ldquo;Start
            Monitoring&rdquo; on its homepage or inner page.
          </div>
        ) : (
          <div className="divide-y divide-[#242429]">
            {monitors.map((cfg) => (
              <div
                key={cfg.id}
                className="p-4 sm:px-6 flex flex-col lg:flex-row lg:items-center justify-between gap-4 hover:bg-slate-900/40"
              >
                <div className="space-y-1 min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <Link
                      to={`/explore/${cfg.website}?page=${cfg.tracked_path}`}
                      className="text-sm font-semibold text-white hover:text-white"
                    >
                      {cfg.domain}
                      <span className="font-mono text-[#A1A1AA]">{cfg.path}</span>
                    </Link>
                    <Badge tone={cfg.is_active ? 'emerald' : 'neutral'}>
                      {cfg.is_active ? 'Active' : 'Paused'}
                    </Badge>
                    {cfg.last_status && cfg.last_status !== 'ok' && cfg.last_status !== 'pending' && (
                      <Badge tone="rose">{cfg.last_status}</Badge>
                    )}
                  </div>
                  <div className="flex flex-wrap items-center gap-3 text-xs text-[#A1A1AA]">
                    <span>Last checked: {formatRelativeTime(cfg.last_checked_at)}</span>
                    <span>•</span>
                    <span>Next check: {formatRelativeTime(cfg.next_check_at)}</span>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <select
                    value={cfg.frequency}
                    onChange={(e) => handleFrequencyChange(cfg, e.target.value)}
                    aria-label="Monitoring frequency"
                    className="bg-[#09090B] border border-[#242429] rounded-lg px-2.5 py-1.5 text-xs text-white"
                  >
                    <option value="hourly">Hourly</option>
                    <option value="daily">Daily</option>
                    <option value="weekly">Weekly</option>
                    <option value="custom">Custom</option>
                  </select>

                  <Button
                    variant="secondary"
                    size="sm"
                    loading={runningId === cfg.id}
                    onClick={() => handleRunNow(cfg)}
                  >
                    <RefreshCw className="w-3.5 h-3.5" />
                    Check Now
                  </Button>

                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => handleToggleActive(cfg)}
                  >
                    {cfg.is_active ? (
                      <>
                        <Pause className="w-3.5 h-3.5" /> Pause
                      </>
                    ) : (
                      <>
                        <Play className="w-3.5 h-3.5" /> Resume
                      </>
                    )}
                  </Button>

                  <Button variant="danger" size="sm" onClick={() => handleDelete(cfg)}>
                    <Trash2 className="w-3.5 h-3.5" />
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      {/* Recent Detected Changes & Competitor Groups */}
      <div className="grid lg:grid-cols-2 gap-6">
        <Card className="p-5 space-y-4">
          <h3 className="text-sm font-semibold text-white">Recent Change Feed</h3>
          {!summary?.recent_changes?.length ? (
            <p className="text-xs text-[#63636E] py-6 text-center">
              No changes detected yet.
            </p>
          ) : (
            <div className="space-y-3">
              {summary.recent_changes.map((cl) => (
                <div
                  key={cl.id}
                  className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429] space-y-1"
                >
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-white">
                      {cl.domain}
                      <span className="font-mono text-[#A1A1AA]">{cl.path}</span>
                    </span>
                    <Badge tone="purple">{cl.change_type}</Badge>
                  </div>
                  <p className="text-xs text-[#A1A1AA]">{cl.change_summary}</p>
                  <div className="text-[10px] text-[#63636E]">
                    {formatDateTime(cl.detected_at)}
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card className="p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Users className="w-4 h-4 text-white" />
              Competitor Website Tracker
            </h3>
            <span className="text-[11px] text-[#63636E]">Public pages only</span>
          </div>

          <form onSubmit={handleCreateCompetitorGroup} className="flex gap-2">
            <input
              type="text"
              value={newGroupName}
              onChange={(e) => setNewGroupName(e.target.value)}
              placeholder="New group name (e.g. SaaS Competitors)"
              className="flex-1 bg-[#09090B] border border-[#242429] rounded-xl px-3 py-2 text-xs text-white placeholder-[#63636E] focus:outline-none focus:border-white"
            />
            <Button type="submit" size="sm">
              <Plus className="w-3.5 h-3.5" />
              Create
            </Button>
          </form>

          {competitorGroups.length === 0 ? (
            <p className="text-xs text-[#63636E] py-4 text-center">
              Create a group to organize public competitor homepages & pricing pages.
            </p>
          ) : (
            <div className="space-y-2">
              {competitorGroups.map((g) => (
                <div
                  key={g.id}
                  className="p-3 rounded-xl bg-[#0E0E11] border border-[#242429] flex items-center justify-between"
                >
                  <div>
                    <div className="text-xs font-semibold text-white">{g.name}</div>
                    <div className="text-[11px] text-[#63636E]">
                      {g.websites_detail?.length || 0} tracked websites
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
