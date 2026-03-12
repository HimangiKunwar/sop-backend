from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db import transaction
import logging

from .models import SOPDraft, BenchmarkComparison
from .serializers import BenchmarkComparisonSerializer
from .benchmark_service import BenchmarkService

logger = logging.getLogger(__name__)


class BenchmarkComparisonView(APIView):
    """
    Benchmark Comparison endpoint using OpenAI
    POST: Generate benchmark comparison for draft
    GET: Get existing benchmark comparison
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        """Generate benchmark comparison for SOP draft using OpenAI"""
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
            
            # Initialize benchmark service
            benchmark_service = BenchmarkService()
            
            # Generate benchmark comparison using OpenAI
            benchmark_data = benchmark_service.generate_benchmark_comparison(
                draft_content=draft.content,
                target_university=draft.target_university,
                target_program=draft.target_program
            )
            
            # Clear previous benchmark result and create fresh one
            with transaction.atomic():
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
                    similar_profile_samples=benchmark_data.get('similar_profile_samples', 0),
                    target_university_samples=benchmark_data.get('target_university_samples', 0),
                    target_program_samples=benchmark_data.get('target_program_samples', 0),
                    processing_time_seconds=benchmark_data['processing_time_seconds'],
                    is_completed=True
                )
            
            logger.info(f"Benchmark comparison completed for draft: {draft.id} - {benchmark_result.overall_percentile}th percentile")
            
            # Serialize and return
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
                benchmark_result = draft.benchmark_comparison
            except BenchmarkComparison.DoesNotExist:
                return Response({
                    'success': False,
                    'error': {
                        'message': 'No benchmark comparison found for this draft'
                    }
                }, status=status.HTTP_404_NOT_FOUND)
            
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