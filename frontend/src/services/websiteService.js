import api from './api';

export const websiteService = {
  async searchWebsite(url) {
    const { data } = await api.post('/websites/search/', { url });
    return data;
  },
  async getWebsites(mine = false) {
    const { data } = await api.get('/websites/', { params: mine ? { mine: 'true' } : {} });
    return data;
  },
  async getWebsite(id) {
    const { data } = await api.get(`/websites/${id}/`);
    return data;
  },
  async getPages(websiteId, params = {}) {
    const { data } = await api.get(`/websites/${websiteId}/pages/`, { params });
    return data;
  },
  async discoverPages(websiteId) {
    const { data } = await api.post(`/websites/${websiteId}/discover-pages/`);
    return data;
  },
  async getPageHistory(pageId, params = {}) {
    const { data } = await api.get(`/websites/pages/${pageId}/history/`, { params });
    return data;
  },
  async capturePage(pageId, snapshotType = 'webtrace_capture') {
    const { data } = await api.post(`/websites/pages/${pageId}/capture/`, {
      snapshot_type: snapshotType,
    });
    return data;
  },
  async getRecentSearches() {
    const { data } = await api.get('/websites/recent-searches/');
    return data;
  },
  async toggleFavorite(websiteId) {
    const { data } = await api.post(`/websites/${websiteId}/favorite/`);
    return data;
  },
  async getCompetitorGroups() {
    const { data } = await api.get('/websites/competitors/');
    return data;
  },
  async createCompetitorGroup(payload) {
    const { data } = await api.post('/websites/competitors/', payload);
    return data;
  },
  async deleteCompetitorGroup(id) {
    const { data } = await api.delete(`/websites/competitors/${id}/`);
    return data;
  },
};
