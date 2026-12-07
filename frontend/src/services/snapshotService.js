import api from './api';

export const snapshotService = {
  async getSnapshot(id) {
    const { data } = await api.get(`/snapshots/${id}/`);
    return data;
  },
  async getSnapshotViewer(id) {
    const { data } = await api.get(`/snapshots/${id}/viewer/`);
    return data;
  },
  async getSavedSnapshots() {
    const { data } = await api.get('/snapshots/saved/');
    return data;
  },
  async toggleSaveSnapshot(id, notes = '') {
    const { data } = await api.post(`/snapshots/${id}/save/`, { notes });
    return data;
  },
};
