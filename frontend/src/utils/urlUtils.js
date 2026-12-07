const BLOCKED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0', '::1', '169.254.169.254'];

export function validateAndNormalizeInput(rawInput) {
  const trimmed = (rawInput || '').trim();
  if (!trimmed) {
    return { valid: false, error: 'Please enter a website domain or URL (e.g. apple.com or apple.com/pricing).' };
  }

  let candidate = trimmed;
  if (!/^https?:\/\//i.test(candidate)) {
    if (/^[a-zA-Z]+:\/\//.test(candidate)) {
      return { valid: false, error: 'Only HTTP and HTTPS URLs are supported.' };
    }
    candidate = `https://${candidate}`;
  }

  let parsed;
  try {
    parsed = new URL(candidate);
  } catch {
    return { valid: false, error: 'Please enter a valid website URL.' };
  }

  const hostname = parsed.hostname.toLowerCase();
  if (!hostname || !hostname.includes('.') || BLOCKED_HOSTS.includes(hostname)) {
    return { valid: false, error: 'Please enter a valid public domain name (e.g. apple.com).' };
  }

  if (
    hostname.startsWith('10.') ||
    hostname.startsWith('192.168.') ||
    /^172\.(1[6-9]|2\d|3[01])\./.test(hostname) ||
    hostname.endsWith('.local') ||
    hostname.endsWith('.internal')
  ) {
    return { valid: false, error: 'Private or internal network addresses are not permitted.' };
  }

  const path = parsed.pathname || '/';
  const normalizedUrl = `${parsed.protocol}//${hostname}${path}${parsed.search}`;
  const isHomepage = path === '/' && !parsed.search;

  return {
    valid: true,
    normalizedUrl,
    domain: hostname.replace(/^www\./, ''),
    path: `${path}${parsed.search}`,
    isHomepage,
  };
}
