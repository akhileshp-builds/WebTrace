import api from './api';
import { downloadBlob } from '../utils/formatUtils';

export const contentService = {
  async runAnalysis(payload) {
    const { data } = await api.post('/content/analyze/', payload, { timeout: 120000 });
    return data;
  },
  async listAnalyses(websiteId = null) {
    const { data } = await api.get('/content/analyses/', {
      params: websiteId ? { website_id: websiteId } : {},
    });
    return data;
  },
  async getAnalysis(id) {
    const { data } = await api.get(`/content/analyses/${id}/`);
    return data;
  },
  async getProgress(id) {
    const { data } = await api.get(`/content/analyses/${id}/progress/`);
    return data;
  },
  async getDuplicates(id, filter = null) {
    const { data } = await api.get(`/content/analyses/${id}/duplicates/`, {
      params: filter && filter !== 'all' ? { filter } : {},
    });
    return data;
  },
  async getPlagiarism(id) {
    const { data } = await api.get(`/content/analyses/${id}/plagiarism/`);
    return data;
  },
  async getKeywords(id, q = '') {
    const { data } = await api.get(`/content/analyses/${id}/keywords/`, {
      params: q ? { q } : {},
    });
    return data;
  },
  async getCannibalization(id) {
    const { data } = await api.get(`/content/analyses/${id}/cannibalization/`);
    return data;
  },
  async getQuality(id, severity = null) {
    const { data } = await api.get(`/content/analyses/${id}/quality/`, {
      params: severity ? { severity } : {},
    });
    return data;
  },
  async getEvolution(id) {
    const { data } = await api.get(`/content/analyses/${id}/evolution/`);
    return data;
  },
  async generateAIRecommendations(id) {
    const { data } = await api.post(`/content/analyses/${id}/ai-recommendations/`);
    return data;
  },
  async getPageContent(pageId) {
    const { data } = await api.get(`/content/pages/${pageId}/`);
    return data;
  },
  async getPageHistory(pageId) {
    const { data } = await api.get(`/content/pages/${pageId}/history/`);
    return data;
  },
  async exportReport(analysisId, format = 'pdf', domain = 'website') {
    const res = await api.post(
      '/content/export/',
      { analysis_id: analysisId, format },
      { responseType: 'blob' }
    );
    downloadBlob(res.data, `webtrace_content_${domain}.${format}`);
  },
};
