export const PROVIDER_META = {
  wayback: {
    label: 'Wayback Machine',
    short: 'Wayback',
    color: 'text-white',
    bg: 'bg-[#121215] border-[#242429]',
    dot: 'bg-white',
  },
  arquivo: {
    label: 'Arquivo.pt',
    short: 'Arquivo',
    color: 'text-[#E4E4E7]',
    bg: 'bg-[#121215] border-[#242429]',
    dot: 'bg-[#A1A1AA]',
  },
  commoncrawl: {
    label: 'Common Crawl',
    short: 'CommonCrawl',
    color: 'text-[#A1A1AA]',
    bg: 'bg-[#0E0E11] border-[#242429] border-dashed',
    dot: 'bg-[#63636E]',
  },
  webtrace: {
    label: 'WebTrace Engine',
    short: 'WebTrace',
    color: 'text-[#FF5500]',
    bg: 'bg-[rgba(255,85,0,0.12)] border-[rgba(255,85,0,0.3)]',
    dot: 'bg-[#FF5500]',
  },
};

export function getProviderMeta(provider) {
  return (
    PROVIDER_META[provider] || {
      label: provider || 'Unknown',
      short: provider || 'Unknown',
      color: 'text-[#A1A1AA]',
      bg: 'bg-[#121215] border-[#242429]',
      dot: 'bg-[#63636E]',
    }
  );
}

export function formatNumber(num) {
  if (num === null || num === undefined) return '0';
  return Number(num).toLocaleString();
}

export function downloadBlob(data, filename) {
  const blob = new Blob([data]);
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}
