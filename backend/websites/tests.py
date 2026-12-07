from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient

from websites.models import Website, TrackedPath


class WebTraceAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_health_endpoint(self):
        resp = self.client.get('/api/health/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()['status'], 'ok')

    def test_auth_register_login_and_monitoring_flow(self):
        reg = self.client.post(
            '/api/auth/register/',
            {
                'username': 'architect',
                'email': 'architect@webtrace.test',
                'password': 'StrongPassword123!',
                'password_confirm': 'StrongPassword123!',
            },
            format='json',
        )
        self.assertEqual(reg.status_code, 201)
        token = reg.json()['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

        site = Website.objects.create(
            domain='example.com',
            normalized_domain='example.com',
            original_url='https://example.com/',
        )
        path = TrackedPath.objects.create(
            website=site,
            path='/',
            normalized_url='https://example.com/',
            is_homepage=True,
        )

        mon = self.client.post(
            '/api/monitoring/',
            {'tracked_path': path.id, 'frequency': 'daily'},
            format='json',
        )
        self.assertEqual(mon.status_code, 201)
        self.assertTrue(mon.json()['is_active'])

        # Confirm notification was created
        notifs = self.client.get('/api/notifications/')
        self.assertEqual(notifs.status_code, 200)
        self.assertGreaterEqual(len(notifs.json()['results']), 1)

    def test_ssrf_blocked_on_search(self):
        resp = self.client.post('/api/websites/search/', {'url': 'http://127.0.0.1:8000'}, format='json')
        self.assertEqual(resp.status_code, 400)
