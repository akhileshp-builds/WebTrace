import api from './api';

export const intelligenceService = {
  async getSummary(websiteId) {
    const { data } = await api.get('/reports/intelligence/', { params: { website_id: websiteId } });
    return data;
  },

  async analyzePerformance(payload) {
    const { data } = await api.post('/performance/analyze/', payload);
    return data;
  },
  async getLatestPerformance(websiteId, pageId = null) {
    const { data } = await api.get('/performance/latest/', {
      params: pageId ? { website_id: websiteId, page_id: pageId } : { website_id: websiteId },
    });
    return data;
  },

  async analyzeSEO(payload) {
    const { data } = await api.post('/seo/analyze/', payload);
    return data;
  },
  async getLatestSEO(websiteId, pageId = null) {
    const { data } = await api.get('/seo/latest/', {
      params: pageId ? { website_id: websiteId, page_id: pageId } : { website_id: websiteId },
    });
    return data;
  },

  async analyzeSecurity(payload) {
    const { data } = await api.post('/security/analyze/', payload);
    return data;
  },
  async getLatestSecurity(websiteId) {
    const { data } = await api.get('/security/latest/', { params: { website_id: websiteId } });
    return data;
  },

  async detectTechnology(payload) {
    const { data } = await api.post('/technology/detect/', payload);
    return data;
  },
  async getLatestTechnology(websiteId) {
    const { data } = await api.get('/technology/latest/', { params: { website_id: websiteId } });
    return data;
  },

  async analyzeAccessibility(payload) {
    const { data } = await api.post('/accessibility/analyze/', payload);
    return data;
  },
  async getLatestAccessibility(websiteId, pageId = null) {
    const { data } = await api.get('/accessibility/latest/', {
      params: pageId ? { website_id: websiteId, page_id: pageId } : { website_id: websiteId },
    });
    return data;
  },

  async startCrawl(payload) {
    const { data } = await api.post('/crawler/start/', payload);
    return data;
  },
  async getLatestCrawl(websiteId) {
    const { data } = await api.get('/crawler/latest/', { params: { website_id: websiteId } });
    return data;
  },

  async analyzeMobile(payload) {
    const { data } = await api.post('/crawler/mobile-analyze/', payload);
    return data;
  },
  async getLatestMobile(websiteId) {
    const { data } = await api.get('/crawler/mobile-latest/', { params: { website_id: websiteId } });
    return data;
  },

  async generateAIReport(websiteId) {
    const { data } = await api.post('/ai/analyze/', { website_id: websiteId });
    return data;
  },

  async exportReport(websiteId, format = 'pdf', domain = 'website') {
    const res = await api.post(
      '/reports/export/',
      { website_id: websiteId, format },
      { responseType: 'blob' }
    );
    const blob = new Blob([res.data]);
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `webtrace_${domain}.${format}`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  },
};
