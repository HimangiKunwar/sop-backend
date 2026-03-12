"""
Quality Scoring System for SOP Analysis
Provides comprehensive quality assessment
"""

import json
import logging
from typing import Dict, List, Tuple, Any
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)



@dataclass
class CategoryScore:
    """Individual category scoring details"""
    score: int
    weight: float
    improvement_potential: int
    key_factors: List[str]

class QualityScorer:
    """
    Advanced Quality Scoring System for SOP Analysis
    Provides dynamic scoring and detailed insights
    """
    
    def __init__(self):
        self.category_weights = {
            'structure': 0.20,
            'content': 0.25,
            'language': 0.20,
            'specificity': 0.20,
            'impact': 0.15
        }
        

        

    
    def calculate_quality_scores(self, analysis_data: Dict) -> Dict[str, Any]:
        """
        Calculate comprehensive quality scores
        
        Args:
            analysis_data: Analysis result from AI analyzer
            
        Returns:
            Dictionary containing quality scoring details
        """
        try:
            # Handle discrepancy cases
            if analysis_data.get('has_discrepancy') and analysis_data.get('discrepancy_details', {}).get('confidence_level') == 'high':
                return self._get_discrepancy_quality_scores()
            
            # Extract individual scores
            scores = {
                'structure': analysis_data.get('structure_score', 0),
                'content': analysis_data.get('content_score', 0),
                'language': analysis_data.get('language_score', 0),
                'specificity': analysis_data.get('specificity_score', 0),
                'impact': analysis_data.get('impact_score', 0)
            }
            
            # Calculate category-wise quality scores
            category_scores = {}
            for category, score in scores.items():
                score_data = self._calculate_category_score(category, score, analysis_data)
                category_scores[category] = {
                    'score': score_data.score,
                    'weight': score_data.weight,
                    'improvement_potential': score_data.improvement_potential,
                    'key_factors': score_data.key_factors
                }
            
            # Calculate overall quality score
            overall_score = self._calculate_overall_score(scores)
            
            # Generate improvement recommendations
            improvement_plan = self._generate_improvement_plan(category_scores, analysis_data)
            
            # Calculate success probability
            success_probability = self._calculate_success_probability(overall_score, category_scores)
            
            return {
                'overall_score': overall_score,
                'overall_grade': self._get_grade_from_score(overall_score),
                'category_scores': category_scores,
                'success_probability': success_probability,
                'improvement_plan': improvement_plan,
                'scoring_methodology': self._get_scoring_methodology(),
                'quality_insights': self._generate_quality_insights(overall_score, category_scores, analysis_data),
                'calculated_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error calculating quality scores: {str(e)}")
            return self._get_fallback_quality_scores()
    
    def _calculate_category_score(self, category: str, score: int, analysis_data: Dict) -> CategoryScore:
        """Calculate detailed category score"""
        weight = self.category_weights.get(category, 0.2)
        
        # Calculate improvement potential
        improvement_potential = min(100 - score, 30) if score < 90 else 0
        
        # Identify key factors affecting this category
        key_factors = self._identify_key_factors(category, score, analysis_data)
        
        return CategoryScore(
            score=score,
            weight=weight,
            improvement_potential=improvement_potential,
            key_factors=key_factors
        )
    
    def _calculate_overall_score(self, scores: Dict[str, int]) -> int:
        """Calculate weighted overall score"""
        weighted_sum = sum(scores[category] * self.category_weights[category] for category in scores)
        return round(weighted_sum)
    

    
    def _identify_key_factors(self, category: str, score: int, analysis_data: Dict) -> List[str]:
        """Identify key factors affecting category score"""
        factors = []
        
        if category == 'structure':
            if score < 70:
                factors.extend(['Poor paragraph organization', 'Weak transitions', 'Unclear flow'])
            elif score < 85:
                factors.extend(['Minor structural issues', 'Could improve transitions'])
            else:
                factors.extend(['Well-organized', 'Clear progression', 'Good flow'])
                
        elif category == 'content':
            weaknesses_count = len(analysis_data.get('weaknesses', []))
            strengths_count = len(analysis_data.get('strengths', []))
            
            if score < 70:
                factors.extend(['Lacks depth', 'Generic content', 'Weak examples'])
            elif score < 85:
                factors.extend(['Good content with room for improvement', 'Could add more examples'])
            else:
                factors.extend(['Rich content', 'Strong examples', 'Compelling narrative'])
                
        elif category == 'language':
            if score < 70:
                factors.extend(['Grammar errors', 'Vocabulary issues', 'Unclear expression'])
            elif score < 85:
                factors.extend(['Good language with minor errors', 'Could improve clarity'])
            else:
                factors.extend(['Excellent grammar', 'Sophisticated vocabulary', 'Clear expression'])
                
        elif category == 'specificity':
            missing_count = len(analysis_data.get('missing_elements', []))
            if score < 70:
                factors.extend(['Vague statements', 'Lacks concrete examples', 'Generic descriptions'])
            elif score < 85:
                factors.extend(['Some specific details', 'Could add more examples'])
            else:
                factors.extend(['Highly specific', 'Concrete examples', 'Detailed descriptions'])
                
        elif category == 'impact':
            if score < 70:
                factors.extend(['Low engagement', 'Forgettable content', 'Weak conclusion'])
            elif score < 85:
                factors.extend(['Moderately engaging', 'Could be more memorable'])
            else:
                factors.extend(['Highly engaging', 'Memorable content', 'Strong impact'])
        
        return factors[:3]  # Return top 3 factors
    
    def _generate_improvement_plan(self, category_scores: Dict[str, Dict], analysis_data: Dict) -> Dict[str, Any]:
        """Generate comprehensive improvement plan"""
        # Identify priority areas (lowest scores with highest weights)
        priority_categories = sorted(
            category_scores.items(),
            key=lambda x: (x[1]['score'] * x[1]['weight'], -x[1]['improvement_potential'])
        )[:3]
        
        # Generate specific recommendations
        recommendations = []
        for category, score_data in priority_categories:
            if score_data['improvement_potential'] > 0:
                recommendations.append({
                    'category': category,
                    'current_score': score_data['score'],
                    'potential_gain': score_data['improvement_potential'],
                    'priority': 'High' if score_data['score'] < 70 else 'Medium' if score_data['score'] < 85 else 'Low',
                    'actions': self._get_improvement_actions(category, score_data['score']),
                    'estimated_time': self._estimate_improvement_time(category, score_data['improvement_potential'])
                })
        
        # Calculate potential overall improvement
        potential_improvement = sum(
            (cat_score['improvement_potential'] * cat_score['weight']) 
            for cat_score in category_scores.values()
        )
        
        return {
            'priority_areas': recommendations,
            'potential_overall_improvement': round(potential_improvement),
            'estimated_total_time': self._estimate_total_improvement_time(recommendations),
            'success_factors': self._get_success_factors(category_scores)
        }
    
    def _get_improvement_actions(self, category: str, score: int) -> List[str]:
        """Get specific improvement actions for a category"""
        actions = {
            'structure': {
                'low': [
                    'Reorganize paragraphs for logical flow',
                    'Add clear topic sentences',
                    'Improve transitions between sections',
                    'Create stronger introduction and conclusion'
                ],
                'medium': [
                    'Refine paragraph transitions',
                    'Strengthen conclusion',
                    'Improve section balance'
                ],
                'high': [
                    'Fine-tune paragraph flow',
                    'Polish transitions'
                ]
            },
            'content': {
                'low': [
                    'Add specific examples and achievements',
                    'Develop career goals more clearly',
                    'Include relevant experiences',
                    'Remove generic statements'
                ],
                'medium': [
                    'Strengthen examples with quantifiable results',
                    'Add more depth to experiences',
                    'Clarify future goals'
                ],
                'high': [
                    'Enhance narrative coherence',
                    'Add unique perspectives'
                ]
            },
            'language': {
                'low': [
                    'Fix grammar and spelling errors',
                    'Improve sentence structure',
                    'Use more sophisticated vocabulary',
                    'Ensure consistent tone'
                ],
                'medium': [
                    'Refine word choice',
                    'Improve sentence variety',
                    'Polish expression'
                ],
                'high': [
                    'Enhance stylistic elements',
                    'Perfect tone and voice'
                ]
            },
            'specificity': {
                'low': [
                    'Replace vague statements with concrete examples',
                    'Add quantifiable achievements',
                    'Include specific project details',
                    'Mention exact skills and technologies'
                ],
                'medium': [
                    'Add more detailed examples',
                    'Include specific outcomes',
                    'Quantify achievements'
                ],
                'high': [
                    'Enhance detail depth',
                    'Add unique specifics'
                ]
            },
            'impact': {
                'low': [
                    'Create a compelling opening',
                    'Develop a strong personal narrative',
                    'Add emotional connection',
                    'Strengthen conclusion'
                ],
                'medium': [
                    'Enhance storytelling elements',
                    'Improve narrative flow',
                    'Add memorable details'
                ],
                'high': [
                    'Perfect narrative arc',
                    'Add unique voice elements'
                ]
            }
        }
        
        level = 'low' if score < 70 else 'medium' if score < 85 else 'high'
        return actions.get(category, {}).get(level, ['General improvement needed'])
    
    def _estimate_improvement_time(self, category: str, potential: int) -> str:
        """Estimate time needed for improvement"""
        base_times = {
            'structure': 2,  # hours
            'content': 4,
            'language': 3,
            'specificity': 3,
            'impact': 4
        }
        
        base_time = base_times.get(category, 3)
        multiplier = potential / 20  # Scale based on improvement potential
        total_hours = base_time * multiplier
        
        if total_hours < 2:
            return "1-2 hours"
        elif total_hours < 4:
            return "2-4 hours"
        elif total_hours < 8:
            return "4-8 hours"
        else:
            return "8+ hours"
    
    def _estimate_total_improvement_time(self, recommendations: List[Dict]) -> str:
        """Estimate total time for all improvements"""
        time_mapping = {
            "1-2 hours": 1.5,
            "2-4 hours": 3,
            "4-8 hours": 6,
            "8+ hours": 10
        }
        
        total_hours = sum(time_mapping.get(rec['estimated_time'], 3) for rec in recommendations)
        
        if total_hours < 4:
            return "Half day"
        elif total_hours < 8:
            return "1 day"
        elif total_hours < 16:
            return "2 days"
        else:
            return "3+ days"
    
    def _calculate_success_probability(self, overall_score: int, category_scores: Dict) -> Dict[str, Any]:
        """Calculate probability of admission success"""
        # Base probability from overall score
        if overall_score >= 90:
            base_prob = 85
        elif overall_score >= 80:
            base_prob = 70
        elif overall_score >= 70:
            base_prob = 55
        elif overall_score >= 60:
            base_prob = 35
        else:
            base_prob = 15
        
        # Adjust based on category balance
        score_variance = max(category_scores.values(), key=lambda x: x['score'])['score'] - min(category_scores.values(), key=lambda x: x['score'])['score']
        if score_variance > 30:
            base_prob -= 10  # Penalize unbalanced profiles
        elif score_variance < 15:
            base_prob += 5   # Reward balanced profiles
        
        # Confidence level
        if overall_score >= 85:
            confidence = "High"
        elif overall_score >= 70:
            confidence = "Medium"
        else:
            confidence = "Low"
        
        return {
            'probability': max(5, min(95, base_prob)),  # Clamp between 5-95%
            'confidence_level': confidence,
            'factors': self._get_success_factors(category_scores),
            'risk_areas': self._get_risk_areas(category_scores)
        }
    
    def _get_success_factors(self, category_scores: Dict) -> List[str]:
        """Identify factors contributing to success"""
        factors = []
        for category, score_data in category_scores.items():
            if score_data['score'] >= 80:
                factors.append(f"Strong {category} ({score_data['score']}/100)")
        
        if not factors:
            factors.append("Focus on fundamental improvements needed")
        
        return factors
    
    def _get_risk_areas(self, category_scores: Dict) -> List[str]:
        """Identify risk areas that could hurt admission chances"""
        risks = []
        for category, score_data in category_scores.items():
            if score_data['score'] < 60:
                risks.append(f"Weak {category} ({score_data['score']}/100)")
        
        return risks
    

    
    def _generate_quality_insights(self, overall_score: int, category_scores: Dict, analysis_data: Dict) -> List[Dict[str, str]]:
        """Generate actionable quality insights"""
        insights = []
        
        # Overall performance insight
        if overall_score >= 85:
            insights.append({
                'type': 'success',
                'title': 'Excellent Overall Quality',
                'message': 'Your SOP demonstrates excellent quality and strong potential for success.'
            })
        elif overall_score >= 70:
            insights.append({
                'type': 'warning',
                'title': 'Good Foundation, Room for Improvement',
                'message': 'Your SOP has solid fundamentals but could benefit from targeted improvements to stand out.'
            })
        else:
            insights.append({
                'type': 'error',
                'title': 'Significant Improvement Needed',
                'message': 'Your SOP requires substantial revision to meet competitive standards.'
            })
        
        # Category-specific insights
        for category, score_data in category_scores.items():
            if score_data['score'] >= 90:
                insights.append({
                    'type': 'success',
                    'title': f'Exceptional {category.title()}',
                    'message': f'Your {category} is in the top 5% - this is a major strength of your application.'
                })
            elif score_data['score'] < 60:
                insights.append({
                    'type': 'error',
                    'title': f'{category.title()} Needs Attention',
                    'message': f'Your {category} score is below average and could significantly impact your application.'
                })
        
        # Balance insight
        scores = [score_data['score'] for score_data in category_scores.values()]
        if max(scores) - min(scores) > 30:
            insights.append({
                'type': 'warning',
                'title': 'Unbalanced Profile',
                'message': 'Large gaps between category scores suggest focusing on your weakest areas first.'
            })
        
        return insights
    
    def _get_scoring_methodology(self) -> Dict[str, Any]:
        """Return scoring methodology information"""
        return {
            'description': 'Quality scores are calculated using weighted averages across five key dimensions',
            'weights': self.category_weights,

            'categories': {
                'structure': 'Organization, flow, and logical progression',
                'content': 'Depth, relevance, and compelling narrative',
                'language': 'Grammar, vocabulary, and clarity',
                'specificity': 'Concrete examples and detailed descriptions',
                'impact': 'Memorability, persuasiveness, and engagement'
            },
            'scoring_scale': {
                '90-100': 'Exceptional (Top 5%)',
                '80-89': 'Excellent (Top 15%)',
                '70-79': 'Good (Above Average)',
                '60-69': 'Average',
                '50-59': 'Below Average',
                '0-49': 'Poor'
            }
        }
    
    def _get_grade_from_score(self, score: int) -> str:
        """Convert numeric score to letter grade"""
        if score >= 90:
            return 'A+'
        elif score >= 80:
            return 'A'
        elif score >= 70:
            return 'B'
        elif score >= 60:
            return 'C'
        elif score >= 50:
            return 'D'
        else:
            return 'F'
    
    def _get_discrepancy_quality_scores(self) -> Dict[str, Any]:
        """Return quality scores for discrepancy cases"""
        category_scores = {}
        for category, weight in self.category_weights.items():
            category_scores[category] = {
                'score': 0,
                'weight': weight,

                'improvement_potential': 0,
                'key_factors': ['Fix discrepancy first']
            }
        
        return {
            'overall_score': 0,
            'overall_grade': 'N/A',

            'category_scores': category_scores,
            'success_probability': {
                'probability': 0,
                'confidence_level': 'N/A',
                'factors': [],
                'risk_areas': ['Content discrepancy must be resolved']
            },
            'improvement_plan': {
                'priority_areas': [{
                    'category': 'content_alignment',
                    'current_score': 0,
                    'potential_gain': 100,
                    'priority': 'Critical',
                    'actions': ['Resolve content discrepancy', 'Align content with selected program'],
                    'estimated_time': '2-4 hours'
                }],
                'potential_overall_improvement': 0,
                'estimated_total_time': 'Fix discrepancy first',
                'success_factors': []
            },
            'scoring_methodology': self._get_scoring_methodology(),

            'quality_insights': [{
                'type': 'error',
                'title': 'Content Discrepancy Detected',
                'message': 'Quality assessment cannot be performed until content alignment issues are resolved.'
            }],
            'calculated_at': datetime.now().isoformat()
        }
    
    def _get_fallback_quality_scores(self) -> Dict[str, Any]:
        """Return fallback quality scores in case of errors"""
        category_scores = {}
        for category, weight in self.category_weights.items():
            category_scores[category] = {
                'score': 50,
                'weight': weight,

                'improvement_potential': 25,
                'key_factors': ['Analysis unavailable']
            }
        
        return {
            'overall_score': 50,
            'overall_grade': 'C',

            'category_scores': category_scores,
            'success_probability': {
                'probability': 35,
                'confidence_level': 'Low',
                'factors': ['Analysis incomplete'],
                'risk_areas': ['Unable to assess properly']
            },
            'improvement_plan': {
                'priority_areas': [],
                'potential_overall_improvement': 0,
                'estimated_total_time': 'Unknown',
                'success_factors': []
            },
            'scoring_methodology': self._get_scoring_methodology(),

            'quality_insights': [{
                'type': 'warning',
                'title': 'Analysis Incomplete',
                'message': 'Quality assessment could not be completed. Please try again.'
            }],
            'calculated_at': datetime.now().isoformat()
        }