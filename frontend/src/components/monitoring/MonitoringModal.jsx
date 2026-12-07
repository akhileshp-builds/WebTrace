import React, { useState } from 'react';
import Modal from '../common/Modal';
import Button from '../common/Button';
import { monitoringService } from '../../services/monitoringService';
import { useToast } from '../../context/ToastContext';

export default function MonitoringModal({ open, onClose, page, onCreated }) {
  const { addToast } = useToast();
  const [frequency, setFrequency] = useState('daily');
  const [customInterval, setCustomInterval] = useState(60);
  const [aiEnabled, setAiEnabled] = useState(true);
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!page) return;
    setSaving(true);
    try {
      const created = await monitoringService.createMonitor({
        tracked_path: page.id,
        frequency,
        custom_interval: frequency === 'custom' ? Number(customInterval) : null,
        ai_analysis_enabled: aiEnabled,
      });
      addToast('Automated monitoring scheduled via Celery Beat.', 'success');
      onCreated?.(created);
      onClose();
    } catch (err) {
      addToast(
        err.response?.data?.message || 'Sign in to schedule automated monitoring.',
        'error'
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Start Automated Monitoring"
      subtitle={page ? `Target: ${page.normalized_url}` : ''}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="block text-xs font-medium text-[#E4E4E7] mb-1.5">
            Monitoring Frequency
          </label>
          <select
            value={frequency}
            onChange={(e) => setFrequency(e.target.value)}
            className="w-full bg-[#09090B] border border-[#242429] rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-white"
          >
            <option value="hourly">Hourly</option>
            <option value="daily">Daily</option>
            <option value="weekly">Weekly</option>
            <option value="custom">Custom Interval (Minutes)</option>
          </select>
        </div>

        {frequency === 'custom' && (
          <div>
            <label className="block text-xs font-medium text-[#E4E4E7] mb-1.5">
              Interval (minimum 5 minutes)
            </label>
            <input
              type="number"
              min={5}
              value={customInterval}
              onChange={(e) => setCustomInterval(e.target.value)}
              className="w-full bg-[#09090B] border border-[#242429] rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-white"
            />
          </div>
        )}

        <label className="flex items-center gap-2.5 text-xs text-[#E4E4E7] cursor-pointer">
          <input
            type="checkbox"
            checked={aiEnabled}
            onChange={(e) => setAiEnabled(e.target.checked)}
            className="rounded border-[#242429] bg-[#09090B] text-white"
          />
          <span>Generate Gemini AI change summaries when changes are detected</span>
        </label>

        <div className="flex justify-end gap-2 pt-2">
          <Button variant="ghost" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving}>
            Start Monitoring
          </Button>
        </div>
      </form>
    </Modal>
  );
}
