# ============================================================================
# CORRECTED urls.py FOR sop_analysis APP
# ============================================================================
# Based on actual views.py - AI Detection section fixed
# ============================================================================

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    SOPDraftListCreateView,
    SOPDraftDetailView,
    AnalyzeSOPView,
    AnalysisResultView,
    UserStatsView,
    DocumentUploadViewSet, 
    TestOpenAIView,

    # Library views
    PhraseCategoryViewSet,
    PhrasesLibraryViewSet,
    ResourceCategoryViewSet,
    ResourceLibraryViewSet,
    LibraryStatsView,
    
    # Plagiarism views
    PlagiarismCheckView,
    PlagiarismResultView,
    PlagiarismStatsView,
    
    # ✅ AI Detection views - These exist in views.py
    AIDetectionView,
    AIDetectionResultView,
)


# Benchmark Comparison views
from .benchmark_views import (
    BenchmarkComparisonView,
)

# Integrated Analysis views
from .integrated_analysis_views import (
    get_integrated_analysis,
    trigger_comprehensive_analysis,
)

# Integrated Scoring views
from .integrated_scoring_views import (
    IntegratedScoringView,
    UpdateIntegratedScoringView,
)

# Create router for document uploads
router = DefaultRouter()
router.register(r'documents', DocumentUploadViewSet, basename='document')

# Phrase Library
router.register(r'library/phrase-categories', PhraseCategoryViewSet, basename='phrase-category')
router.register(r'library/phrases', PhrasesLibraryViewSet, basename='phrase')

# Resource Library
router.register(r'library/resource-categories', ResourceCategoryViewSet, basename='resource-category')
router.register(r'library/resources', ResourceLibraryViewSet, basename='resource')

app_name = 'sop_analysis'

urlpatterns = [
    # Draft CRUD
    path('drafts/', SOPDraftListCreateView.as_view(), name='draft-list-create'),
    path('drafts/<int:pk>/', SOPDraftDetailView.as_view(), name='draft-detail'),
    
    # Analysis
    path('drafts/<int:pk>/analyze/', AnalyzeSOPView.as_view(), name='analyze-draft'),
    path('drafts/<int:pk>/analysis/', AnalysisResultView.as_view(), name='analysis-result'),
    
    # User Stats
    path('stats/', UserStatsView.as_view(), name='user-stats'),
    path('test-openai/', TestOpenAIView.as_view(), name='test-openai'),
    
    # Plagiarism Detection
    path('drafts/<int:pk>/plagiarism-check/', PlagiarismCheckView.as_view(), name='plagiarism-check'),
    path('drafts/<int:pk>/plagiarism-result/', PlagiarismResultView.as_view(), name='plagiarism-result'),
    path('plagiarism-stats/', PlagiarismStatsView.as_view(), name='plagiarism-stats'),
    
    # ✅ AI Detection - Only these 2 URLs (matching views.py)
    path('drafts/<int:pk>/ai-detection-check/', AIDetectionView.as_view(), name='ai-detection-check'),
    path('drafts/<int:pk>/ai-detection-result/', AIDetectionResultView.as_view(), name='ai-detection-result'),
    
    # ❌ REMOVED - These views don't exist in views.py:
    # path('detect-ai/', DetectAIView.as_view(), name='detect-ai'),
    # path('drafts/<int:pk>/detect-ai/', DetectAIDraftView.as_view(), name='detect-ai-draft'),
    
    # Benchmark Comparison
    path('drafts/<int:pk>/benchmark-comparison/', BenchmarkComparisonView.as_view(), name='benchmark-comparison'),
    
    # Integrated Analysis
    path('drafts/<int:draft_id>/integrated-analysis/', get_integrated_analysis, name='integrated-analysis'),
    path('drafts/<int:draft_id>/comprehensive-analysis/', trigger_comprehensive_analysis, name='comprehensive-analysis'),
    
    # Integrated Scoring
    path('drafts/<int:pk>/integrated-scoring/', IntegratedScoringView.as_view(), name='integrated-scoring'),
    path('drafts/<int:pk>/update-integrated-scoring/', UpdateIntegratedScoringView.as_view(), name='update-integrated-scoring'),
    
    # Library Stats
    path('library/stats/', LibraryStatsView.as_view(), name='library-stats'),
    
    # Router URLs
    path('', include(router.urls)),
]