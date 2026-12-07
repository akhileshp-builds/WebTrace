from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from snapshots.models import Snapshot
from websites.models import TrackedPath, Website
from .models import (
    CannibalizationFinding,
    ContentAnalysis,
    ContentQualityFinding,
    DuplicateContentFinding,
    ExtractedPageContent,
    KeywordFinding,
    PlagiarismFinding,
)
from .services.duplicate_service import run_internal_duplicate_detection
from .services.evolution_service import sync_content_evolution_for_path
from .services.export_service import build_content_csv_text, build_content_pdf_bytes
from .services.extraction_service import extract_main_content_from_html
from .services.gemini_content_service import generate_gemini_content_recommendations
from .services.keyword_service import run_keyword_and_cannibalization_analysis
from .services.plagiarism_service import run_external_plagiarism_check
from .services.quality_service import run_content_quality_audit


class ContentIntelligenceTests(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(username='owner_a', password='Password123!')
        self.user_b = User.objects.create_user(username='other_b', password='Password123!')
        self.website = Website.objects.create(
            owner=self.user_a,
            domain='testsite.example',
            normalized_domain='testsite.example',
            original_url='https://testsite.example/',
        )
        self.page1 = TrackedPath.objects.create(
            website=self.website,
            path='/seo-services',
            normalized_url='https://testsite.example/seo-services',
            is_homepage=False,
        )
        self.page2 = TrackedPath.objects.create(
            website=self.website,
            path='/seo-optimization',
            normalized_url='https://testsite.example/seo-optimization',
            is_homepage=False,
        )
        self.page3 = TrackedPath.objects.create(
            website=self.website,
            path='/thin',
            normalized_url='https://testsite.example/thin',
            is_homepage=False,
        )

    def test_boilerplate_stripping_and_extraction(self):
        html = """
        <html><head><title>Enterprise SEO Services Guide</title>
        <meta name="description" content="Complete technical SEO guide for modern engineering teams.">
        </head><body>
        <nav><a href="/">Home</a><a href="/pricing">Pricing</a></nav>
        <main><h1>Technical SEO Services</h1>
        <p>Technical SEO ensures search engines can crawl and index your modern web application effectively.</p>
        </main>
        <footer>Copyright 2026 TestSite Privacy Terms</footer>
        </body></html>
        """
        res = extract_main_content_from_html(html, 'https://testsite.example/seo-services')
        self.assertNotIn('Copyright 2026', res['extracted_text'])
        self.assertIn('Technical SEO', res['extracted_text'])
        self.assertEqual(len(res['content_hash']), 64)
        self.assertEqual(len(res['simhash']), 16)

    def test_duplicates_keywords_cannibalization_quality_plagiarism_and_exports(self):
        analysis = ContentAnalysis.objects.create(
            website=self.website, user=self.user_a, analysis_status='completed', analyzed_pages=3
        )
        shared_body = (
            'Search engine optimization services help businesses grow organic visibility through structured '
            'technical audits, fast page performance, and clean content architecture. '
            'Our search engine optimization team delivers measurable improvements across Core Web Vitals.'
        )
        ExtractedPageContent.objects.create(
            tracked_path=self.page1,
            content_analysis=analysis,
            page_title='SEO Services for SaaS',
            meta_description='Shared meta description for testing duplicate metadata detection.',
            headings={'h1': ['SEO Services'], 'h2': ['Technical Audits']},
            extracted_text=shared_body,
            paragraphs=[shared_body],
            word_count=len(shared_body.split()),
            content_hash='abc123',
            simhash='0f0f0f0f0f0f0f0f',
        )
        ExtractedPageContent.objects.create(
            tracked_path=self.page2,
            content_analysis=analysis,
            page_title='SEO Services for SaaS',
            meta_description='Shared meta description for testing duplicate metadata detection.',
            headings={'h1': ['SEO Optimization'], 'h2': []},
            extracted_text=shared_body,
            paragraphs=[shared_body],
            word_count=len(shared_body.split()),
            content_hash='abc123',
            simhash='0f0f0f0f0f0f0f0f',
        )
        ExtractedPageContent.objects.create(
            tracked_path=self.page3,
            content_analysis=analysis,
            page_title='Short',
            meta_description='',
            headings={'h1': [], 'h2': []},
            extracted_text='Coming soon.',
            paragraphs=['Coming soon.'],
            word_count=2,
            content_hash='def456',
            simhash='aaaaaaaaaaaaaaaa',
        )

        dups = run_internal_duplicate_detection(analysis)
        methods = {d.detection_method for d in dups}
        self.assertIn('sha256_exact', methods)
        self.assertIn('metadata_exact', methods)
        self.assertIn('thin_content', methods)

        kw_stats = run_keyword_and_cannibalization_analysis(analysis)
        self.assertGreater(kw_stats['keywords_count'], 0)
        self.assertGreater(CannibalizationFinding.objects.filter(content_analysis=analysis).count(), 0)

        qual = run_content_quality_audit(analysis)
        self.assertGreater(len(qual), 0)

        plag = run_external_plagiarism_check(analysis)
        self.assertTrue(all(p.match_type == 'Unable to Verify' for p in plag))

        ai_rec = generate_gemini_content_recommendations(analysis)
        self.assertIn('recommendations', ai_rec)

        pdf_bytes = build_content_pdf_bytes(analysis)
        self.assertGreater(len(pdf_bytes), 500)
        csv_text = build_content_csv_text(analysis)
        self.assertIn('Duplicate', csv_text)

    def test_content_evolution_from_snapshots(self):
        now = timezone.now()
        s1 = Snapshot.objects.create(
            website=self.website,
            tracked_path=self.page1,
            provider='webtrace',
            snapshot_type='webtrace_capture',
            original_url=self.page1.normalized_url,
            captured_at=now,
            capture_date=now.date(),
            extracted_text='Initial paragraph about cloud infrastructure and monitoring.',
            page_metadata={'title': 'Initial Title'},
        )
        s2 = Snapshot.objects.create(
            website=self.website,
            tracked_path=self.page1,
            provider='webtrace',
            snapshot_type='webtrace_capture',
            original_url=self.page1.normalized_url,
            captured_at=now + timezone.timedelta(hours=1),
            capture_date=now.date(),
            extracted_text='Initial paragraph about cloud infrastructure and monitoring.\nAdded paragraph covering automated alerts and performance.',
            page_metadata={'title': 'Updated Title'},
        )
        logs = sync_content_evolution_for_path(self.page1)
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0].previous_snapshot, s1)
        self.assertEqual(logs[0].current_snapshot, s2)

    def test_analysis_ownership_permissions(self):
        private_analysis = ContentAnalysis.objects.create(
            website=self.website, user=self.user_a, analysis_status='completed'
        )
        client = APIClient()
        client.force_authenticate(user=self.user_b)
        resp = client.get(f'/api/content/analyses/{private_analysis.id}/')
        self.assertEqual(resp.status_code, 403)
