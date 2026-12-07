import React, { useState } from 'react';
import { Settings } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { authService } from '../services/authService';
import DashboardLayout from '../components/layout/DashboardLayout';
import Card from '../components/common/Card';
import Button from '../components/common/Button';

export default function SettingsPage() {
  const { user, refreshProfile } = useAuth();
  const { addToast } = useToast();

  const [form, setForm] = useState({
    email: user?.email || '',
    organization: user?.organization || '',
    default_monitoring_frequency: user?.default_monitoring_frequency || 'daily',
    in_app_notifications_enabled: user?.in_app_notifications_enabled ?? true,
  });
  const [saving, setSaving] = useState(false);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await authService.updateProfile(form);
      await refreshProfile();
      addToast('Settings saved.', 'success');
    } catch {
      addToast('Failed to update settings.', 'error');
    } finally {
      setSaving(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-6 max-w-2xl">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Settings className="w-6 h-6 text-[#A1A1AA]" />
            Account Settings
          </h1>
          <p className="text-sm text-[#A1A1AA] mt-1">
            Manage your profile, default monitoring cadence, and notifications.
          </p>
        </div>

        <Card className="p-6">
          <form onSubmit={handleSave} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-[#E4E4E7] mb-1.5">Email</label>
              <input
                type="email"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="w-full bg-[#09090B] border border-[#242429] rounded-xl px-3.5 py-2 text-sm text-white"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#E4E4E7] mb-1.5">
                Organization / Team
              </label>
              <input
                type="text"
                value={form.organization}
                onChange={(e) => setForm({ ...form, organization: e.target.value })}
                className="w-full bg-[#09090B] border border-[#242429] rounded-xl px-3.5 py-2 text-sm text-white"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#E4E4E7] mb-1.5">
                Default Monitoring Frequency
              </label>
              <select
                value={form.default_monitoring_frequency}
                onChange={(e) => setForm({ ...form, default_monitoring_frequency: e.target.value })}
                className="w-full bg-[#09090B] border border-[#242429] rounded-xl px-3.5 py-2 text-sm text-white"
              >
                <option value="hourly">Hourly</option>
                <option value="daily">Daily</option>
                <option value="weekly">Weekly</option>
              </select>
            </div>

            <label className="flex items-center gap-2.5 text-xs text-[#E4E4E7] cursor-pointer">
              <input
                type="checkbox"
                checked={form.in_app_notifications_enabled}
                onChange={(e) =>
                  setForm({ ...form, in_app_notifications_enabled: e.target.checked })
                }
                className="rounded border-[#242429] bg-[#09090B]"
              />
              <span>Enable in-app notifications for captures and detected changes</span>
            </label>

            <Button type="submit" loading={saving}>
              Save Preferences
            </Button>
          </form>
        </Card>
      </div>
    </DashboardLayout>
  );
}
