import api from './api';

export const archiveService = {
  async searchArchives(url, dateFrom = null, dateTo = null) {
    const { data } = await api.post('/archives/search/', {
      url,
      date_from: dateFrom,
      date_to: dateTo,
    });
    return data;
  },
  async getProviders() {
    const { data } = await api.get('/archives/providers/');
    return data;
  },
  async getCommonCrawlPreview(snapshotId) {
    const { data } = await api.post('/archives/commoncrawl-preview/', {
      snapshot_id: snapshotId,
    });
    return data;
  },
};
