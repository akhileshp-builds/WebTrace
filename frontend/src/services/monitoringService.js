import api from './api';

export const monitoringService = {
  async listMonitors() {
    const { data } = await api.get('/monitoring/');
    return data;
  },
  async getSummary() {
    const { data } = await api.get('/monitoring/summary/');
    return data;
  },
  async createMonitor(payload) {
    const { data } = await api.post('/monitoring/', payload);
    return data;
  },
  async updateMonitor(id, payload) {
    const { data } = await api.patch(`/monitoring/${id}/`, payload);
    return data;
  },
  async deleteMonitor(id) {
    const { data } = await api.delete(`/monitoring/${id}/`);
    return data;
  },
  async runNow(id) {
    const { data } = await api.post(`/monitoring/${id}/run-now/`);
    return data;
  },
};
