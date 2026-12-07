import api from './api';

export const analyticsService = {
  async getWebsiteAnalytics(websiteId, pageId = null) {
    const { data } = await api.get(`/analytics/website/${websiteId}/`, {
      params: pageId ? { page_id: pageId } : {},
    });
    return data;
  },
  async getDashboardAnalytics() {
    const { data } = await api.get('/analytics/dashboard/');
    return data;
  },
};
