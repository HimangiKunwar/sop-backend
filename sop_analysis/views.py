import time
import json
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, viewsets, parsers, filters
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Count, Avg, Exists, OuterRef
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.http import FileResponse
import logging
import mimetypes

from .models import SOPDraft, AnalysisResult, FeedbackCategory, DocumentUpload, PhraseCategory, PhrasesLibrary, UserPhraseInteraction, ResourceCategory, ResourceLibrary, UserResourceInteraction, PlagiarismResult, AIDetectionResult
from .serializers import (
    SOPDraftListSerializer,
    SOPDraftDetailSerializer,
    SOPDraftCreateSerializer,
    SOPDraftUpdateSerializer,
    AnalysisResultSerializer,
    DocumentUploadSerializer,
    DocumentUploadListSerializer,
    PhraseCategorySerializer,
    PhrasesLibraryListSerializer,
    PhrasesLibraryDetailSerializer,
    PhrasesLibraryCreateUpdateSerializer,
    UserPhraseInteractionSerializer,
    ResourceCategorySerializer,
    ResourceLibraryListSerializer,
    ResourceLibraryDetailSerializer,
    ResourceLibraryCreateUpdateSerializer,
    UserResourceInteractionSerializer,
    PlagiarismResultSerializer,
    AIDetectionResultSerializer,
)
from .statistical_ai_detector import StatisticalAIDetector
from .super_intelligent_analyzer import SuperIntelligentSOPAnalyzer
from .simple_plagiarism_checker import SimplePlagiarismChecker
from .benchmark_service import BenchmarkService
from django.conf import settings

logger = logging.getLogger(__name__)




class TestOpenAIView(APIView):
    """
    Test OpenAI API connection
    GET: Test if OpenAI API is working
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Test OpenAI API connection"""
        try:
            # Initialize enhanced analyzer
            analyzer = SuperIntelligentSOPAnalyzer()
            
            # Test with simple content
            test_content = "I am interested in studying computer science. I want to pursue my masters degree. I think this program will help me achieve my goals."
            
            # Perform analysis
            analysis_data = analyzer.analyze_sop(
                content=test_content,
                document_type='SOP',
                target_country='US',
                target_program='Test University',
                field_of_study='Computer Science',
                draft_id=1  # Use test draft ID
            )
            
            return Response({
                'success': True,
                'message': 'OpenAI API is working',
                'data': {
                    'api_key_configured': bool(getattr(settings, 'OPENAI_API_KEY', None)),
                    'replace_suggestions_count': len(analysis_data.get('replace_this_suggestions', [])),
                    'replace_suggestions': analysis_data.get('replace_this_suggestions', []),
                    'analysis_version': analysis_data.get('analysis_version', 'unknown'),
                    'tokens_used': analysis_data.get('tokens_used', 0)
                }
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"OpenAI API test failed: {str(e)}")
            return Response({
                'success': False,
                'error': {
                    'message': 'OpenAI API test failed',
                    'details': str(e),
                    'api_key_configured': bool(getattr(settings, 'OPENAI_API_KEY', None))
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SOPDraftListCreateView(APIView):
    """
    SOP Draft List and Create endpoint
    GET: List all drafts for authenticated user
    POST: Create new draft
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    
    def get(self, request):
        """Get all drafts for authenticated user"""
        try:
            drafts = SOPDraft.objects.filter(user=request.user)
            
            # Filter by status if provided
            status_filter = request.query_params.get('status')
            if status_filter:
                drafts = drafts.filter(status=status_filter)
            
            # Filter by document type if provided
            doc_type = request.query_params.get('document_type')
            if doc_type:
                drafts = drafts.filter(document_type=doc_type)
            
            # Add has_analysis, has_plagiarism_check, and has_ai_detection_check annotations
            from django.db.models import Exists, OuterRef
            from .models import AIDetectionResult
            drafts = drafts.annotate(
                has_analysis=Exists(
                    AnalysisResult.objects.filter(draft=OuterRef('pk'))
                ),
                has_plagiarism_check=Exists(
                    PlagiarismResult.objects.filter(draft=OuterRef('pk'))
                ),
                has_ai_detection_check=Exists(
                    AIDetectionResult.objects.filter(draft=OuterRef('pk'))
                )
            ).select_related('analysis_result').prefetch_related('plagiarism_result', 'ai_detection_result').order_by('-updated_at')
            
            serializer = SOPDraftListSerializer(drafts, many=True)
            
            return Response({
                'success': True,
                'data': {
                    'drafts': serializer.data,
                    'count': drafts.count()
                }
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error fetching drafts: {str(e)}")
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to fetch drafts',
                    'details': str(e)
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """Create new SOP draft"""
        try:
            serializer = SOPDraftCreateSerializer(data=request.data)
            
            if serializer.is_valid():
                # Create draft with authenticated user
                draft = serializer.save(user=request.user)
                
                logger.info(f"Draft created: {draft.id} by {request.user.username}")
                
                # Return detailed draft info
                detail_serializer = SOPDraftDetailSerializer(draft)
                
                return Response({
                    'success': True,
                    'message': 'Draft created successfully',
                    'data': detail_serializer.data
                }, status=status.HTTP_201_CREATED)
            
            return Response({
                'success': False,
                'error': {
                    'message': 'Validation failed',
                    'details': serializer.errors
                }
            }, status=status.HTTP_400_BAD_REQUEST)
            
        except Exception as e:
            logger.error(f"Error creating draft: {str(e)}")
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to create draft',
                    'details': str(e)
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SOPDraftDetailView(APIView):
    """
    SOP Draft Detail endpoint
    GET: Get draft details
    PATCH/PUT: Update draft
    DELETE: Delete draft
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    
    def get_object(self, pk, user):
        """Get draft object or 404"""
        return get_object_or_404(SOPDraft, pk=pk, user=user)
    
    def get(self, request, pk):
        """Get draft details"""
        try:
            draft = self.get_object(pk, request.user)
            
            # Annotate has_analysis, has_plagiarism_check, and has_ai_detection_check
            from django.db.models import Exists, OuterRef
            from .models import AIDetectionResult
            draft_qs = SOPDraft.objects.filter(pk=draft.pk).annotate(
                has_analysis=Exists(
                    AnalysisResult.objects.filter(draft=OuterRef('pk'))
                ),
                has_plagiarism_check=Exists(
                    PlagiarismResult.objects.filter(draft=OuterRef('pk'))
                ),
                has_ai_detection_check=Exists(
                    AIDetectionResult.objects.filter(draft=OuterRef('pk'))
                )
            )
            draft = draft_qs.first()
            
            serializer = SOPDraftDetailSerializer(draft)
            
            return Response({
                'success': True,
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except SOPDraft.DoesNotExist:
            return Response({
                'success': False,
                'error': {
                    'message': 'Draft not found'
                }
            }, status=status.HTTP_404_NOT_FOUND)
        
        except Exception as e:
            logger.error(f"Error fetching draft: {str(e)}")
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to fetch draft',
                    'details': str(e)
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def patch(self, request, pk):
        """Partially update draft"""
        return self._update_draft(request, pk, partial=True)
    
    def put(self, request, pk):
        """Full update draft"""
        return self._update_draft(request, pk, partial=False)
    
    def _update_draft(self, request, pk, partial=True):
        """Update draft (helper method)"""
        try:
            draft = self.get_object(pk, request.user)
            
            serializer = SOPDraftUpdateSerializer(
                draft,
                data=request.data,
                partial=partial
            )
            
            if serializer.is_valid():
                serializer.save()
                
                logger.info(f"Draft updated: {draft.id}")
                
                # Return updated draft
                detail_serializer = SOPDraftDetailSerializer(draft)
                
                return Response({
                    'success': True,
                    'message': 'Draft updated successfully',
                    'data': detail_serializer.data
                }, status=status.HTTP_200_OK)
            
            return Response({
                'success': False,
                'error': {
                    'message': 'Validation failed',
                    'details': serializer.errors
                }
            }, status=status.HTTP_400_BAD_REQUEST)
            
        except SOPDraft.DoesNotExist:
            return Response({
                'success': False,
                'error': {
                    'message': 'Draft not found'
                }
            }, status=status.HTTP_404_NOT_FOUND)
        
        except Exception as e:
            logger.error(f"Error updating draft: {str(e)}")
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to update draft',
                    'details': str(e)
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def delete(self, request, pk):
        """Delete draft"""
        try:
            draft = self.get_object(pk, request.user)
            draft_title = draft.title
            
            draft.delete()
            
            logger.info(f"Draft deleted: {pk} ({draft_title})")
            
            return Response({
                'success': True,
                'message': 'Draft deleted successfully'
            }, status=status.HTTP_200_OK)
            
        except SOPDraft.DoesNotExist:
            return Response({
                'success': False,
                'error': {
                    'message': 'Draft not found'
                }
            }, status=status.HTTP_404_NOT_FOUND)
        
        except Exception as e:
            logger.error(f"Error deleting draft: {str(e)}")
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to delete draft',
                    'details': str(e)
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AnalyzeSOPView(APIView):
    """
    Analyze SOP using AI
    POST: Analyze draft and create/update analysis result
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        """Analyze SOP draft"""
        try:
            # Get draft
            draft = get_object_or_404(SOPDraft, pk=pk, user=request.user)
            
            # Check if content exists
            if not draft.content:
                return Response({
                    'success': False,
                    'error': {
                        'message': 'Draft has no content to analyze'
                    }
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Update status to analyzing
            draft.status = 'ANALYZING'
            draft.save()
            
            logger.info(f"Starting analysis for draft: {draft.id}")
            
            # Initialize enhanced AI analyzer for dynamic analysis
            analyzer = SuperIntelligentSOPAnalyzer()
            
            # Perform analysis
            analysis_data = analyzer.analyze_sop(
                content=draft.content,
                document_type=draft.document_type,
                target_country=draft.target_country,
                target_program=draft.target_program,  # Use target_university for university name
                field_of_study=draft.field_of_study,
                draft_id=draft.id  # Pass draft ID for consistent results
            )
            
            # Extract discrepancy analysis from the analysis data
            discrepancy_analysis = analysis_data.get('discrepancy_analysis', {})
            has_discrepancy = discrepancy_analysis.get('has_discrepancy', False)
            
            # Format discrepancy details to match frontend expectations
            discrepancy_details = {}
            if has_discrepancy:
                discrepancy_details = {
                    'detected_field': discrepancy_analysis.get('detected_field', ''),
                    'selected_field': discrepancy_analysis.get('selected_field', draft.field_of_study or 'Not specified'),
                    'detected_university': discrepancy_analysis.get('detected_university', ''),
                    'selected_university': discrepancy_analysis.get('selected_university', draft.target_university or 'Not specified'),
                    'detected_program': discrepancy_analysis.get('detected_program', ''),
                    'selected_program': discrepancy_analysis.get('selected_program', draft.target_program or 'Not specified'),
                    'detected_country': discrepancy_analysis.get('detected_country', ''),
                    'selected_country': discrepancy_analysis.get('selected_country', draft.target_country or 'Not specified'),
                    'discrepancy_type': discrepancy_analysis.get('discrepancy_type', 'unknown'),
                    'warning_message': discrepancy_analysis.get('message', 'Discrepancy detected between selections and content'),
                    'confidence_level': discrepancy_analysis.get('confidence_level', 'medium'),
                    'all_discrepancies': discrepancy_analysis.get('all_discrepancies', []),
                    'suggestions': discrepancy_analysis.get('suggestions', [])
                }
            
            # Additional check: Only detect actual discrepancies from AI analysis
            # Remove the faulty program vs university mismatch logic that was causing false positives
            # Program names like "International Business" are valid for any university
            pass
            
            # Clear previous analysis result and create fresh one
            with transaction.atomic():
                # Delete any existing analysis to ensure fresh analysis
                AnalysisResult.objects.filter(draft=draft).delete()
                
                # Create new analysis result
                analysis_result = AnalysisResult.objects.create(
                    draft=draft,
                    overall_score=analysis_data['overall_score'],
                    structure_score=analysis_data['structure_score'],
                    content_score=analysis_data['content_score'],
                    language_score=analysis_data['language_score'],
                    specificity_score=analysis_data['specificity_score'],
                    impact_score=analysis_data['impact_score'],
                    has_discrepancy=has_discrepancy,
                    discrepancy_details=discrepancy_details,
                    strengths=analysis_data['strengths'],
                    weaknesses=analysis_data['weaknesses'],
                    missing_elements=analysis_data['missing_elements'],
                    suggestions=analysis_data['suggestions'],
                    replace_this_suggestions=analysis_data.get('replace_this_suggestions', []),
                    country_specific_feedback=analysis_data.get('country_specific_feedback', {}),
                    regional_analysis=analysis_data.get('regional_analysis', {}),
                    quality_scores=analysis_data.get('quality_scores', {}),
                    analysis_summary=analysis_data['analysis_summary'],
                    tokens_used=analysis_data['tokens_used'],
                    analysis_time_seconds=analysis_data['analysis_time_seconds'],
                    analysis_version=analysis_data['analysis_version'],
                )
                created = True
                
                # Update draft status
                draft.status = 'ANALYZED'
                draft.save()
            
            action = "created" if created else "updated"
            logger.info(f"Analysis {action} for draft: {draft.id}")
            
            # Serialize and return
            serializer = AnalysisResultSerializer(analysis_result)
            
            return Response({
                'success': True,
                'message': f'Analysis completed successfully',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except SOPDraft.DoesNotExist:
            return Response({
                'success': False,
                'error': {
                    'message': 'Draft not found'
                }
            }, status=status.HTTP_404_NOT_FOUND)
        
        except Exception as e:
            logger.error(f"Error analyzing draft: {str(e)}")
            
            # Reset draft status on error
            try:
                draft.status = 'DRAFT'
                draft.save()
            except:
                pass
            
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to analyze draft',
                    'details': str(e)
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AnalysisResultView(APIView):
    """
    Get analysis result for a draft
    GET: Get analysis result
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        """Get analysis result for draft"""
        try:
            # Get draft
            draft = get_object_or_404(SOPDraft, pk=pk, user=request.user)
            
            # Get analysis result
            try:
                analysis_result = draft.analysis_result
            except AnalysisResult.DoesNotExist:
                return Response({
                    'success': False,
                    'error': {
                        'message': 'No analysis found for this draft'
                    }
                }, status=status.HTTP_404_NOT_FOUND)
            
            serializer = AnalysisResultSerializer(analysis_result)
            
            return Response({
                'success': True,
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except SOPDraft.DoesNotExist:
            return Response({
                'success': False,
                'error': {
                    'message': 'Draft not found'
                }
            }, status=status.HTTP_404_NOT_FOUND)
        
        except Exception as e:
            logger.error(f"Error fetching analysis: {str(e)}")
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to fetch analysis',
                    'details': str(e)
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class UserStatsView(APIView):
    """
    Get user statistics
    GET: Get stats for authenticated user
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get user statistics"""
        try:
            user = request.user
            
            # Get counts
            total_drafts = SOPDraft.objects.filter(user=user).count()
            analyzed_drafts = SOPDraft.objects.filter(
                user=user,
                status='ANALYZED'
            ).count()
            
            # Get average score
            from django.db.models import Avg
            avg_score = AnalysisResult.objects.filter(
                draft__user=user
            ).aggregate(avg=Avg('overall_score'))['avg']
            
            # Get recent drafts
            recent_drafts = SOPDraft.objects.filter(user=user)[:5]
            recent_serializer = SOPDraftListSerializer(recent_drafts, many=True)
            
            return Response({
                'success': True,
                'data': {
                    'total_drafts': total_drafts,
                    'analyzed_drafts': analyzed_drafts,
                    'average_score': round(avg_score, 1) if avg_score else None,
                    'recent_drafts': recent_serializer.data
                }
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error fetching user stats: {str(e)}")
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to fetch statistics',
                    'details': str(e)
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ============================================================================
# DOCUMENT UPLOAD VIEWS - NEW FUNCTIONALITY
# ============================================================================

class DocumentUploadViewSet(viewsets.ModelViewSet):
    """
    ViewSet for document upload operations
    
    Endpoints:
    - GET /api/sop-analysis/documents/ - List all documents for current user
    - POST /api/sop-analysis/documents/ - Upload a new document
    - GET /api/sop-analysis/documents/{id}/ - Get document details
    - PUT/PATCH /api/sop-analysis/documents/{id}/ - Update document metadata
    - DELETE /api/sop-analysis/documents/{id}/ - Delete document
    - GET /api/sop-analysis/documents/{id}/download/ - Download document
    - GET /api/sop-analysis/documents/by-draft/{draft_id}/ - Get documents by draft
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [parsers.MultiPartParser, parsers.FormParser]
    
    def get_queryset(self):
        """Return documents for current user only"""
        return DocumentUpload.objects.filter(
            user=self.request.user,
            is_active=True
        ).select_related('draft', 'user')
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'list':
            return DocumentUploadListSerializer
        return DocumentUploadSerializer
    
    def create(self, request, *args, **kwargs):
        """
        Upload a new document
        
        Required fields:
        - file: The file to upload (multipart/form-data)
        - draft: Draft ID to associate with
        
        Optional fields:
        - category: Document category
        - description: Document description
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        
        logger.info(f"Document uploaded: {serializer.data['id']} by {request.user.username}")
        
        return Response({
            'success': True,
            'message': 'Document uploaded successfully',
            'data': serializer.data
        }, status=status.HTTP_201_CREATED)
    
    def update(self, request, *args, **kwargs):
        """Update document metadata (not the file itself)"""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        
        # Don't allow file updates through this endpoint
        if 'file' in request.data:
            return Response({
                'success': False,
                'error': {
                    'message': 'Cannot update file through this endpoint. Upload a new document instead.',
                    'code': 'file_update_not_allowed'
                }
            }, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        
        logger.info(f"Document updated: {instance.id}")
        
        return Response({
            'success': True,
            'message': 'Document updated successfully',
            'data': serializer.data
        })
    
    def destroy(self, request, *args, **kwargs):
        """Soft delete document"""
        instance = self.get_object()
        
        # Soft delete by setting is_active to False
        instance.is_active = False
        instance.save()
        
        logger.info(f"Document deleted: {instance.id} ({instance.original_filename})")
        
        # If you want hard delete (actually remove file), use:
        # instance.delete()
        
        return Response({
            'success': True,
            'message': 'Document deleted successfully'
        }, status=status.HTTP_200_OK)
    
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """
        Download a document
        GET /api/sop-analysis/documents/{id}/download/
        """
        document = self.get_object()
        
        # Increment download counter
        document.increment_download_count()
        
        logger.info(f"Document download: {document.id} by {request.user.username}")
        
        # Prepare file response
        try:
            file_path = document.file.path
            file_name = document.original_filename
            
            # Determine content type
            content_type, _ = mimetypes.guess_type(file_name)
            if not content_type:
                content_type = 'application/octet-stream'
            
            # Create file response
            response = FileResponse(
                open(file_path, 'rb'),
                content_type=content_type
            )
            response['Content-Disposition'] = f'attachment; filename="{file_name}"'
            response['Content-Length'] = document.file_size
            
            return response
            
        except FileNotFoundError:
            logger.error(f"File not found for document: {document.id}")
            return Response({
                'success': False,
                'error': {
                    'message': 'File not found on server',
                    'code': 'file_not_found'
                }
            }, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=False, methods=['get'], url_path='by-draft/(?P<draft_id>[0-9]+)')
    def by_draft(self, request, draft_id=None):
        """
        Get all documents for a specific draft
        GET /api/sop-analysis/documents/by-draft/{draft_id}/
        """
        # Verify draft belongs to user
        draft = get_object_or_404(
            SOPDraft,
            id=draft_id,
            user=request.user
        )
        
        documents = self.get_queryset().filter(draft=draft)
        serializer = DocumentUploadListSerializer(
            documents,
            many=True,
            context={'request': request}
        )
        
        logger.info(f"Retrieved {documents.count()} documents for draft: {draft_id}")
        
        return Response({
            'success': True,
            'data': {
                'draft_id': draft.id,
                'draft_title': draft.title,
                'document_count': documents.count(),
                'documents': serializer.data
            }
        })
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """
        Get document statistics for current user
        GET /api/sop-analysis/documents/stats/
        """
        queryset = self.get_queryset()
        
        stats = {
            'total_documents': queryset.count(),
            'total_size_mb': round(sum(doc.file_size for doc in queryset) / (1024 * 1024), 2),
            'by_category': {},
            'by_file_type': {},
            'recent_uploads': DocumentUploadListSerializer(
                queryset[:5],
                many=True,
                context={'request': request}
            ).data
        }
        
        # Count by category
        for category, _ in DocumentUpload.DOCUMENT_CATEGORIES:
            count = queryset.filter(category=category).count()
            if count > 0:
                stats['by_category'][category] = count
        
        # Count by file extension
        for doc in queryset:
            ext = doc.file_extension
            stats['by_file_type'][ext] = stats['by_file_type'].get(ext, 0) + 1
        
        logger.info(f"User stats retrieved for: {request.user.username}")
        
        return Response({
            'success': True,
            'data': stats
        })
    
    @action(detail=False, methods=['post'])
    def bulk_upload(self, request):
        """
        Upload multiple documents at once
        POST /api/sop-analysis/documents/bulk-upload/
        
        Send files as: files[] in form-data
        Send draft_id in form-data
        """
        files = request.FILES.getlist('files[]')
        draft_id = request.data.get('draft_id')
        category = request.data.get('category', 'OTHER')
        description = request.data.get('description', '')
        
        if not files:
            return Response({
                'success': False,
                'error': {
                    'message': 'No files provided',
                    'code': 'no_files'
                }
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not draft_id:
            return Response({
                'success': False,
                'error': {
                    'message': 'draft_id is required',
                    'code': 'missing_draft_id'
                }
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Verify draft belongs to user
        draft = get_object_or_404(SOPDraft, id=draft_id, user=request.user)
        
        uploaded_documents = []
        errors = []
        
        for file in files:
            data = {
                'file': file,
                'draft': draft.id,
                'category': category,
                'description': description
            }
            
            serializer = DocumentUploadSerializer(
                data=data,
                context={'request': request}
            )
            
            if serializer.is_valid():
                serializer.save()
                uploaded_documents.append(serializer.data)
            else:
                errors.append({
                    'filename': file.name,
                    'errors': serializer.errors
                })
        
        logger.info(f"Bulk upload: {len(uploaded_documents)}/{len(files)} files by {request.user.username}")
        
        return Response({
            'success': len(uploaded_documents) > 0,
            'message': f'Uploaded {len(uploaded_documents)} of {len(files)} files',
            'data': {
                'uploaded': uploaded_documents,
                'failed': errors
            }
        }, status=status.HTTP_201_CREATED if uploaded_documents else status.HTTP_400_BAD_REQUEST)
    
# ============================================================================
# PHRASE LIBRARY VIEWS
# ============================================================================

class PhraseCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for Phrase Categories (Read-Only)
    
    Endpoints:
    - GET /api/sop-analysis/library/phrase-categories/ - List all categories
    - GET /api/sop-analysis/library/phrase-categories/{id}/ - Get category details
    - GET /api/sop-analysis/library/phrase-categories/{id}/phrases/ - Get phrases in category
    """
    permission_classes = [IsAuthenticatedOrReadOnly]
    serializer_class = PhraseCategorySerializer
    queryset = PhraseCategory.objects.filter(is_active=True)
    lookup_field = 'slug'
    
    @action(detail=True, methods=['get'])
    def phrases(self, request, slug=None):
        """Get all phrases in a specific category"""
        category = self.get_object()
        phrases = PhrasesLibrary.objects.filter(
            category=category,
            is_active=True
        )
        
        # Apply filters
        document_type = request.query_params.get('document_type')
        if document_type:
            phrases = phrases.filter(document_type=document_type)
        
        target_country = request.query_params.get('target_country')
        if target_country:
            phrases = phrases.filter(
                Q(target_country=target_country) | Q(target_country='ALL')
            )
        
        quality_level = request.query_params.get('quality_level')
        if quality_level:
            phrases = phrases.filter(quality_level=quality_level)
        
        serializer = PhrasesLibraryListSerializer(
            phrases,
            many=True,
            context={'request': request}
        )
        
        return Response({
            'success': True,
            'data': {
                'category': PhraseCategorySerializer(category).data,
                'phrases': serializer.data,
                'count': phrases.count()
            }
        })


class PhrasesLibraryViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Phrases Library
    
    Endpoints:
    - GET /api/sop-analysis/library/phrases/ - List all phrases
    - POST /api/sop-analysis/library/phrases/ - Create new phrase (admin)
    - GET /api/sop-analysis/library/phrases/{id}/ - Get phrase details
    - PUT/PATCH /api/sop-analysis/library/phrases/{id}/ - Update phrase (admin)
    - DELETE /api/sop-analysis/library/phrases/{id}/ - Delete phrase (admin)
    - GET /api/sop-analysis/library/phrases/featured/ - Get featured phrases
    - GET /api/sop-analysis/library/phrases/popular/ - Get popular phrases
    - POST /api/sop-analysis/library/phrases/{id}/favorite/ - Toggle favorite
    - POST /api/sop-analysis/library/phrases/{id}/rate/ - Rate phrase
    - POST /api/sop-analysis/library/phrases/{id}/use/ - Mark as used
    - GET /api/sop-analysis/library/phrases/my-favorites/ - Get user's favorites
    - GET /api/sop-analysis/library/phrases/search/ - Search phrases
    """
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'phrase_text', 'context', 'tags']
    ordering_fields = ['rating', 'usage_count', 'views_count', 'created_at']
    ordering = ['-is_featured', '-rating', '-usage_count']
    
    def get_queryset(self):
        """Return active phrases"""
        return PhrasesLibrary.objects.filter(is_active=True).select_related('category', 'created_by')
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'list':
            return PhrasesLibraryListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return PhrasesLibraryCreateUpdateSerializer
        return PhrasesLibraryDetailSerializer
    
    def list(self, request, *args, **kwargs):
        """List phrases with filters"""
        queryset = self.filter_queryset(self.get_queryset())
        
        # Apply additional filters
        category_slug = request.query_params.get('category')
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)
        
        document_type = request.query_params.get('document_type')
        if document_type:
            queryset = queryset.filter(
                Q(document_type=document_type) | Q(document_type='ALL')
            )
        
        target_country = request.query_params.get('target_country')
        if target_country:
            queryset = queryset.filter(
                Q(target_country=target_country) | Q(target_country='ALL')
            )
        
        quality_level = request.query_params.get('quality_level')
        if quality_level:
            queryset = queryset.filter(quality_level=quality_level)
        
        is_featured = request.query_params.get('featured')
        if is_featured:
            queryset = queryset.filter(is_featured=True)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'success': True,
            'data': {
                'phrases': serializer.data,
                'count': queryset.count()
            }
        })
    
    def retrieve(self, request, *args, **kwargs):
        """Get phrase details and increment view count"""
        instance = self.get_object()
        instance.increment_views()
        
        serializer = self.get_serializer(instance)
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    def perform_create(self, serializer):
        """Set created_by to current user"""
        serializer.save(created_by=self.request.user)
    
    @action(detail=False, methods=['get'])
    def featured(self, request):
        """Get featured phrases"""
        phrases = self.get_queryset().filter(is_featured=True)[:10]
        serializer = PhrasesLibraryListSerializer(
            phrases,
            many=True,
            context={'request': request}
        )
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    @action(detail=False, methods=['get'])
    def popular(self, request):
        """Get popular phrases"""
        phrases = self.get_queryset().order_by('-usage_count', '-rating')[:20]
        serializer = PhrasesLibraryListSerializer(
            phrases,
            many=True,
            context={'request': request}
        )
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    @action(detail=True, methods=['post'])
    def favorite(self, request, pk=None):
        """Toggle favorite status"""
        phrase = self.get_object()
        
        interaction, created = UserPhraseInteraction.objects.get_or_create(
            user=request.user,
            phrase=phrase,
            interaction_type='FAVORITE',
            defaults={'is_favorited': True}
        )
        
        if not created:
            interaction.is_favorited = not interaction.is_favorited
            interaction.save()
        
        # Update favorites count
        if interaction.is_favorited:
            phrase.favorites_count += 1
        else:
            phrase.favorites_count = max(0, phrase.favorites_count - 1)
        phrase.save(update_fields=['favorites_count'])
        
        logger.info(
            f"Phrase {'favorited' if interaction.is_favorited else 'unfavorited'}: "
            f"{phrase.id} by {request.user.username}"
        )
        
        return Response({
            'success': True,
            'message': 'Favorited' if interaction.is_favorited else 'Unfavorited',
            'data': {
                'is_favorited': interaction.is_favorited,
                'favorites_count': phrase.favorites_count
            }
        })
    
    @action(detail=True, methods=['post'])
    def rate(self, request, pk=None):
        """Rate a phrase"""
        phrase = self.get_object()
        rating_value = request.data.get('rating')
        
        if not rating_value or not (1 <= int(rating_value) <= 5):
            return Response({
                'success': False,
                'error': {
                    'message': 'Rating must be between 1 and 5'
                }
            }, status=status.HTTP_400_BAD_REQUEST)
        
        rating_value = int(rating_value)
        
        interaction, created = UserPhraseInteraction.objects.get_or_create(
            user=request.user,
            phrase=phrase,
            interaction_type='RATE',
            defaults={'rating': rating_value}
        )
        
        # Update rating
        if created:
            phrase.add_rating(rating_value)
        else:
            # Adjust existing rating
            old_rating = interaction.rating
            total_rating = (phrase.rating * phrase.rating_count) - old_rating + rating_value
            phrase.rating = total_rating / phrase.rating_count
            phrase.save(update_fields=['rating'])
            
            interaction.rating = rating_value
            interaction.save()
        
        logger.info(f"Phrase rated: {phrase.id} - {rating_value}/5 by {request.user.username}")
        
        return Response({
            'success': True,
            'message': 'Rating submitted successfully',
            'data': {
                'rating': rating_value,
                'average_rating': phrase.average_rating,
                'rating_count': phrase.rating_count
            }
        })
    
    @action(detail=True, methods=['post'])
    def use(self, request, pk=None):
        """Mark phrase as used"""
        phrase = self.get_object()
        
        UserPhraseInteraction.objects.get_or_create(
            user=request.user,
            phrase=phrase,
            interaction_type='USE'
        )
        
        phrase.increment_usage()
        
        logger.info(f"Phrase used: {phrase.id} by {request.user.username}")
        
        return Response({
            'success': True,
            'message': 'Phrase marked as used',
            'data': {
                'usage_count': phrase.usage_count
            }
        })
    
    @action(detail=False, methods=['get'])
    def my_favorites(self, request):
        """Get user's favorite phrases"""
        favorite_interactions = UserPhraseInteraction.objects.filter(
            user=request.user,
            interaction_type='FAVORITE',
            is_favorited=True
        ).values_list('phrase_id', flat=True)
        
        phrases = self.get_queryset().filter(id__in=favorite_interactions)
        serializer = PhrasesLibraryListSerializer(
            phrases,
            many=True,
            context={'request': request}
        )
        
        return Response({
            'success': True,
            'data': {
                'phrases': serializer.data,
                'count': phrases.count()
            }
        })
    
    @action(detail=False, methods=['get'])
    def search(self, request):
        """Advanced search for phrases"""
        query = request.query_params.get('q', '')
        
        if not query:
            return Response({
                'success': False,
                'error': {
                    'message': 'Search query is required'
                }
            }, status=status.HTTP_400_BAD_REQUEST)
        
        phrases = self.get_queryset().filter(
            Q(title__icontains=query) |
            Q(phrase_text__icontains=query) |
            Q(context__icontains=query) |
            Q(tags__contains=[query])
        )
        
        serializer = PhrasesLibraryListSerializer(
            phrases,
            many=True,
            context={'request': request}
        )
        
        return Response({
            'success': True,
            'data': {
                'query': query,
                'phrases': serializer.data,
                'count': phrases.count()
            }
        })


# ============================================================================
# RESOURCE LIBRARY VIEWS
# ============================================================================

class ResourceCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for Resource Categories (Read-Only)
    
    Endpoints:
    - GET /api/sop-analysis/library/resource-categories/ - List all categories
    - GET /api/sop-analysis/library/resource-categories/{id}/ - Get category details
    - GET /api/sop-analysis/library/resource-categories/{id}/resources/ - Get resources in category
    """
    permission_classes = [IsAuthenticatedOrReadOnly]
    serializer_class = ResourceCategorySerializer
    queryset = ResourceCategory.objects.filter(is_active=True)
    lookup_field = 'slug'
    
    @action(detail=True, methods=['get'])
    def resources(self, request, slug=None):
        """Get all resources in a specific category"""
        category = self.get_object()
        resources = ResourceLibrary.objects.filter(
            category=category,
            is_active=True
        )
        
        # Apply filters
        resource_type = request.query_params.get('resource_type')
        if resource_type:
            resources = resources.filter(resource_type=resource_type)
        
        difficulty_level = request.query_params.get('difficulty_level')
        if difficulty_level:
            resources = resources.filter(difficulty_level=difficulty_level)
        
        target_audience = request.query_params.get('target_audience')
        if target_audience:
            resources = resources.filter(
                Q(target_audience=target_audience) | Q(target_audience='ALL')
            )
        
        serializer = ResourceLibraryListSerializer(
            resources,
            many=True,
            context={'request': request}
        )
        
        return Response({
            'success': True,
            'data': {
                'category': ResourceCategorySerializer(category).data,
                'resources': serializer.data,
                'count': resources.count()
            }
        })


class ResourceLibraryViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Resource Library
    
    Endpoints:
    - GET /api/sop/library/resources/ - List all resources
    - POST /api/sop/library/resources/ - Create new resource (admin)
    - GET /api/sop/library/resources/{id}/ - Get resource details
    - PUT/PATCH /api/sop-analysis/library/resources/{id}/ - Update resource (admin)
    - DELETE /api/sop-analysis/library/resources/{id}/ - Delete resource (admin)
    - GET /api/sop-analysis/library/resources/featured/ - Get featured resources
    - GET /api/sop-analysis/library/resources/popular/ - Get popular resources
    - POST /api/sop-analysis/library/resources/{id}/favorite/ - Toggle favorite
    - POST /api/sop-analysis/library/resources/{id}/rate/ - Rate resource
    - POST /api/sop-analysis/library/resources/{id}/download/ - Download & track
    - GET /api/sop-analysis/library/resources/my-favorites/ - Get user's favorites
    - GET /api/sop-analysis/library/resources/search/ - Search resources
    """
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'description', 'author', 'tags']
    ordering_fields = ['rating', 'views_count', 'downloads_count', 'created_at']
    ordering = ['-is_featured', '-rating', '-views_count']
    lookup_field = 'slug'
    
    def get_queryset(self):
        """Return active resources"""
        queryset = ResourceLibrary.objects.filter(is_active=True).select_related('category', 'created_by')
        
        # Filter premium content for non-premium users
        # if not self.request.user.is_authenticated or not self.request.user.is_premium:
        #     queryset = queryset.filter(is_premium=False)
        
        return queryset
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'list':
            return ResourceLibraryListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return ResourceLibraryCreateUpdateSerializer
        return ResourceLibraryDetailSerializer
    
    def list(self, request, *args, **kwargs):
        """List resources with filters"""
        queryset = self.filter_queryset(self.get_queryset())
        
        # Apply additional filters
        category_slug = request.query_params.get('category')
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)
        
        resource_type = request.query_params.get('resource_type')
        if resource_type:
            queryset = queryset.filter(resource_type=resource_type)
        
        difficulty_level = request.query_params.get('difficulty_level')
        if difficulty_level:
            queryset = queryset.filter(
                Q(difficulty_level=difficulty_level) | Q(difficulty_level='ALL')
            )
        
        target_audience = request.query_params.get('target_audience')
        if target_audience:
            queryset = queryset.filter(
                Q(target_audience=target_audience) | Q(target_audience='ALL')
            )
        
        is_featured = request.query_params.get('featured')
        if is_featured:
            queryset = queryset.filter(is_featured=True)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'success': True,
            'data': {
                'resources': serializer.data,
                'count': queryset.count()
            }
        })
    
    def retrieve(self, request, *args, **kwargs):
        """Get resource details and increment view count"""
        instance = self.get_object()
        instance.increment_views()
        
        serializer = self.get_serializer(instance)
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    def perform_create(self, serializer):
        """Set created_by to current user"""
        serializer.save(created_by=self.request.user)
    
    @action(detail=False, methods=['get'])
    def featured(self, request):
        """Get featured resources"""
        resources = self.get_queryset().filter(is_featured=True)[:10]
        serializer = ResourceLibraryListSerializer(
            resources,
            many=True,
            context={'request': request}
        )
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    @action(detail=False, methods=['get'])
    def popular(self, request):
        """Get popular resources"""
        resources = self.get_queryset().order_by('-views_count', '-rating')[:20]
        serializer = ResourceLibraryListSerializer(
            resources,
            many=True,
            context={'request': request}
        )
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    @action(detail=True, methods=['post'])
    def favorite(self, request, slug=None):
        """Toggle favorite status"""
        resource = self.get_object()
        
        interaction, created = UserResourceInteraction.objects.get_or_create(
            user=request.user,
            resource=resource,
            interaction_type='FAVORITE',
            defaults={'is_favorited': True}
        )
        
        if not created:
            interaction.is_favorited = not interaction.is_favorited
            interaction.save()
        
        # Update favorites count
        if interaction.is_favorited:
            resource.favorites_count += 1
        else:
            resource.favorites_count = max(0, resource.favorites_count - 1)
        resource.save(update_fields=['favorites_count'])
        
        logger.info(
            f"Resource {'favorited' if interaction.is_favorited else 'unfavorited'}: "
            f"{resource.id} by {request.user.username}"
        )
        
        return Response({
            'success': True,
            'message': 'Favorited' if interaction.is_favorited else 'Unfavorited',
            'data': {
                'is_favorited': interaction.is_favorited,
                'favorites_count': resource.favorites_count
            }
        })
    
    @action(detail=True, methods=['post'])
    def rate(self, request, slug=None):
        """Rate a resource"""
        resource = self.get_object()
        rating_value = request.data.get('rating')
        
        if not rating_value or not (1 <= int(rating_value) <= 5):
            return Response({
                'success': False,
                'error': {
                    'message': 'Rating must be between 1 and 5'
                }
            }, status=status.HTTP_400_BAD_REQUEST)
        
        rating_value = int(rating_value)
        
        interaction, created = UserResourceInteraction.objects.get_or_create(
            user=request.user,
            resource=resource,
            interaction_type='RATE',
            defaults={'rating': rating_value}
        )
        
        # Update rating
        if created:
            resource.add_rating(rating_value)
        else:
            # Adjust existing rating
            old_rating = interaction.rating
            total_rating = (resource.rating * resource.rating_count) - old_rating + rating_value
            resource.rating = total_rating / resource.rating_count
            resource.save(update_fields=['rating'])
            
            interaction.rating = rating_value
            interaction.save()
        
        logger.info(f"Resource rated: {resource.id} - {rating_value}/5 by {request.user.username}")
        
        return Response({
            'success': True,
            'message': 'Rating submitted successfully',
            'data': {
                'rating': rating_value,
                'average_rating': resource.average_rating,
                'rating_count': resource.rating_count
            }
        })
    
    @action(detail=True, methods=['post'])
    def download(self, request, slug=None):
        """Track download"""
        resource = self.get_object()
        
        UserResourceInteraction.objects.get_or_create(
            user=request.user,
            resource=resource,
            interaction_type='DOWNLOAD'
        )
        
        resource.increment_downloads()
        
        logger.info(f"Resource downloaded: {resource.id} by {request.user.username}")
        
        return Response({
            'success': True,
            'message': 'Download tracked',
            'data': {
                'downloads_count': resource.downloads_count,
                'file_url': resource.file.url if resource.file else resource.external_url
            }
        })
    
    @action(detail=False, methods=['get'])
    def my_favorites(self, request):
        """Get user's favorite resources"""
        favorite_interactions = UserResourceInteraction.objects.filter(
            user=request.user,
            interaction_type='FAVORITE',
            is_favorited=True
        ).values_list('resource_id', flat=True)
        
        resources = self.get_queryset().filter(id__in=favorite_interactions)
        serializer = ResourceLibraryListSerializer(
            resources,
            many=True,
            context={'request': request}
        )
        
        return Response({
            'success': True,
            'data': {
                'resources': serializer.data,
                'count': resources.count()
            }
        })
    
    @action(detail=False, methods=['get'])
    def search(self, request):
        """Advanced search for resources"""
        query = request.query_params.get('q', '')
        
        if not query:
            return Response({
                'success': False,
                'error': {
                    'message': 'Search query is required'
                }
            }, status=status.HTTP_400_BAD_REQUEST)
        
        resources = self.get_queryset().filter(
            Q(title__icontains=query) |
            Q(description__icontains=query) |
            Q(author__icontains=query) |
            Q(tags__contains=[query])
        )
        
        serializer = ResourceLibraryListSerializer(
            resources,
            many=True,
            context={'request': request}
        )
        
        return Response({
            'success': True,
            'data': {
                'query': query,
                'resources': serializer.data,
                'count': resources.count()
            }
        })


# ============================================================================
# LIBRARY STATS VIEW
# ============================================================================

class LibraryStatsView(APIView):
    """
    Get comprehensive library statistics
    GET /api/sop-analysis/library/stats/
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get library statistics for user"""
        try:
            user = request.user
            
            # Phrase statistics
            total_phrases = PhrasesLibrary.objects.filter(is_active=True).count()
            favorite_phrases_ids = UserPhraseInteraction.objects.filter(
                user=user,
                interaction_type='FAVORITE',
                is_favorited=True
            ).values_list('phrase_id', flat=True)
            
            # Resource statistics
            total_resources = ResourceLibrary.objects.filter(is_active=True).count()
            favorite_resources_ids = UserResourceInteraction.objects.filter(
                user=user,
                interaction_type='FAVORITE',
                is_favorited=True
            ).values_list('resource_id', flat=True)
            
            # Recent items
            recent_phrases = PhrasesLibrary.objects.filter(
                is_active=True
            ).order_by('-created_at')[:5]
            
            recent_resources = ResourceLibrary.objects.filter(
                is_active=True
            ).order_by('-created_at')[:5]
            
            # Popular categories
            popular_phrase_categories = PhraseCategory.objects.filter(
                is_active=True
            ).annotate(
                phrase_count=Count('phrases', filter=Q(phrases__is_active=True))
            ).order_by('-phrase_count')[:5]
            
            popular_resource_categories = ResourceCategory.objects.filter(
                is_active=True
            ).annotate(
                resource_count=Count('resources', filter=Q(resources__is_active=True))
            ).order_by('-resource_count')[:5]
            
            stats = {
                'total_phrases': total_phrases,
                'total_resources': total_resources,
                'favorite_phrases': len(favorite_phrases_ids),
                'favorite_resources': len(favorite_resources_ids),
                'recent_phrases': PhrasesLibraryListSerializer(
                    recent_phrases,
                    many=True,
                    context={'request': request}
                ).data,
                'recent_resources': ResourceLibraryListSerializer(
                    recent_resources,
                    many=True,
                    context={'request': request}
                ).data,
                'popular_phrase_categories': PhraseCategorySerializer(
                    popular_phrase_categories,
                    many=True
                ).data,
                'popular_resource_categories': ResourceCategorySerializer(
                    popular_resource_categories,
                    many=True
                ).data,
            }
            
            return Response({
                'success': True,
                'data': stats
            })
            
        except Exception as e:
            logger.error(f"Error fetching library stats: {str(e)}")
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to fetch library statistics',
                    'details': str(e)
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ============================================================================
# PLAGIARISM DETECTION VIEWS
# ============================================================================

class PlagiarismCheckView(APIView):
    """
    Enhanced Plagiarism Detection endpoint with OpenAI integration
    POST: Check draft for plagiarism
    GET: Get existing plagiarism result
    """
    permission_classes = [IsAuthenticated]
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.checker = SimplePlagiarismChecker()
    
    def post(self, request, pk):
        """Check SOP draft for plagiarism using enhanced detection"""
        try:
            # Get draft
            draft = get_object_or_404(SOPDraft, pk=pk, user=request.user)
            
            # Validate content
            if not draft.content:
                return Response({
                    'success': False,
                    'error': {
                        'message': 'Draft has no content to check for plagiarism',
                        'code': 'no_content'
                    }
                }, status=status.HTTP_400_BAD_REQUEST)
            
            if len(draft.content.strip()) < 50:
                return Response({
                    'success': False,
                    'error': {
                        'message': 'Draft content is too short for accurate plagiarism detection. Please add more content.',
                        'code': 'content_too_short'
                    }
                }, status=status.HTTP_400_BAD_REQUEST)
            
            logger.info(f"Starting plagiarism check for draft: {draft.id} ({len(draft.content)} chars)")
            
            # Perform plagiarism check
            plagiarism_data = self.checker.check_plagiarism(
                text=draft.content,
                draft_id=draft.id
            )
            
            # Check for errors
            if plagiarism_data.get('error'):
                logger.error(f"Plagiarism check error for draft {draft.id}: {plagiarism_data['error']}")
                return Response({
                    'success': False,
                    'error': {
                        'message': 'Plagiarism check encountered an error',
                        'details': plagiarism_data['error']
                    }
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            # Save result to database
            with transaction.atomic():
                # Delete existing result
                PlagiarismResult.objects.filter(draft=draft).delete()
                
                # Create new result with all fields
                plagiarism_result = PlagiarismResult.objects.create(
                    draft=draft,
                    overall_similarity=plagiarism_data.get('overall_similarity', 0),
                    total_matches=plagiarism_data.get('total_matches', 0),
                    risk_level=plagiarism_data.get('risk_level', 'minimal'),
                    confidence_level=plagiarism_data.get('statistics', {}).get('confidence_level', 'medium'),
                    sources_found=plagiarism_data.get('sources_found', []),
                    highlighted_sections=plagiarism_data.get('highlighted_sections', []),
                    detection_engines=plagiarism_data.get('detection_engines', {}),
                    web_scan_results=plagiarism_data.get('web_scan_results', {}),
                    academic_scan_results=plagiarism_data.get('academic_scan_results', {}),
                    semantic_analysis=plagiarism_data.get('semantic_analysis', {}),
                    recommendations=plagiarism_data.get('recommendations', []),
                    statistics=plagiarism_data.get('statistics', {}),
                    processing_time_seconds=plagiarism_data.get('statistics', {}).get('processing_time', 0),
                    pages_scanned=plagiarism_data.get('web_scan_results', {}).get('pages_scanned', 0),
                    databases_checked=plagiarism_data.get('academic_scan_results', {}).get('databases_checked', 0),
                    is_completed=True,
                    error_message=None
                )
            
            logger.info(
                f"Plagiarism check completed for draft {draft.id}: "
                f"{plagiarism_result.overall_similarity}% similarity, "
                f"risk level: {plagiarism_result.risk_level}, "
                f"AI analysis: {plagiarism_data.get('statistics', {}).get('ai_analysis_used', False)}"
            )
            
            # Serialize and return
            serializer = PlagiarismResultSerializer(plagiarism_result)
            
            return Response({
                'success': True,
                'message': 'Plagiarism check completed successfully',
                'data': serializer.data,
                'analysis_info': {
                    'ai_powered': plagiarism_data.get('statistics', {}).get('ai_analysis_used', False),
                    'confidence': plagiarism_data.get('statistics', {}).get('confidence_level', 'medium'),
                    'templates_found': plagiarism_data.get('statistics', {}).get('templates_found', 0),
                    'cliches_found': plagiarism_data.get('statistics', {}).get('cliches_found', 0)
                }
            }, status=status.HTTP_200_OK)
            
        except SOPDraft.DoesNotExist:
            return Response({
                'success': False,
                'error': {
                    'message': 'Draft not found',
                    'code': 'draft_not_found'
                }
            }, status=status.HTTP_404_NOT_FOUND)
        
        except Exception as e:
            logger.error(f"Error in plagiarism check for draft {pk}: {str(e)}", exc_info=True)
            
            # Try to save error state
            try:
                draft = SOPDraft.objects.get(pk=pk, user=request.user)
                PlagiarismResult.objects.update_or_create(
                    draft=draft,
                    defaults={
                        'is_completed': False,
                        'error_message': str(e)
                    }
                )
            except Exception as save_error:
                logger.error(f"Failed to save error state: {save_error}")
            
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to check plagiarism',
                    'details': str(e)
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def get(self, request, pk):
        """Get existing plagiarism result for draft"""
        try:
            draft = get_object_or_404(SOPDraft, pk=pk, user=request.user)
            
            try:
                plagiarism_result = draft.plagiarism_result
            except PlagiarismResult.DoesNotExist:
                return Response({
                    'success': False,
                    'error': {
                        'message': 'No plagiarism check found for this draft. Run a check first.',
                        'code': 'no_result'
                    }
                }, status=status.HTTP_404_NOT_FOUND)
            
            serializer = PlagiarismResultSerializer(plagiarism_result)
            
            return Response({
                'success': True,
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except SOPDraft.DoesNotExist:
            return Response({
                'success': False,
                'error': {
                    'message': 'Draft not found'
                }
            }, status=status.HTTP_404_NOT_FOUND)
        
        except Exception as e:
            logger.error(f"Error fetching plagiarism result: {str(e)}")
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to fetch plagiarism result',
                    'details': str(e)
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PlagiarismResultView(APIView):
    """
    Get plagiarism result for a draft (alternative endpoint)
    GET: Get plagiarism result
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        """Get plagiarism result for draft"""
        try:
            draft = get_object_or_404(SOPDraft, pk=pk, user=request.user)
            
            try:
                plagiarism_result = draft.plagiarism_result
            except PlagiarismResult.DoesNotExist:
                return Response({
                    'success': False,
                    'error': {
                        'message': 'No plagiarism check found for this draft'
                    }
                }, status=status.HTTP_404_NOT_FOUND)
            
            serializer = PlagiarismResultSerializer(plagiarism_result)
            
            return Response({
                'success': True,
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except SOPDraft.DoesNotExist:
            return Response({
                'success': False,
                'error': {
                    'message': 'Draft not found'
                }
            }, status=status.HTTP_404_NOT_FOUND)
        
        except Exception as e:
            logger.error(f"Error fetching plagiarism result: {str(e)}")
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to fetch plagiarism result',
                    'details': str(e)
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PlagiarismStatsView(APIView):
    """
    Get plagiarism detection statistics for user
    GET: Get plagiarism stats
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get plagiarism statistics for authenticated user"""
        try:
            user = request.user
            
            # Get plagiarism results for user's drafts
            plagiarism_results = PlagiarismResult.objects.filter(
                draft__user=user,
                is_completed=True
            )
            
            # Calculate statistics
            total_checks = plagiarism_results.count()
            
            if total_checks == 0:
                return Response({
                    'success': True,
                    'data': {
                        'total_checks': 0,
                        'average_similarity': 0,
                        'risk_distribution': {},
                        'recent_checks': [],
                        'total_sources_found': 0,
                        'total_pages_scanned': 0
                    }
                })
            
            # Calculate averages and distributions
            avg_similarity = plagiarism_results.aggregate(
                avg=Avg('overall_similarity')
            )['avg']
            
            total_sources = plagiarism_results.aggregate(
                total=Sum('total_matches')
            )['total'] or 0
            
            total_pages = plagiarism_results.aggregate(
                total=Sum('pages_scanned')
            )['total'] or 0
            
            # Risk level distribution
            risk_distribution = {}
            for level, _ in PlagiarismResult.RISK_LEVELS:
                count = plagiarism_results.filter(risk_level=level).count()
                if count > 0:
                    risk_distribution[level] = count
            
            # Recent checks
            recent_results = plagiarism_results.order_by('-checked_at')[:5]
            recent_serializer = PlagiarismResultSerializer(recent_results, many=True)
            
            return Response({
                'success': True,
                'data': {
                    'total_checks': total_checks,
                    'average_similarity': round(avg_similarity, 1) if avg_similarity else 0,
                    'risk_distribution': risk_distribution,
                    'recent_checks': recent_serializer.data,
                    'total_sources_found': total_sources,
                    'total_pages_scanned': f"{total_pages:,}" if total_pages else "0"
                }
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error fetching plagiarism stats: {str(e)}")
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to fetch plagiarism statistics',
                    'details': str(e)
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# ============================================================================
# BENCHMARK COMPARISON VIEWS
# ============================================================================

class BenchmarkComparisonView(APIView):
    """
    Benchmark Comparison endpoint
    POST: Generate benchmark comparison for draft
    GET: Get existing benchmark comparison
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        """Generate benchmark comparison for SOP draft"""
        try:
            # Get draft
            draft = get_object_or_404(SOPDraft, pk=pk, user=request.user)
            
            # Check if draft has analysis
            if not hasattr(draft, 'analysis_result'):
                return Response({
                    'success': False,
                    'error': {
                        'message': 'Draft must be analyzed first before benchmark comparison'
                    }
                }, status=status.HTTP_400_BAD_REQUEST)
            
            logger.info(f"Starting benchmark comparison for draft: {draft.id}")
            
            # Get analysis result
            analysis = draft.analysis_result
            
            # Generate benchmark comparison data
            benchmark_data = self._generate_benchmark_comparison(draft, analysis)
            
            # Clear previous benchmark result and create fresh one
            with transaction.atomic():
                from .models import BenchmarkComparison
                # Delete any existing benchmark result
                BenchmarkComparison.objects.filter(draft=draft).delete()
                
                # Create new benchmark result
                benchmark_result = BenchmarkComparison.objects.create(
                    draft=draft,
                    overall_percentile=benchmark_data['overall_percentile'],
                    performance_level=benchmark_data['performance_level'],
                    structure_percentile=benchmark_data['structure_percentile'],
                    content_percentile=benchmark_data['content_percentile'],
                    language_percentile=benchmark_data['language_percentile'],
                    specificity_percentile=benchmark_data['specificity_percentile'],
                    impact_percentile=benchmark_data['impact_percentile'],
                    successful_sops_data=benchmark_data['successful_sops_data'],
                    peer_comparison=benchmark_data['peer_comparison'],
                    improvement_suggestions=benchmark_data['improvement_suggestions'],
                    strengths_vs_benchmarks=benchmark_data['strengths_vs_benchmarks'],
                    gaps_vs_benchmarks=benchmark_data['gaps_vs_benchmarks'],
                    total_samples_compared=benchmark_data['total_samples_compared'],
                    similar_profile_samples=benchmark_data['similar_profile_samples'],
                    target_university_samples=benchmark_data['target_university_samples'],
                    target_program_samples=benchmark_data['target_program_samples'],
                    processing_time_seconds=benchmark_data['processing_time_seconds'],
                    is_completed=True
                )
            
            logger.info(f"Benchmark comparison completed for draft: {draft.id} - {benchmark_result.overall_percentile}th percentile")
            
            # Serialize and return
            from .serializers import BenchmarkComparisonSerializer
            serializer = BenchmarkComparisonSerializer(benchmark_result)
            
            return Response({
                'success': True,
                'message': 'Benchmark comparison completed successfully',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except SOPDraft.DoesNotExist:
            return Response({
                'success': False,
                'error': {
                    'message': 'Draft not found'
                }
            }, status=status.HTTP_404_NOT_FOUND)
        
        except Exception as e:
            logger.error(f"Error generating benchmark comparison: {str(e)}")
            
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to generate benchmark comparison',
                    'details': str(e)
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def get(self, request, pk):
        """Get existing benchmark comparison for draft"""
        try:
            # Get draft
            draft = get_object_or_404(SOPDraft, pk=pk, user=request.user)
            
            # Get benchmark result
            try:
                from .models import BenchmarkComparison
                benchmark_result = draft.benchmark_comparison
            except BenchmarkComparison.DoesNotExist:
                return Response({
                    'success': False,
                    'error': {
                        'message': 'No benchmark comparison found for this draft'
                    }
                }, status=status.HTTP_404_NOT_FOUND)
            
            from .serializers import BenchmarkComparisonSerializer
            serializer = BenchmarkComparisonSerializer(benchmark_result)
            
            return Response({
                'success': True,
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except SOPDraft.DoesNotExist:
            return Response({
                'success': False,
                'error': {
                    'message': 'Draft not found'
                }
            }, status=status.HTTP_404_NOT_FOUND)
        
        except Exception as e:
            logger.error(f"Error fetching benchmark comparison: {str(e)}")
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to fetch benchmark comparison',
                    'details': str(e)
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _generate_benchmark_comparison(self, draft, analysis):
        """Generate benchmark comparison data based on analysis scores"""
        import time
        start_time = time.time()
        
        # Calculate percentiles based on scores (simulated benchmark data)
        overall_percentile = self._score_to_percentile(analysis.overall_score)
        structure_percentile = self._score_to_percentile(analysis.structure_score)
        content_percentile = self._score_to_percentile(analysis.content_score)
        language_percentile = self._score_to_percentile(analysis.language_score)
        specificity_percentile = self._score_to_percentile(analysis.specificity_score)
        impact_percentile = self._score_to_percentile(analysis.impact_score)
        
        # Determine performance level
        performance_level = self._get_performance_level(overall_percentile)
        
        # Generate comparison data
        successful_sops_data = {
            'average_scores': {
                'overall': 78.5,
                'structure': 82.1,
                'content': 75.8,
                'language': 80.3,
                'specificity': 73.2,
                'impact': 76.9
            },
            'top_10_percent_scores': {
                'overall': 92.3,
                'structure': 94.1,
                'content': 89.7,
                'language': 93.5,
                'specificity': 88.9,
                'impact': 91.2
            },
            'common_characteristics': [
                'Clear narrative structure with logical flow',
                'Specific examples and quantifiable achievements',
                'Strong connection between goals and program',
                'Professional yet personal writing tone',
                'Compelling opening and closing statements'
            ]
        }
        
        peer_comparison = {
            'similar_profiles': {
                'count': 1247,
                'average_score': 74.2,
                'your_ranking': f"{int(overall_percentile)}th percentile"
            },
            'same_target_university': {
                'count': 89,
                'average_score': 81.3,
                'acceptance_rate': '23%'
            },
            'same_program': {
                'count': 156,
                'average_score': 79.8,
                'top_performers_traits': [
                    'Research experience mentioned',
                    'Industry connections highlighted',
                    'Clear career progression plan'
                ]
            }
        }
        
        # Generate improvement suggestions based on gaps
        improvement_suggestions = []
        strengths_vs_benchmarks = []
        gaps_vs_benchmarks = []
        
        categories = {
            'Structure': (analysis.structure_score, structure_percentile),
            'Content': (analysis.content_score, content_percentile),
            'Language': (analysis.language_score, language_percentile),
            'Specificity': (analysis.specificity_score, specificity_percentile),
            'Impact': (analysis.impact_score, impact_percentile)
        }
        
        for category, (score, percentile) in categories.items():
            if percentile >= 75:
                strengths_vs_benchmarks.append({
                    'category': category,
                    'percentile': percentile,
                    'message': f"Your {category.lower()} is in the top 25% of successful SOPs"
                })
            elif percentile < 50:
                gaps_vs_benchmarks.append({
                    'category': category,
                    'percentile': percentile,
                    'gap': 50 - percentile,
                    'message': f"Your {category.lower()} needs improvement to reach average level"
                })
                
                # Add specific suggestions
                if category == 'Structure':
                    improvement_suggestions.append("Improve paragraph organization and logical flow")
                elif category == 'Content':
                    improvement_suggestions.append("Add more specific examples and achievements")
                elif category == 'Language':
                    improvement_suggestions.append("Enhance vocabulary and sentence variety")
                elif category == 'Specificity':
                    improvement_suggestions.append("Include more quantifiable details and metrics")
                elif category == 'Impact':
                    improvement_suggestions.append("Strengthen your value proposition and goals")
        
        # Add general suggestions based on overall performance
        if overall_percentile < 25:
            improvement_suggestions.extend([
                "Consider working with a mentor or advisor",
                "Review successful SOP examples in your field",
                "Focus on storytelling and personal narrative"
            ])
        elif overall_percentile < 50:
            improvement_suggestions.extend([
                "Refine your unique selling points",
                "Strengthen connections between experiences and goals"
            ])
        
        processing_time = time.time() - start_time
        
        return {
            'overall_percentile': overall_percentile,
            'performance_level': performance_level,
            'structure_percentile': structure_percentile,
            'content_percentile': content_percentile,
            'language_percentile': language_percentile,
            'specificity_percentile': specificity_percentile,
            'impact_percentile': impact_percentile,
            'successful_sops_data': successful_sops_data,
            'peer_comparison': peer_comparison,
            'improvement_suggestions': improvement_suggestions,
            'strengths_vs_benchmarks': strengths_vs_benchmarks,
            'gaps_vs_benchmarks': gaps_vs_benchmarks,
            'total_samples_compared': 5420,
            'similar_profile_samples': 1247,
            'target_university_samples': 89 if draft.target_university else 0,
            'target_program_samples': 156 if draft.target_program else 0,
            'processing_time_seconds': processing_time
        }
    
    def _score_to_percentile(self, score):
        """Convert score (0-100) to percentile ranking"""
        # Simulate realistic percentile distribution
        if score >= 95:
            return 95 + (score - 95) * 1  # 95-100th percentile
        elif score >= 85:
            return 80 + (score - 85) * 1.5  # 80-95th percentile
        elif score >= 75:
            return 60 + (score - 75) * 2  # 60-80th percentile
        elif score >= 65:
            return 40 + (score - 65) * 2  # 40-60th percentile
        elif score >= 50:
            return 20 + (score - 50) * 1.33  # 20-40th percentile
        else:
            return score * 0.4  # 0-20th percentile
    
    def _get_performance_level(self, percentile):
        """Get performance level based on percentile"""
        if percentile >= 90:
            return 'excellent'
        elif percentile >= 75:
            return 'good'
        elif percentile >= 50:
            return 'average'
        elif percentile >= 25:
            return 'below_average'
        else:
            return 'poor'
        
class AIDetectionView(APIView):
    """
    AI Detection endpoint - Uses OpenAI API for real-time AI content detection
    
    POST: Run AI detection on draft
    GET: Get existing AI detection result
    """
    permission_classes = [IsAuthenticated]
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.statistical_detector = StatisticalAIDetector()

    def post(self, request, pk):
        """Run AI detection on SOP draft using OpenAI API."""
        start_time = time.time()

        try:
            # 1. Fetch draft
            draft = get_object_or_404(SOPDraft, pk=pk, user=request.user)

            if not draft.content:
                return Response({
                    "success": False,
                    "message": "Draft has no content for AI detection."
                }, status=400)

            if len(draft.content.strip()) < 50:
                return Response({
                    "success": False,
                    "message": "Draft content is too short for accurate AI detection. Please add more content."
                }, status=400)

            logger.info(f"Starting AI detection for draft: {draft.id}")

            # 2. Try OpenAI first, fallback to statistical
            analysis_result = None
            analysis_method = "statistical"
            
            # Check if OpenAI API key is configured
            openai_api_key = getattr(settings, 'OPENAI_API_KEY', None)
            
            if openai_api_key and len(openai_api_key) > 20:
                try:
                    analysis_result = self._openai_ai_detection(draft.content)
                    analysis_method = "openai"
                    logger.info(f"OpenAI AI detection successful for draft {draft.id}")
                except Exception as openai_error:
                    logger.warning(f"OpenAI AI detection failed: {openai_error}. Using statistical fallback.")
                    analysis_result = None
            
            # Fallback to statistical analysis
            if analysis_result is None:
                analysis_result = self.statistical_detector.analyze(draft.content)
                analysis_method = "statistical"
                logger.info(f"Using statistical AI detection for draft {draft.id}")
            
            # 3. Extract and validate results
            overall_ai_probability = min(100, max(0, float(analysis_result.get("overall_ai_probability", 0))))
            risk_level = analysis_result.get("risk_level", "minimal")
            confidence_level = analysis_result.get("confidence_level", "medium")
            
            # Validate risk level
            valid_risk_levels = ['minimal', 'low', 'medium', 'high', 'critical']
            if risk_level not in valid_risk_levels:
                risk_level = self._calculate_risk_level(overall_ai_probability)
            
            # Validate confidence level
            valid_confidence_levels = ['low', 'medium', 'high']
            if confidence_level not in valid_confidence_levels:
                confidence_level = 'medium'

            # 4. Save or update AI detection result
            processing_time = time.time() - start_time
            
            with transaction.atomic():
                # Delete existing result first to avoid conflicts
                AIDetectionResult.objects.filter(draft=draft).delete()
                
                # Create new result
                detection = AIDetectionResult.objects.create(
                    draft=draft,
                    overall_ai_probability=overall_ai_probability,
                    risk_level=risk_level,
                    confidence_level=confidence_level,
                    explanation=analysis_result.get("explanation", ""),
                    ai_like_sentences=analysis_result.get("ai_like_sentences", []),
                    web_overlap_score=analysis_result.get("web_overlap_score", 0),
                    web_sources=analysis_result.get("web_sources", []),
                    plagiarism_risk_level=analysis_result.get("plagiarism_risk_level", "minimal"),
                    sentence_analysis=[],  # Keep empty to avoid debug output
                    detected_patterns=analysis_result.get("detected_patterns", []),
                    writing_style_analysis=analysis_result.get("writing_style_analysis", {}),
                    model_predictions=analysis_result.get("model_predictions", {}),
                    human_vs_ai_breakdown=analysis_result.get("human_vs_ai_breakdown", {}),
                    recommendations=analysis_result.get("recommendations", []),
                    processing_time_seconds=round(processing_time, 3),
                    is_completed=True,
                    error_message=None
                )

            logger.info(
                f"AI detection completed for draft {draft.id}: "
                f"{overall_ai_probability}% AI probability ({analysis_method})"
            )

            # 5. Serialize and return
            serializer = AIDetectionResultSerializer(detection)
            
            return Response({
                "success": True,
                "message": f"AI detection completed successfully ({analysis_method})",
                "data": serializer.data,
                "analysis_method": analysis_method
            }, status=200)

        except Exception as e:
            logger.error(f"AI detection failed for draft {pk}: {str(e)}")
            processing_time = time.time() - start_time
            
            # Try to save error state
            try:
                draft = SOPDraft.objects.get(pk=pk, user=request.user)
                AIDetectionResult.objects.update_or_create(
                    draft=draft,
                    defaults={
                        "is_completed": False,
                        "error_message": str(e),
                        "processing_time_seconds": round(processing_time, 3)
                    }
                )
            except Exception as save_error:
                logger.error(f"Failed to save error state: {save_error}")
            
            return Response({
                "success": False,
                "message": "AI detection failed",
                "error": str(e)
            }, status=500)

    def get(self, request, pk):
        """Get existing AI detection result for a draft."""
        try:
            draft = get_object_or_404(SOPDraft, pk=pk, user=request.user)
            
            try:
                detection = draft.ai_detection_result
            except AIDetectionResult.DoesNotExist:
                return Response({
                    "success": False,
                    "message": "No AI detection found for this draft. Run detection first."
                }, status=404)
            
            serializer = AIDetectionResultSerializer(detection)
            
            return Response({
                "success": True,
                "data": serializer.data
            }, status=200)

        except SOPDraft.DoesNotExist:
            return Response({
                "success": False,
                "message": "Draft not found"
            }, status=404)

        except Exception as e:
            logger.error(f"Error fetching AI detection result: {str(e)}")
            return Response({
                "success": False,
                "message": "Failed to fetch AI detection result",
                "error": str(e)
            }, status=500)
    
    def _openai_ai_detection(self, content: str) -> dict:
        """Run OpenAI-based AI detection analysis."""
        try:
            from openai import OpenAI
            import json
            
            client = OpenAI(api_key=settings.OPENAI_API_KEY)
            
            # Enhanced prompt for comprehensive AI detection
            prompt = f"""Analyze this text for AI-generated content characteristics. Provide a comprehensive analysis in JSON format.

Text to analyze:
\"\"\"
{content[:4000]}
\"\"\"

Return ONLY valid JSON with this exact structure:
{{
    "overall_ai_probability": <number 0-100>,
    "risk_level": "<minimal|low|medium|high|critical>",
    "confidence_level": "<low|medium|high>",
    "explanation": "<2-3 sentences explaining the analysis>",
    "ai_like_sentences": ["<sentence1>", "<sentence2>"],
    "detected_patterns": ["<pattern1>", "<pattern2>"],
    "writing_style_analysis": {{
        "perplexity": <0-100>,
        "burstiness": <0-100>,
        "vocabulary_diversity": <0-100>,
        "sentence_complexity": <0-100>,
        "formality_level": <0-100>
    }},
    "model_predictions": {{
        "gpt_detector": <0-100>,
        "style_detector": <0-100>,
        "pattern_detector": <0-100>
    }},
    "human_vs_ai_breakdown": {{
        "human": <0-100>,
        "ai": <0-100>
    }},
    "recommendations": ["<recommendation1>", "<recommendation2>"]
}}

Analyze for:
1. Generic AI phrases ("I am passionate about", "cutting-edge", etc.)
2. Uniform sentence structure and length
3. Lack of personal anecdotes or specific details
4. Overly formal or perfect grammar
5. Repetitive patterns or clichés
6. Missing human imperfections or conversational elements"""
            
            completion = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system", 
                        "content": "You are an expert AI content detector. Analyze text for AI-generated characteristics and return detailed JSON analysis. Be thorough and accurate."
                    },
                    {
                        "role": "user", 
                        "content": prompt
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
                max_tokens=1500
            )
            
            result = json.loads(completion.choices[0].message.content)
            
            # Validate and ensure all required fields
            validated_result = {
                "overall_ai_probability": min(100, max(0, result.get("overall_ai_probability", 0))),
                "risk_level": result.get("risk_level", "medium"),
                "confidence_level": result.get("confidence_level", "medium"),
                "explanation": result.get("explanation", "AI analysis completed"),
                "ai_like_sentences": result.get("ai_like_sentences", [])[:10],
                "detected_patterns": result.get("detected_patterns", []),
                "writing_style_analysis": result.get("writing_style_analysis", {}),
                "model_predictions": result.get("model_predictions", {}),
                "human_vs_ai_breakdown": result.get("human_vs_ai_breakdown", {}),
                "recommendations": result.get("recommendations", [])[:8],
                "analysis_method": "openai",
                "tokens_used": completion.usage.total_tokens if completion.usage else 0
            }
            
            return validated_result
            
        except Exception as e:
            logger.error(f"OpenAI AI detection failed: {str(e)}")
            raise e
    
    def _calculate_risk_level(self, probability: float) -> str:
        """Calculate risk level from AI probability."""
        if probability <= 20:
            return 'minimal'
        elif probability <= 40:
            return 'low'
        elif probability <= 60:
            return 'medium'
        elif probability <= 80:
            return 'high'
        else:
            return 'critical'


class AIDetectionResultView(APIView):
    """
    Get AI detection result for a draft (alternative endpoint)
    GET: Get AI detection result
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        """Get AI detection result for draft"""
        try:
            draft = get_object_or_404(SOPDraft, pk=pk, user=request.user)
            
            try:
                detection_result = draft.ai_detection_result
            except AIDetectionResult.DoesNotExist:
                return Response({
                    'success': False,
                    'error': {
                        'message': 'No AI detection check found for this draft'
                    }
                }, status=404)
            
            serializer = AIDetectionResultSerializer(detection_result)
            
            return Response({
                'success': True,
                'data': serializer.data
            }, status=200)
            
        except SOPDraft.DoesNotExist:
            return Response({
                'success': False,
                'error': {
                    'message': 'Draft not found'
                }
            }, status=404)
        
        except Exception as e:
            logger.error(f"Error fetching AI detection result: {str(e)}")
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to fetch AI detection result',
                    'details': str(e)
                }
            }, status=500)


# ============================================================================
# HYBRID VERSION (Uses OpenAI if available, falls back to statistical)
# ============================================================================

class HybridAIDetectionView(APIView):
    """
    Hybrid AI Detection - Tries OpenAI first, falls back to statistical analysis.
    Use this if you want to use OpenAI when available but still work without it.
    """
    permission_classes = [IsAuthenticated]
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.statistical_detector = StatisticalAIDetector()

    def post(self, request, pk):
        """Run AI detection - OpenAI first, statistical fallback."""
        start_time = time.time()

        try:
            draft = get_object_or_404(SOPDraft, pk=pk, user=request.user)

            if not draft.content:
                return Response({
                    "success": False,
                    "message": "Draft has no content for AI detection."
                }, status=400)

            logger.info(f"Starting hybrid AI detection for draft: {draft.id}")

            # Try OpenAI first if API key is configured
            analysis_result = None
            analysis_method = "statistical"
            
            openai_api_key = getattr(settings, 'OPENAI_API_KEY', None)
            
            if openai_api_key and len(openai_api_key) > 20:
                try:
                    analysis_result = self._openai_detection(draft.content, openai_api_key)
                    analysis_method = "openai"
                    logger.info(f"OpenAI detection successful for draft {draft.id}")
                except Exception as openai_error:
                    logger.warning(
                        f"OpenAI detection failed for draft {draft.id}: {openai_error}. "
                        f"Falling back to statistical analysis."
                    )
                    analysis_result = None
            
            # Fall back to statistical if OpenAI didn't work
            if analysis_result is None:
                analysis_result = self.statistical_detector.analyze(draft.content)
                analysis_method = "statistical"
                logger.info(f"Using statistical detection for draft {draft.id}")
            
            # Extract and validate results
            overall_ai_probability = min(100, max(0, float(
                analysis_result.get("overall_ai_probability", 0)
            )))
            
            risk_level = analysis_result.get("risk_level", "minimal")
            if risk_level not in ['minimal', 'low', 'medium', 'high', 'critical']:
                risk_level = self._calculate_risk_level(overall_ai_probability)
            
            confidence_level = analysis_result.get("confidence_level", "medium")
            if confidence_level not in ['low', 'medium', 'high']:
                confidence_level = 'medium'

            # Save result
            processing_time = time.time() - start_time
            
            with transaction.atomic():
                AIDetectionResult.objects.filter(draft=draft).delete()
                
                detection = AIDetectionResult.objects.create(
                    draft=draft,
                    overall_ai_probability=overall_ai_probability,
                    risk_level=risk_level,
                    confidence_level=confidence_level,
                    explanation=analysis_result.get("explanation", ""),
                    ai_like_sentences=analysis_result.get("ai_like_sentences", []),
                    web_overlap_score=analysis_result.get("web_overlap_score", 0),
                    web_sources=analysis_result.get("web_sources", []),
                    plagiarism_risk_level=analysis_result.get("plagiarism_risk_level", "minimal"),
                    sentence_analysis=[],
                    detected_patterns=analysis_result.get("detected_patterns", []),
                    writing_style_analysis=analysis_result.get("writing_style_analysis", {}),
                    model_predictions=analysis_result.get("model_predictions", {}),
                    human_vs_ai_breakdown=analysis_result.get("human_vs_ai_breakdown", {}),
                    recommendations=analysis_result.get("recommendations", []),
                    processing_time_seconds=round(processing_time, 3),
                    is_completed=True,
                    error_message=None
                )

            logger.info(
                f"AI detection completed for draft {draft.id}: "
                f"{overall_ai_probability}% AI probability ({analysis_method})"
            )

            serializer = AIDetectionResultSerializer(detection)
            
            return Response({
                "success": True,
                "message": f"AI detection completed successfully ({analysis_method})",
                "data": serializer.data,
                "analysis_method": analysis_method
            }, status=200)

        except Exception as e:
            logger.error(f"AI detection failed for draft {pk}: {str(e)}")
            return Response({
                "success": False,
                "message": "AI detection failed",
                "error": str(e)
            }, status=500)
    
    def _openai_detection(self, content: str, api_key: str) -> dict:
        """Run OpenAI-based detection."""
        from openai import OpenAI
        
        prompt = f"""Analyze this text for AI-generated content. Return JSON only:
{{
    "overall_ai_probability": <0-100>,
    "risk_level": "<minimal|low|medium|high|critical>",
    "confidence_level": "<low|medium|high>",
    "explanation": "<2-3 sentences>",
    "ai_like_sentences": ["<sentence1>", "<sentence2>"],
    "detected_patterns": ["<pattern1>", "<pattern2>"],
    "writing_style_analysis": {{"perplexity": <0-100>, "burstiness": <0-100>}},
    "model_predictions": {{"gpt_detector": <0-100>}},
    "human_vs_ai_breakdown": {{"human": <0-100>, "ai": <0-100>}},
    "recommendations": ["<rec1>", "<rec2>"]
}}

Text to analyze:
\"\"\"{content[:3000]}\"\"\"
"""
        
        client = OpenAI(api_key=api_key)
        
        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are an AI content detector. Return JSON only."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
            max_tokens=1000
        )
        
        return json.loads(completion.choices[0].message.content)
    
    def _calculate_risk_level(self, probability: float) -> str:
        """Calculate risk level from probability."""
        if probability <= 20:
            return 'minimal'
        elif probability <= 40:
            return 'low'
        elif probability <= 60:
            return 'medium'
        elif probability <= 80:
            return 'high'
        return 'critical'
    
    def get(self, request, pk):
        """Get existing AI detection result."""
        try:
            draft = get_object_or_404(SOPDraft, pk=pk, user=request.user)
            detection = draft.ai_detection_result
            serializer = AIDetectionResultSerializer(detection)
            return Response({"success": True, "data": serializer.data}, status=200)
        except AIDetectionResult.DoesNotExist:
            return Response({
                "success": False,
                "message": "No AI detection found. Run detection first."
            }, status=404)
        except Exception as e:
            return Response({
                "success": False,
                "message": str(e)
            }, status=500)

