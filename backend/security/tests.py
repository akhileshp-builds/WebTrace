from django.test import SimpleTestCase
from security.url_security_service import URLSecurityError, normalize_user_url, validate_url_safety


class URLSecurityTests(SimpleTestCase):
    def test_rejects_localhost_and_private_ips(self):
        for bad in (
            'http://localhost:8000',
            'http://127.0.0.1/admin',
            'http://169.254.169.254/latest/meta-data/',
            'http://10.0.0.1/',
            'http://192.168.1.10/',
            'http://172.16.0.5/',
            'http://[::1]/',
            'ftp://example.com',
            'file:///etc/passwd',
            'http://user:pass@example.com',
            'http://metadata.google.internal/',
        ):
            with self.assertRaises(URLSecurityError, msg=f'Should reject {bad}'):
                validate_url_safety(bad, resolve_dns=False)

    def test_normalizes_domains_and_inner_pages(self):
        root = normalize_user_url('apple.com', resolve_dns=False)
        self.assertEqual(root.normalized_domain, 'apple.com')
        self.assertEqual(root.path, '/')
        self.assertTrue(root.is_homepage)

        inner = normalize_user_url('https://www.example.com/pricing/', resolve_dns=False)
        self.assertEqual(inner.normalized_domain, 'example.com')
        self.assertEqual(inner.path, '/pricing')
        self.assertFalse(inner.is_homepage)
