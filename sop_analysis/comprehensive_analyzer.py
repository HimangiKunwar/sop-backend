"""
Comprehensive Analyzer
Provides integrated analysis combining quality, AI detection, and plagiarism checking
"""

import logging
import time
import json
from typing import Dict, Any, Optional
from django.shortcuts import get_object_or_404
from django.conf import settings
from .models import SOPDraft, AnalysisResult, AIDetectionResult, PlagiarismResult
from .super_intelligent_analyzer import SuperIntelligentSOPAnalyzer
from .simple_plagiarism_checker import SimplePlagiarismChecker

logger = logging.getLogger(__name__)

class ComprehensiveAnalyzer:
    """
    Comprehensive analyzer that integrates quality analysis, AI detection, and plagiarism checking
    """
    
    def __init__(self):
        self.quality_analyzer = SuperIntelligentSOPAnalyzer()
        self.plagiarism_checker = SimplePlagiarismChecker()
    
    def analyze_draft(self, draft_id: int, user_id: int) -> Dict[str, Any]:
        """
        Perform comprehensive analysis on a draft
        
        Args:
            draft_id: ID of the draft to analyze
            user_id: ID of the user requesting analysis
            
        Returns:
            Dictionary containing analysis results and status
        """
        start_time = time.time()
        
        try:
            # Get the draft
            draft = get_object_or_404(SOPDraft, id=draft_id, user_id=user_id)
            
            if not draft.content or len(draft.content.strip()) < 50:
                return {
                    'success': False,
                    'error': 'Draft content is too short for analysis'
                }
            
            completed_analyses = []
            errors = []
            
            # 1. Quality Analysis
            try:
                quality_result = self._perform_quality_analysis(draft)
                if quality_result:
                    completed_analyses.append('quality_analysis')
                else:
                    errors.append('Quality analysis failed')
            except Exception as e:
                logger.error(f"Quality analysis failed for draft {draft_id}: {str(e)}")
                errors.append(f'Quality analysis error: {str(e)}')
            
            # 2. AI Detection
            try:
                ai_result = self._perform_ai_detection(draft)
                if ai_result:
                    completed_analyses.append('ai_detection')
                else:
                    errors.append('AI detection failed')
            except Exception as e:
                logger.error(f"AI detection failed for draft {draft_id}: {str(e)}")
                errors.append(f'AI detection error: {str(e)}')
            
            # 3. Plagiarism Check
            try:
                plagiarism_result = self._perform_plagiarism_check(draft)
                if plagiarism_result:
                    completed_analyses.append('plagiarism_check')
                else:
                    errors.append('Plagiarism check failed')
            except Exception as e:
                logger.error(f"Plagiarism check failed for draft {draft_id}: {str(e)}")
                errors.append(f'Plagiarism check error: {str(e)}')
            
            processing_time = time.time() - start_time
            
            return {
                'success': len(completed_analyses) > 0,
                'completed_analyses': completed_analyses,
                'errors': errors,
                'processing_time': round(processing_time, 2)
            }
            
        except Exception as e:
            logger.error(f"Comprehensive analysis failed for draft {draft_id}: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'processing_time': time.time() - start_time
            }
    
    def get_integrated_results(self, draft_id: int) -> Optional[Dict[str, Any]]:
        """
        Get integrated results from all analyses
        
        Args:
            draft_id: ID of the draft
            
        Returns:
            Dictionary containing integrated analysis results
        """
        try:
            draft = SOPDraft.objects.get(id=draft_id)
            
            # Get all analysis results
            quality_analysis = None
            ai_detection = None
            plagiarism_check = None
            
            try:
                quality_analysis = draft.analysis_result
            except AnalysisResult.DoesNotExist:
                pass
            
            try:
                ai_detection = draft.ai_detection_result
            except AIDetectionResult.DoesNotExist:
                pass
            
            try:
                plagiarism_check = draft.plagiarism_result
            except PlagiarismResult.DoesNotExist:
                pass
            
            # If no analyses exist, return None
            if not any([quality_analysis, ai_detection, plagiarism_check]):
                return None
            
            # Build integrated response
            integrated_data = {
                'draft_id': draft_id,
                'draft_title': draft.title,
                'has_quality_analysis': quality_analysis is not None,
                'has_ai_detection': ai_detection is not None,
                'has_plagiarism_check': plagiarism_check is not None
            }
            
            # Add quality analysis data
            if quality_analysis:
                integrated_data['quality_analysis'] = {
                    'overall_score': quality_analysis.overall_score,
                    'structure_score': quality_analysis.structure_score,
                    'content_score': quality_analysis.content_score,
                    'language_score': quality_analysis.language_score,
                    'specificity_score': quality_analysis.specificity_score,
                    'impact_score': quality_analysis.impact_score,
                    'strengths': quality_analysis.strengths,
                    'weaknesses': quality_analysis.weaknesses,
                    'suggestions': quality_analysis.suggestions,
                    'has_discrepancy': quality_analysis.has_discrepancy,
                    'discrepancy_details': quality_analysis.discrepancy_details
                }
            
            # Add AI detection data
            if ai_detection:
                integrated_data['ai_detection'] = {
                    'overall_ai_probability': ai_detection.overall_ai_probability,
                    'risk_level': ai_detection.risk_level,
                    'confidence_level': ai_detection.confidence_level,
                    'explanation': ai_detection.explanation,
                    'ai_like_sentences': ai_detection.ai_like_sentences,
                    'detected_patterns': ai_detection.detected_patterns,
                    'recommendations': ai_detection.recommendations
                }
            
            # Add plagiarism check data
            if plagiarism_check:
                integrated_data['plagiarism_check'] = {
                    'overall_similarity': plagiarism_check.overall_similarity,
                    'risk_level': plagiarism_check.risk_level,
                    'total_matches': plagiarism_check.total_matches,
                    'sources_found': plagiarism_check.sources_found,
                    'highlighted_sections': plagiarism_check.highlighted_sections,
                    'recommendations': plagiarism_check.recommendations
                }
            
            # Calculate overall assessment
            integrated_data['overall_assessment'] = self._calculate_overall_assessment(
                quality_analysis, ai_detection, plagiarism_check
            )
            
            return integrated_data
            
        except SOPDraft.DoesNotExist:
            logger.error(f"Draft {draft_id} not found")
            return None
        except Exception as e:
            logger.error(f"Error getting integrated results for draft {draft_id}: {str(e)}")
            return None
    
    def _perform_quality_analysis(self, draft: SOPDraft) -> bool:
        """Perform quality analysis and save results"""
        try:
            # Delete existing analysis
            AnalysisResult.objects.filter(draft=draft).delete()
            
            # Perform analysis
            analysis_data = self.quality_analyzer.analyze_sop(
                content=draft.content,
                document_type=draft.document_type,
                target_country=draft.target_country,
                target_program=draft.target_university,
                field_of_study=draft.field_of_study,
                draft_id=draft.id
            )
            
            # Extract discrepancy analysis
            discrepancy_analysis = analysis_data.get('discrepancy_analysis', {})
            has_discrepancy = discrepancy_analysis.get('has_discrepancy', False)
            
            # Format discrepancy details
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
                    'warning_message': discrepancy_analysis.get('message', 'Discrepancy detected'),
                    'suggestions': discrepancy_analysis.get('suggestions', [])
                }
            
            # Create analysis result
            AnalysisResult.objects.create(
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
                analysis_summary=analysis_data['analysis_summary'],
                tokens_used=analysis_data['tokens_used'],
                analysis_time_seconds=analysis_data['analysis_time_seconds'],
                analysis_version=analysis_data['analysis_version']
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Quality analysis failed: {str(e)}")
            return False
    
    def _perform_ai_detection(self, draft: SOPDraft) -> bool:
        """Perform AI detection and save results - Using OpenAI directly like views.py"""
        try:
            from openai import OpenAI
            
            start_time = time.time()
            
            # Delete existing AI detection result
            AIDetectionResult.objects.filter(draft=draft).delete()
            
            # Build AI detection prompt (same as AIDetectionView in views.py)
            prompt = f"""You are an expert AI-content detection engine similar to ZeroGPT, GPTZero, and Originality.ai.

ANALYZE the following Statement of Purpose (SOP) text and detect how much of it appears to be AI-generated.

Look for these AI writing patterns:
- Overly consistent sentence structure
- Lack of personal voice/style variations
- Generic phrases commonly used by AI
- Predictable word choices
- Low perplexity (too predictable)
- Low burstiness (sentences too similar in length)
- Absence of unique personal experiences
- Perfect grammar without natural variations

Return your analysis in this EXACT JSON format:

{{
    "overall_ai_probability": <0-100 integer representing % likelihood of AI generation>,
    "risk_level": "<minimal|low|medium|high|critical>",
    "confidence_level": "<low|medium|high>",
    "explanation": "<2-3 sentence explanation of your analysis>",
    "ai_like_sentences": [
        "<sentence 1 that appears AI-generated>",
        "<sentence 2 that appears AI-generated>"
    ],
    "detected_patterns": [
        "<AI pattern 1 detected>",
        "<AI pattern 2 detected>"
    ],
    "writing_style_analysis": {{
        "perplexity": <0-100 integer>,
        "burstiness": <0-100 integer>,
        "style_score": <0-100 integer>
    }},
    "model_predictions": {{
        "gpt_detector": <0-100>,
        "style_detector": <0-100>
    }},
    "human_vs_ai_breakdown": {{
        "human": <0-100>,
        "ai": <0-100>
    }},
    "recommendations": [
        "<recommendation 1>",
        "<recommendation 2>"
    ]
}}

SOP CONTENT TO ANALYZE:
\"\"\"
{draft.content[:5000]}
\"\"\"

Return ONLY the JSON object, no additional text."""

            # Call OpenAI API
            client = OpenAI(api_key=settings.OPENAI_API_KEY)
            
            completion = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": "You are an AI content detection expert. Analyze text and return JSON only."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0.3
            )
            
            # Parse response (using dot notation like views.py)
            ai_response = completion.choices[0].message.content
            data = json.loads(ai_response)
            
            # Validate and sanitize data
            overall_ai_probability = min(100, max(0, int(data.get("overall_ai_probability", 0))))
            
            # Determine risk level
            risk_level = data.get("risk_level", "minimal")
            if risk_level not in ['minimal', 'low', 'medium', 'high', 'critical']:
                if overall_ai_probability <= 20:
                    risk_level = 'minimal'
                elif overall_ai_probability <= 40:
                    risk_level = 'low'
                elif overall_ai_probability <= 60:
                    risk_level = 'medium'
                elif overall_ai_probability <= 80:
                    risk_level = 'high'
                else:
                    risk_level = 'critical'
            
            confidence_level = data.get("confidence_level", "medium")
            if confidence_level not in ['low', 'medium', 'high']:
                confidence_level = 'medium'
            
            # Create AI detection result
            AIDetectionResult.objects.create(
                draft=draft,
                overall_ai_probability=overall_ai_probability,
                risk_level=risk_level,
                confidence_level=confidence_level,
                explanation=data.get("explanation", ""),
                ai_like_sentences=data.get("ai_like_sentences", []),
                web_overlap_score=0,
                web_sources=[],
                plagiarism_risk_level="minimal",
                sentence_analysis=[],
                detected_patterns=data.get("detected_patterns", []),
                writing_style_analysis=data.get("writing_style_analysis", {}),
                model_predictions=data.get("model_predictions", {}),
                human_vs_ai_breakdown=data.get("human_vs_ai_breakdown", {}),
                recommendations=data.get("recommendations", []),
                processing_time_seconds=round(time.time() - start_time, 2),
                is_completed=True,
                error_message=None
            )
            
            return True
            
        except Exception as e:
            logger.error(f"AI detection failed: {str(e)}")
            return False
    
    def _perform_plagiarism_check(self, draft: SOPDraft) -> bool:
        """Perform plagiarism check and save results"""
        try:
            # Delete existing plagiarism result
            PlagiarismResult.objects.filter(draft=draft).delete()
            
            # Perform plagiarism check
            plagiarism_data = self.plagiarism_checker.check_plagiarism(
                text=draft.content,
                draft_id=draft.id
            )
            
            # Create plagiarism result
            PlagiarismResult.objects.create(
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
                is_completed=not plagiarism_data.get('error'),
                error_message=plagiarism_data.get('error')
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Plagiarism check failed: {str(e)}")
            return False
    
    def _calculate_overall_assessment(self, quality_analysis, ai_detection, plagiarism_check) -> Dict[str, Any]:
        """Calculate overall assessment based on all analyses"""
        
        assessment = {
            'overall_status': 'unknown',
            'quality_grade': 'N/A',
            'ai_risk': 'unknown',
            'plagiarism_risk': 'unknown',
            'recommendations': []
        }
        
        # Quality assessment
        if quality_analysis:
            score = quality_analysis.overall_score
            if score >= 85:
                assessment['quality_grade'] = 'Excellent'
            elif score >= 75:
                assessment['quality_grade'] = 'Good'
            elif score >= 65:
                assessment['quality_grade'] = 'Fair'
            else:
                assessment['quality_grade'] = 'Needs Improvement'
        
        # AI risk assessment
        if ai_detection:
            ai_prob = ai_detection.overall_ai_probability
            try:
                ai_prob_num = float(ai_prob)
                if ai_prob_num >= 70:
                    assessment['ai_risk'] = 'High'
                elif ai_prob_num >= 40:
                    assessment['ai_risk'] = 'Moderate'
                else:
                    assessment['ai_risk'] = 'Low'
            except (ValueError, AttributeError, TypeError):
                assessment['ai_risk'] = 'Unknown'
        
        # Plagiarism risk assessment
        if plagiarism_check:
            assessment['plagiarism_risk'] = plagiarism_check.risk_level.title()
        
        # Overall status
        risks = [assessment['ai_risk'], assessment['plagiarism_risk']]
        if 'High' in risks:
            assessment['overall_status'] = 'High Risk'
        elif 'Moderate' in risks:
            assessment['overall_status'] = 'Moderate Risk'
        elif assessment['quality_grade'] in ['Excellent', 'Good']:
            assessment['overall_status'] = 'Good'
        else:
            assessment['overall_status'] = 'Needs Review'
        
        # Generate recommendations
        if assessment['quality_grade'] in ['Fair', 'Needs Improvement']:
            assessment['recommendations'].append('Focus on improving content quality and structure')
        
        if assessment['ai_risk'] in ['High', 'Moderate']:
            assessment['recommendations'].append('Review content for AI-generated patterns')
        
        if assessment['plagiarism_risk'] in ['High', 'Moderate']:
            assessment['recommendations'].append('Address potential plagiarism issues')
        
        if not assessment['recommendations']:
            assessment['recommendations'].append('Your SOP shows good overall quality')
        
        return assessment