import { useCallback, useState } from 'react';
import { websiteService } from '../services/websiteService';

export function useWebsiteHistory() {
  const [website, setWebsite] = useState(null);
  const [pages, setPages] = useState([]);
  const [selectedPage, setSelectedPage] = useState(null);
  const [snapshots, setSnapshots] = useState([]);
  const [providerStatuses, setProviderStatuses] = useState({});
  const [externalLinks, setExternalLinks] = useState([]);
  const [liveInfo, setLiveInfo] = useState(null);
  const [loading, setLoading] = useState(false);
  const [discovering, setDiscovering] = useState(false);
  const [error, setError] = useState(null);

  const loadWebsite = useCallback(async (websiteId, initialPageId = null) => {
    setLoading(true);
    setError(null);
    try {
      const [siteData, pagesData] = await Promise.all([
        websiteService.getWebsite(websiteId),
        websiteService.getPages(websiteId),
      ]);
      setWebsite(siteData);
      const allPages = pagesData.pages || [];
      setPages(allPages);

      const targetPage =
        (initialPageId && allPages.find((p) => String(p.id) === String(initialPageId))) ||
        allPages.find((p) => p.is_homepage) ||
        allPages[0] ||
        null;

      if (targetPage) {
        setSelectedPage(targetPage);
        const hist = await websiteService.getPageHistory(targetPage.id);
        setSnapshots(hist.snapshots || []);
        setProviderStatuses(hist.provider_statuses || {});
        setExternalLinks(hist.external_links || []);
      }
    } catch (err) {
      setError(err.response?.data?.message || err.message || 'Failed to load website history.');
    } finally {
      setLoading(false);
    }
  }, []);

  const selectPage = useCallback(async (page, params = {}) => {
    setSelectedPage(page);
    setLoading(true);
    setError(null);
    try {
      const hist = await websiteService.getPageHistory(page.id, params);
      setSnapshots(hist.snapshots || []);
      if (hist.provider_statuses && Object.keys(hist.provider_statuses).length > 0) {
        setProviderStatuses(hist.provider_statuses);
      }
      if (hist.external_links) setExternalLinks(hist.external_links);
      if (hist.live_info) setLiveInfo(hist.live_info);
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to load page history.');
    } finally {
      setLoading(false);
    }
  }, []);

  const runDiscovery = useCallback(async () => {
    if (!website) return null;
    setDiscovering(true);
    try {
      const res = await websiteService.discoverPages(website.id);
      setPages(res.pages || []);
      return res;
    } finally {
      setDiscovering(false);
    }
  }, [website]);

  const hydrateFromSearchResult = useCallback((res) => {
    if (!res?.website) return;
    setWebsite(res.website);
    setPages(res.pages || []);
    setSelectedPage(res.selected_path || null);
    setSnapshots(res.snapshots || []);
    setProviderStatuses(res.provider_statuses || {});
    setExternalLinks(res.external_links || []);
    if (res.live_info) setLiveInfo(res.live_info);
    setLoading(false);
    setError(null);
  }, []);

  return {
    website,
    setWebsite,
    pages,
    setPages,
    selectedPage,
    setSelectedPage,
    snapshots,
    setSnapshots,
    providerStatuses,
    externalLinks,
    liveInfo,
    setLiveInfo,
    loading,
    discovering,
    error,
    loadWebsite,
    hydrateFromSearchResult,
    selectPage,
    runDiscovery,
  };
}
