from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.db import transaction
from .models import SOPDraft, AnalysisResult, AIDetectionResult, PlagiarismResult
from .serializers import AnalysisResultSerializer
from .comprehensive_analyzer import ComprehensiveAnalyzer
from .improved_comprehensive_analyzer import ImprovedComprehensiveAnalyzer
import logging

logger = logging.getLogger(__name__)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_integrated_analysis(request, draft_id):
    """
    Get comprehensive analysis including quality, AI detection, and plagiarism results
    """
    try:
        # Get the draft and ensure user owns it
        draft = get_object_or_404(SOPDraft, id=draft_id, user=request.user)
        
        # Use improved comprehensive analyzer to get integrated results
        analyzer = ImprovedComprehensiveAnalyzer()
        response_data = analyzer.get_integrated_results(draft_id)
        
        if response_data:
            return Response({
                'success': True,
                'data': response_data
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to retrieve integrated analysis',
                    'details': 'No analysis data available'
                }
            }, status=status.HTTP_404_NOT_FOUND)
        
    except Exception as e:
        logger.error(f"Error getting integrated analysis for draft {draft_id}: {str(e)}")
        return Response({
            'success': False,
            'error': {
                'message': 'Failed to retrieve integrated analysis',
                'details': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# Removed - functionality moved to ComprehensiveAnalyzer class


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def trigger_comprehensive_analysis(request, draft_id):
    """
    Trigger comprehensive analysis including quality, AI detection, and plagiarism check
    """
    try:
        # Get the draft and ensure user owns it
        draft = get_object_or_404(SOPDraft, id=draft_id, user=request.user)
        
        if not draft.content or len(draft.content.strip()) < 100:
            return Response({
                'success': False,
                'error': {
                    'message': 'Draft content is too short for comprehensive analysis',
                    'details': 'Please ensure your draft has at least 100 characters'
                }
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Perform comprehensive analysis with improved category-specific feedback
        analyzer = ImprovedComprehensiveAnalyzer()
        result = analyzer.analyze_draft(draft_id, request.user.id)
        
        if result['success']:
            return Response({
                'success': True,
                'message': 'Comprehensive analysis completed',
                'data': {
                    'draft_id': draft_id,
                    'status': 'completed',
                    'processing_time': result['processing_time'],
                    'completed_analyses': result['completed_analyses'],
                    'errors': result['errors']
                }
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'success': False,
                'error': {
                    'message': 'Comprehensive analysis failed',
                    'details': result.get('error', 'Unknown error')
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
    except Exception as e:
        logger.error(f"Error triggering comprehensive analysis for draft {draft_id}: {str(e)}")
        return Response({
            'success': False,
            'error': {
                'message': 'Failed to start comprehensive analysis',
                'details': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)