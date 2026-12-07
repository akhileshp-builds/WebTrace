from django.db.models import Q
from django.http import HttpResponse
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from security.url_security_service import normalize_user_url
from websites.models import TrackedPath, Website
from .models import (
    CannibalizationFinding,
    ContentAnalysis,
    ContentChangeLog,
    ContentQualityFinding,
    DuplicateContentFinding,
    ExtractedPageContent,
    KeywordFinding,
    PlagiarismFinding,
)
from .permissions import IsAnalysisOwnerOrPublic
from .serializers import (
    CannibalizationFindingSerializer,
    ContentAnalysisSerializer,
    ContentChangeLogSerializer,
    ContentQualityFindingSerializer,
    DuplicateContentFindingSerializer,
    ExtractedPageDetailSerializer,
    KeywordFindingSerializer,
    PlagiarismFindingSerializer,
)
from .services.analysis_orchestrator import execute_content_analysis
from .services.evolution_service import sync_content_evolution_for_path
from .services.export_service import build_content_csv_text, build_content_pdf_bytes
from .services.gemini_content_service import generate_gemini_content_recommendations
from .tasks import run_content_analysis_task
from .validators import validate_analysis_request, validate_page_ids


class ContentAnalyzeView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        analysis_type, raw_url, max_pages, run_plagiarism = validate_analysis_request(request.data)
        page_ids = validate_page_ids(request.data.get('page_ids'))
        website_id = request.data.get('website_id')

        website = Website.objects.filter(pk=website_id).first() if website_id else None
        if not website and raw_url:
            norm = normalize_user_url(raw_url, resolve_dns=True)
            website, _ = Website.objects.get_or_create(
                normalized_domain=norm.normalized_domain,
                defaults={'domain': norm.domain, 'original_url': f'{norm.scheme}://{norm.domain}/'},
            )
        if not website:
            return Response({'detail': 'Website not found.'}, status=status.HTTP_404_NOT_FOUND)

        analysis = ContentAnalysis.objects.create(
            website=website,
            user=request.user if request.user.is_authenticated else None,
            analysis_status='pending',
            analysis_type=analysis_type,
        )

        use_async = bool(request.data.get('async', False))
        if use_async:
            run_content_analysis_task.delay(analysis.id, page_ids, max_pages, run_plagiarism)
            return Response(ContentAnalysisSerializer(analysis).data, status=status.HTTP_202_ACCEPTED)

        execute_content_analysis(analysis.id, page_ids=page_ids, max_pages=max_pages, run_plagiarism=run_plagiarism)
        analysis.refresh_from_db()
        return Response(ContentAnalysisSerializer(analysis).data, status=status.HTTP_201_CREATED)


class ContentAnalysisListView(generics.ListAPIView):
    serializer_class = ContentAnalysisSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = ContentAnalysis.objects.select_related('website').prefetch_related('extracted_pages__tracked_path')
        website_id = self.request.query_params.get('website_id')
        if website_id:
            qs = qs.filter(website_id=website_id)
        if self.request.user.is_authenticated:
            qs = qs.filter(Q(user=self.request.user) | Q(user__isnull=True))
        else:
            qs = qs.filter(user__isnull=True)
        return qs


class ContentAnalysisDetailView(generics.RetrieveAPIView):
    queryset = ContentAnalysis.objects.select_related('website').prefetch_related('extracted_pages__tracked_path')
    serializer_class = ContentAnalysisSerializer
    permission_classes = [IsAnalysisOwnerOrPublic]


class ContentAnalysisProgressView(APIView):
    permission_classes = [IsAnalysisOwnerOrPublic]

    def get(self, request, pk):
        analysis = ContentAnalysis.objects.filter(pk=pk).first()
        if not analysis:
            return Response({'detail': 'Analysis not found.'}, status=status.HTTP_404_NOT_FOUND)
        self.check_object_permissions(request, analysis)
        return Response({
            'id': analysis.id,
            'status': analysis.analysis_status,
            'total_pages': analysis.total_pages,
            'analyzed_pages': analysis.analyzed_pages,
            'progress_message': analysis.progress_message,
        })


class ContentAnalysisDuplicatesView(generics.ListAPIView):
    serializer_class = DuplicateContentFindingSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = DuplicateContentFinding.objects.filter(content_analysis_id=self.kwargs['pk']).select_related('page_a', 'page_b')
        flt = self.request.query_params.get('filter')
        if flt == 'exact':
            qs = qs.filter(detection_method='sha256_exact')
        elif flt == 'high':
            qs = qs.filter(similarity_percentage__gte=75.0)
        elif flt == 'medium':
            qs = qs.filter(similarity_percentage__gte=45.0, similarity_percentage__lt=75.0)
        elif flt == 'low':
            qs = qs.filter(similarity_percentage__gt=0.0, similarity_percentage__lt=45.0)
        elif flt == 'metadata':
            qs = qs.filter(detection_method='metadata_exact')
        elif flt == 'thin':
            qs = qs.filter(detection_method='thin_content')
        return qs


class ContentAnalysisPlagiarismView(generics.ListAPIView):
    serializer_class = PlagiarismFindingSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return PlagiarismFinding.objects.filter(content_analysis_id=self.kwargs['pk']).select_related('original_page')


class ContentAnalysisKeywordsView(generics.ListAPIView):
    serializer_class = KeywordFindingSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = KeywordFinding.objects.filter(content_analysis_id=self.kwargs['pk']).select_related('tracked_path')
        q = (self.request.query_params.get('q') or '').strip()
        if q:
            qs = qs.filter(keyword__icontains=q)
        return qs


class ContentAnalysisCannibalizationView(generics.ListAPIView):
    serializer_class = CannibalizationFindingSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return CannibalizationFinding.objects.filter(content_analysis_id=self.kwargs['pk'])


class ContentAnalysisQualityView(generics.ListAPIView):
    serializer_class = ContentQualityFindingSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = ContentQualityFinding.objects.filter(content_analysis_id=self.kwargs['pk']).select_related('tracked_path')
        sev = self.request.query_params.get('severity')
        if sev:
            qs = qs.filter(severity=sev)
        return qs


class ContentAnalysisEvolutionView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        analysis = ContentAnalysis.objects.filter(pk=pk).select_related('website').first()
        if not analysis:
            return Response({'detail': 'Analysis not found.'}, status=status.HTTP_404_NOT_FOUND)
        logs = ContentChangeLog.objects.filter(tracked_path__website=analysis.website).select_related(
            'tracked_path', 'previous_snapshot', 'current_snapshot'
        )[:100]
        return Response({'results': ContentChangeLogSerializer(logs, many=True).data})


class ContentAIRecommendationsView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request, pk):
        analysis = ContentAnalysis.objects.filter(pk=pk).select_related('website').first()
        if not analysis:
            return Response({'detail': 'Analysis not found.'}, status=status.HTTP_404_NOT_FOUND)
        recs = generate_gemini_content_recommendations(analysis)
        return Response({'ai_recommendations': recs})


class ExtractedPageDetailView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, page_id):
        extracted = (
            ExtractedPageContent.objects.filter(tracked_path_id=page_id)
            .select_related('tracked_path')
            .order_by('-extracted_at')
            .first()
        )
        if not extracted:
            return Response({'detail': 'No extracted content found for this page.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(ExtractedPageDetailSerializer(extracted).data)


class PageContentHistoryView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, page_id):
        tp = TrackedPath.objects.filter(pk=page_id).first()
        if not tp:
            return Response({'detail': 'Page not found.'}, status=status.HTTP_404_NOT_FOUND)
        logs = sync_content_evolution_for_path(tp)
        return Response({'results': ContentChangeLogSerializer(logs, many=True).data})


class ContentExportView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        analysis_id = request.data.get('analysis_id')
        fmt = (request.data.get('format') or 'json').lower()
        analysis = ContentAnalysis.objects.filter(pk=analysis_id).select_related('website').first()
        if not analysis:
            return Response({'detail': 'Valid analysis_id is required.'}, status=status.HTTP_400_BAD_REQUEST)

        if fmt == 'pdf':
            pdf_bytes = build_content_pdf_bytes(analysis)
            resp = HttpResponse(pdf_bytes, content_type='application/pdf')
            resp['Content-Disposition'] = f'attachment; filename="webtrace_content_{analysis.website.normalized_domain}.pdf"'
            return resp
        if fmt == 'csv':
            csv_text = build_content_csv_text(analysis)
            resp = HttpResponse(csv_text, content_type='text/csv; charset=utf-8')
            resp['Content-Disposition'] = f'attachment; filename="webtrace_content_{analysis.website.normalized_domain}.csv"'
            return resp

        return Response(ContentAnalysisSerializer(analysis).data)
