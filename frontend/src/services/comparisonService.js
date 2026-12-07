import api from './api';

export const comparisonService = {
  async listComparisons() {
    const { data } = await api.get('/comparisons/');
    return data;
  },
  async createComparison(snapshotA, snapshotB, comparisonType = 'side_by_side', isSaved = false) {
    const { data } = await api.post('/comparisons/', {
      snapshot_a: snapshotA,
      snapshot_b: snapshotB,
      comparison_type: comparisonType,
      is_saved: isSaved,
    });
    return data;
  },
  async getComparison(id) {
    const { data } = await api.get(`/comparisons/${id}/`);
    return data;
  },
  async saveComparison(id, isSaved = true) {
    const { data } = await api.patch(`/comparisons/${id}/`, { is_saved: isSaved });
    return data;
  },
  async analyzeComparison(id) {
    const { data } = await api.post(`/comparisons/${id}/analyze/`);
    return data;
  },
  async getChangeLogs(params = {}) {
    const { data } = await api.get('/comparisons/changelogs/', { params });
    return data;
  },
};
