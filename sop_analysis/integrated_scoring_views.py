from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
import logging

from .models import SOPDraft, AnalysisResult, AIDetectionResult, PlagiarismResult

logger = logging.getLogger(__name__)


class IntegratedScoringView(APIView):
    """
    Get integrated scoring data combining content quality, AI detection, and plagiarism scores
    GET: Get integrated scoring for a draft
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        """Get integrated scoring data for draft"""
        try:
            # Get draft
            draft = get_object_or_404(SOPDraft, pk=pk, user=request.user)
            
            # Initialize response data
            integrated_data = {
                'draft_id': draft.id,
                'draft_title': draft.title,
                'has_analysis': False,
                'has_ai_detection': False,
                'has_plagiarism_check': False,
                'content_quality_score': 0,
                'ai_detection_score': 0,
                'plagiarism_score': 0,
                'integrated_score': 0,
                'integrated_grade': 'F',
                'analysis_data': None,
                'ai_detection_data': None,
                'plagiarism_data': None,
                'scoring_breakdown': {
                    'base_score': 100,
                    'ai_penalty': 0,
                    'plagiarism_penalty': 0,
                    'final_score': 0
                }
            }
            
            # Get analysis result
            try:
                analysis = draft.analysis_result
                integrated_data['has_analysis'] = True
                integrated_data['content_quality_score'] = analysis.overall_score
                integrated_data['analysis_data'] = {
                    'overall_score': analysis.overall_score,
                    'grade': analysis.grade,
                    'structure_score': analysis.structure_score,
                    'content_score': analysis.content_score,
                    'language_score': analysis.language_score,
                    'specificity_score': analysis.specificity_score,
                    'impact_score': analysis.impact_score,
                    'analyzed_at': analysis.analyzed_at.isoformat() if analysis.analyzed_at else None
                }
            except AnalysisResult.DoesNotExist:
                logger.info(f"No analysis found for draft: {draft.id}")
            
            # Get AI detection result
            try:
                ai_detection = draft.ai_detection_result
                integrated_data['has_ai_detection'] = True
                integrated_data['ai_detection_score'] = int(ai_detection.overall_ai_probability)
                integrated_data['ai_detection_data'] = {
                    'overall_ai_probability': ai_detection.overall_ai_probability,
                    'risk_level': ai_detection.risk_level,
                    'confidence_level': ai_detection.confidence_level,
                    'checked_at': ai_detection.checked_at.isoformat() if ai_detection.checked_at else None
                }
            except AIDetectionResult.DoesNotExist:
                logger.info(f"No AI detection found for draft: {draft.id}")
            
            # Get plagiarism result
            try:
                plagiarism = draft.plagiarism_result
                integrated_data['has_plagiarism_check'] = True
                integrated_data['plagiarism_score'] = int(plagiarism.overall_similarity)
                integrated_data['plagiarism_data'] = {
                    'overall_similarity': plagiarism.overall_similarity,
                    'total_matches': plagiarism.total_matches,
                    'risk_level': plagiarism.risk_level,
                    'confidence_level': plagiarism.confidence_level,
                    'checked_at': plagiarism.checked_at.isoformat() if plagiarism.checked_at else None
                }
            except PlagiarismResult.DoesNotExist:
                logger.info(f"No plagiarism check found for draft: {draft.id}")
            
            # Calculate integrated score
            ai_penalty = integrated_data['ai_detection_score']
            plagiarism_penalty = integrated_data['plagiarism_score']
            integrated_score = max(0, min(100, 100 - (ai_penalty + plagiarism_penalty)))
            
            # Determine integrated grade
            if integrated_score >= 90:
                integrated_grade = 'A+'
            elif integrated_score >= 80:
                integrated_grade = 'A'
            elif integrated_score >= 70:
                integrated_grade = 'B'
            elif integrated_score >= 60:
                integrated_grade = 'C'
            elif integrated_score >= 50:
                integrated_grade = 'D'
            else:
                integrated_grade = 'F'
            
            # Update integrated data
            integrated_data['integrated_score'] = integrated_score
            integrated_data['integrated_grade'] = integrated_grade
            integrated_data['scoring_breakdown'] = {
                'base_score': 100,
                'ai_penalty': ai_penalty,
                'plagiarism_penalty': plagiarism_penalty,
                'final_score': integrated_score,
                'formula': f"100 - ({ai_penalty} + {plagiarism_penalty}) = {integrated_score}"
            }
            
            return Response({
                'success': True,
                'data': integrated_data
            }, status=status.HTTP_200_OK)
            
        except SOPDraft.DoesNotExist:
            return Response({
                'success': False,
                'error': {
                    'message': 'Draft not found'
                }
            }, status=status.HTTP_404_NOT_FOUND)
        
        except Exception as e:
            logger.error(f"Error fetching integrated scoring: {str(e)}")
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to fetch integrated scoring',
                    'details': str(e)
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class UpdateIntegratedScoringView(APIView):
    """
    Update the analysis result with integrated scoring
    POST: Update analysis with integrated scoring based on AI detection and plagiarism
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        """Update analysis result with integrated scoring"""
        try:
            # Get draft
            draft = get_object_or_404(SOPDraft, pk=pk, user=request.user)
            
            # Check if analysis exists
            try:
                analysis = draft.analysis_result
            except AnalysisResult.DoesNotExist:
                return Response({
                    'success': False,
                    'error': {
                        'message': 'No analysis found for this draft. Please analyze the draft first.'
                    }
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Get AI detection and plagiarism scores
            ai_score = 0
            plagiarism_score = 0
            
            try:
                ai_detection = draft.ai_detection_result
                ai_score = int(ai_detection.overall_ai_probability)
            except AIDetectionResult.DoesNotExist:
                pass
            
            try:
                plagiarism = draft.plagiarism_result
                plagiarism_score = int(plagiarism.overall_similarity)
            except PlagiarismResult.DoesNotExist:
                pass
            
            # Calculate new integrated score
            integrated_score = max(0, min(100, 100 - (ai_score + plagiarism_score)))
            
            # Determine new grade
            if integrated_score >= 90:
                new_grade = 'A+'
            elif integrated_score >= 80:
                new_grade = 'A'
            elif integrated_score >= 70:
                new_grade = 'B'
            elif integrated_score >= 60:
                new_grade = 'C'
            elif integrated_score >= 50:
                new_grade = 'D'
            else:
                new_grade = 'F'
            
            # Store original score for reference
            original_score = analysis.overall_score
            original_grade = analysis.grade
            
            # Update analysis with integrated scoring
            analysis.overall_score = integrated_score
            analysis.grade = new_grade
            
            # Add integrated scoring metadata to quality_scores
            if not analysis.quality_scores:
                analysis.quality_scores = {}
            
            analysis.quality_scores.update({
                'integrated_scoring': {
                    'enabled': True,
                    'original_score': original_score,
                    'original_grade': original_grade,
                    'ai_detection_penalty': ai_score,
                    'plagiarism_penalty': plagiarism_score,
                    'integrated_score': integrated_score,
                    'integrated_grade': new_grade,
                    'formula': f"100 - ({ai_score} + {plagiarism_score}) = {integrated_score}",
                    'updated_at': analysis.analyzed_at.isoformat() if analysis.analyzed_at else None
                }
            })
            
            analysis.save()
            
            logger.info(f"Updated integrated scoring for draft: {draft.id} - Score: {integrated_score} (was {original_score})")
            
            return Response({
                'success': True,
                'message': 'Integrated scoring updated successfully',
                'data': {
                    'draft_id': draft.id,
                    'original_score': original_score,
                    'original_grade': original_grade,
                    'integrated_score': integrated_score,
                    'integrated_grade': new_grade,
                    'ai_penalty': ai_score,
                    'plagiarism_penalty': plagiarism_score,
                    'scoring_breakdown': {
                        'base_score': 100,
                        'ai_penalty': ai_score,
                        'plagiarism_penalty': plagiarism_score,
                        'final_score': integrated_score,
                        'formula': f"100 - ({ai_score} + {plagiarism_score}) = {integrated_score}"
                    }
                }
            }, status=status.HTTP_200_OK)
            
        except SOPDraft.DoesNotExist:
            return Response({
                'success': False,
                'error': {
                    'message': 'Draft not found'
                }
            }, status=status.HTTP_404_NOT_FOUND)
        
        except Exception as e:
            logger.error(f"Error updating integrated scoring: {str(e)}")
            return Response({
                'success': False,
                'error': {
                    'message': 'Failed to update integrated scoring',
                    'details': str(e)
                }
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)