"""
Improved Comprehensive Analyzer
Enhanced version with better integration and category-specific feedback
"""

import logging
import time
from typing import Dict, Any, Optional, List
from django.shortcuts import get_object_or_404
from .models import SOPDraft, AnalysisResult, AIDetectionResult, PlagiarismResult
from .comprehensive_analyzer import ComprehensiveAnalyzer

logger = logging.getLogger(__name__)

class ImprovedComprehensiveAnalyzer(ComprehensiveAnalyzer):
    """
    Improved comprehensive analyzer with enhanced integration and category-specific feedback
    """
    
    def __init__(self):
        super().__init__()
        self.initialize_category_feedback()
    
    def initialize_category_feedback(self):
        """Initialize category-specific feedback templates"""
        
        self.category_feedback = {
            'computer_science': {
                'strengths_keywords': ['programming', 'algorithm', 'software', 'data', 'ai', 'machine learning'],
                'improvement_areas': [
                    'Include specific programming languages and technologies',
                    'Mention relevant projects and technical achievements',
                    'Discuss current trends in computer science',
                    'Highlight problem-solving and analytical skills'
                ],
                'common_weaknesses': [
                    'Lack of technical depth in project descriptions',
                    'Missing discussion of programming experience',
                    'Insufficient mention of relevant coursework'
                ]
            },
            'business': {
                'strengths_keywords': ['leadership', 'management', 'strategy', 'entrepreneurship', 'finance'],
                'improvement_areas': [
                    'Demonstrate leadership experience with specific examples',
                    'Include quantifiable business achievements',
                    'Discuss market analysis or business strategy experience',
                    'Highlight teamwork and communication skills'
                ],
                'common_weaknesses': [
                    'Vague descriptions of business experience',
                    'Lack of quantifiable achievements',
                    'Missing leadership examples'
                ]
            },
            'engineering': {
                'strengths_keywords': ['design', 'technical', 'systems', 'analysis', 'optimization'],
                'improvement_areas': [
                    'Include specific engineering projects and outcomes',
                    'Mention relevant technical skills and tools',
                    'Discuss problem-solving methodologies',
                    'Highlight innovation and design thinking'
                ],
                'common_weaknesses': [
                    'Insufficient technical detail in project descriptions',
                    'Missing discussion of engineering principles',
                    'Lack of innovation examples'
                ]
            },
            'general': {
                'strengths_keywords': ['research', 'analysis', 'critical thinking', 'communication'],
                'improvement_areas': [
                    'Include specific examples of academic or professional achievements',
                    'Demonstrate research and analytical skills',
                    'Highlight unique experiences and perspectives',
                    'Show clear connection between past experiences and future goals'
                ],
                'common_weaknesses': [
                    'Generic statements without specific examples',
                    'Weak connection between experiences and goals',
                    'Insufficient demonstration of skills'
                ]
            }
        }
    
    def analyze_draft(self, draft_id: int, user_id: int) -> Dict[str, Any]:
        """
        Enhanced comprehensive analysis with category-specific feedback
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
            
            # Perform base comprehensive analysis
            base_result = super().analyze_draft(draft_id, user_id)
            
            # Add enhanced category-specific analysis
            if base_result['success']:
                category_analysis = self._perform_category_specific_analysis(draft)
                base_result['category_analysis'] = category_analysis
            
            return base_result
            
        except Exception as e:
            logger.error(f"Improved comprehensive analysis failed for draft {draft_id}: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'processing_time': time.time() - start_time
            }
    
    def get_integrated_results(self, draft_id: int) -> Optional[Dict[str, Any]]:
        """
        Enhanced integrated results with category-specific insights
        """
        try:
            # Get base integrated results
            base_results = super().get_integrated_results(draft_id)
            
            if not base_results:
                return None
            
            # Add enhanced insights
            draft = SOPDraft.objects.get(id=draft_id)
            
            # Add category-specific analysis
            category_insights = self._generate_category_insights(draft, base_results)
            base_results['category_insights'] = category_insights
            
            # Add improvement roadmap
            improvement_roadmap = self._generate_improvement_roadmap(base_results)
            base_results['improvement_roadmap'] = improvement_roadmap
            
            # Add comparative analysis
            comparative_analysis = self._generate_comparative_analysis(base_results)
            base_results['comparative_analysis'] = comparative_analysis
            
            return base_results
            
        except Exception as e:
            logger.error(f"Error getting enhanced integrated results for draft {draft_id}: {str(e)}")
            return None
    
    def _perform_category_specific_analysis(self, draft: SOPDraft) -> Dict[str, Any]:
        """Perform category-specific analysis based on field of study"""
        
        field = (draft.field_of_study or '').lower()
        content = draft.content.lower()
        
        # Determine category
        if any(keyword in field for keyword in ['computer', 'software', 'programming', 'cs']):
            category = 'computer_science'
        elif any(keyword in field for keyword in ['business', 'mba', 'management', 'finance']):
            category = 'business'
        elif any(keyword in field for keyword in ['engineering', 'mechanical', 'electrical', 'civil']):
            category = 'engineering'
        else:
            category = 'general'
        
        category_data = self.category_feedback.get(category, self.category_feedback['general'])
        
        # Check for category-specific strengths
        strengths_found = []
        for keyword in category_data['strengths_keywords']:
            if keyword in content:
                strengths_found.append(keyword)
        
        # Calculate category alignment score
        alignment_score = min(100, (len(strengths_found) / len(category_data['strengths_keywords'])) * 100)
        
        # Generate category-specific recommendations
        recommendations = []
        if alignment_score < 50:
            recommendations.extend(category_data['improvement_areas'][:2])
        else:
            recommendations.append(f"Good alignment with {category} field requirements")
        
        return {
            'category': category,
            'alignment_score': round(alignment_score, 1),
            'strengths_found': strengths_found,
            'category_recommendations': recommendations,
            'missing_elements': [
                keyword for keyword in category_data['strengths_keywords'] 
                if keyword not in content
            ][:3]
        }
    
    def _generate_category_insights(self, draft: SOPDraft, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate category-specific insights"""
        
        insights = {
            'field_alignment': 'Unknown',
            'target_country_fit': 'Unknown',
            'program_suitability': 'Unknown',
            'recommendations': []
        }
        
        # Field alignment analysis
        if 'quality_analysis' in results:
            quality_data = results['quality_analysis']
            overall_score = quality_data.get('overall_score', 0)
            
            if overall_score >= 80:
                insights['field_alignment'] = 'Excellent'
            elif overall_score >= 70:
                insights['field_alignment'] = 'Good'
            elif overall_score >= 60:
                insights['field_alignment'] = 'Fair'
            else:
                insights['field_alignment'] = 'Needs Improvement'
        
        # Target country fit analysis
        if draft.target_country:
            country_specific_advice = self._get_country_specific_advice(draft.target_country)
            insights['target_country_fit'] = country_specific_advice['fit_level']
            insights['recommendations'].extend(country_specific_advice['recommendations'])
        
        # Program suitability analysis
        if draft.target_program and 'quality_analysis' in results:
            program_mentions = draft.target_program.lower() in draft.content.lower()
            if program_mentions:
                insights['program_suitability'] = 'Good'
            else:
                insights['program_suitability'] = 'Needs Improvement'
                insights['recommendations'].append('Mention specific aspects of your target program')
        
        return insights
    
    def _generate_improvement_roadmap(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a structured improvement roadmap"""
        
        roadmap = {
            'priority_areas': [],
            'quick_wins': [],
            'long_term_goals': [],
            'estimated_effort': 'Medium'
        }
        
        # Analyze results to determine priorities
        issues_found = 0
        
        # Check quality issues
        if 'quality_analysis' in results:
            quality_data = results['quality_analysis']
            if quality_data.get('overall_score', 0) < 70:
                roadmap['priority_areas'].append({
                    'area': 'Content Quality',
                    'current_score': quality_data.get('overall_score', 0),
                    'target_score': 80,
                    'actions': quality_data.get('suggestions', [])[:3]
                })
                issues_found += 1
        
        # Check AI detection issues
        if 'ai_detection' in results:
            ai_data = results['ai_detection']
            ai_prob = ai_data.get('ai_probability', '0%').replace('%', '')
            try:
                ai_prob_num = float(ai_prob)
                if ai_prob_num > 50:
                    roadmap['priority_areas'].append({
                        'area': 'AI Detection Risk',
                        'current_risk': f"{ai_prob_num}%",
                        'target_risk': '<30%',
                        'actions': [
                            'Rewrite sections with high AI probability',
                            'Add more personal experiences',
                            'Use more natural language patterns'
                        ]
                    })
                    issues_found += 1
            except (ValueError, TypeError):
                pass
        
        # Check plagiarism issues
        if 'plagiarism_check' in results:
            plag_data = results['plagiarism_check']
            if plag_data.get('overall_similarity', 0) > 15:
                roadmap['priority_areas'].append({
                    'area': 'Plagiarism Risk',
                    'current_similarity': f"{plag_data.get('overall_similarity', 0)}%",
                    'target_similarity': '<10%',
                    'actions': plag_data.get('recommendations', [])[:3]
                })
                issues_found += 1
        
        # Generate quick wins and long-term goals
        if issues_found == 0:
            roadmap['quick_wins'] = [
                'Polish language and style',
                'Add more specific examples',
                'Strengthen conclusion'
            ]
            roadmap['estimated_effort'] = 'Low'
        elif issues_found <= 2:
            roadmap['quick_wins'] = [
                'Fix highlighted issues',
                'Improve weak sections',
                'Add missing elements'
            ]
            roadmap['estimated_effort'] = 'Medium'
        else:
            roadmap['quick_wins'] = [
                'Address high-priority issues first',
                'Rewrite problematic sections'
            ]
            roadmap['long_term_goals'] = [
                'Complete content overhaul',
                'Develop stronger personal narrative',
                'Ensure full originality'
            ]
            roadmap['estimated_effort'] = 'High'
        
        return roadmap
    
    def _generate_comparative_analysis(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comparative analysis against benchmarks"""
        
        comparison = {
            'benchmark_comparison': {},
            'peer_ranking': 'Unknown',
            'improvement_potential': 'Unknown'
        }
        
        if 'quality_analysis' in results:
            quality_data = results['quality_analysis']
            overall_score = quality_data.get('overall_score', 0)
            
            # Compare against benchmarks
            comparison['benchmark_comparison'] = {
                'your_score': overall_score,
                'average_score': 72,
                'top_10_percent': 88,
                'top_25_percent': 82,
                'performance_level': self._get_performance_level(overall_score)
            }
            
            # Determine peer ranking
            if overall_score >= 88:
                comparison['peer_ranking'] = 'Top 10%'
            elif overall_score >= 82:
                comparison['peer_ranking'] = 'Top 25%'
            elif overall_score >= 72:
                comparison['peer_ranking'] = 'Above Average'
            elif overall_score >= 60:
                comparison['peer_ranking'] = 'Average'
            else:
                comparison['peer_ranking'] = 'Below Average'
            
            # Calculate improvement potential
            potential_gain = min(95, overall_score + 15) - overall_score
            if potential_gain >= 15:
                comparison['improvement_potential'] = 'High'
            elif potential_gain >= 8:
                comparison['improvement_potential'] = 'Moderate'
            else:
                comparison['improvement_potential'] = 'Limited'
        
        return comparison
    
    def _get_country_specific_advice(self, country: str) -> Dict[str, Any]:
        """Get country-specific advice"""
        
        country_advice = {
            'US': {
                'fit_level': 'Good',
                'recommendations': [
                    'Emphasize leadership and innovation',
                    'Include diverse experiences',
                    'Show research potential'
                ]
            },
            'UK': {
                'fit_level': 'Good',
                'recommendations': [
                    'Focus on academic excellence',
                    'Demonstrate critical thinking',
                    'Show intellectual curiosity'
                ]
            },
            'CA': {
                'fit_level': 'Good',
                'recommendations': [
                    'Highlight collaborative experiences',
                    'Show social impact awareness',
                    'Demonstrate research interest'
                ]
            }
        }
        
        return country_advice.get(country, {
            'fit_level': 'Unknown',
            'recommendations': ['Research country-specific requirements']
        })
    
    def _get_performance_level(self, score: int) -> str:
        """Get performance level description"""
        if score >= 90:
            return 'Excellent'
        elif score >= 80:
            return 'Very Good'
        elif score >= 70:
            return 'Good'
        elif score >= 60:
            return 'Fair'
        else:
            return 'Needs Improvement'