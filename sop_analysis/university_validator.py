import openai
import json
import logging
from django.conf import settings
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

class UniversityCountryValidator:
    """
    AI-powered validator to detect discrepancies between university names and countries
    """
    
    def __init__(self):
        self.openai_client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
        
        # Known university-country mappings for quick validation
        self.known_universities = {
            'US': [
                'Harvard University', 'Stanford University', 'MIT', 'Yale University',
                'Princeton University', 'Columbia University', 'University of Chicago',
                'University of Pennsylvania', 'Northwestern University', 'Duke University',
                'Johns Hopkins University', 'Dartmouth College', 'Brown University',
                'Vanderbilt University', 'Rice University', 'Washington University',
                'Cornell University', 'University of Notre Dame', 'UCLA', 'UC Berkeley',
                'University of Southern California', 'Carnegie Mellon University',
                'Georgetown University', 'University of Virginia', 'Wake Forest University',
                'Tufts University', 'Boston College', 'New York University', 'Brandeis University'
            ],
            'UK': [
                'University of Oxford', 'University of Cambridge', 'Imperial College London',
                'London School of Economics', 'University College London', 'Kings College London',
                'University of Edinburgh', 'University of Manchester', 'University of Warwick',
                'University of Bristol', 'University of Glasgow', 'University of Birmingham',
                'University of Sheffield', 'University of Nottingham', 'University of Southampton',
                'University of Leeds', 'University of York', 'Lancaster University',
                'University of Bath', 'University of Exeter', 'Durham University',
                'Wrexham University', 'Glyndwr University', 'University of Wales'
            ],
            'CA': [
                'University of Toronto', 'University of British Columbia', 'McGill University',
                'University of Alberta', 'McMaster University', 'University of Waterloo',
                'Queens University', 'University of Calgary', 'University of Ottawa',
                'Simon Fraser University', 'University of Victoria', 'Carleton University',
                'York University', 'Concordia University', 'University of Saskatchewan'
            ],
            'AU': [
                'University of Melbourne', 'Australian National University', 'University of Sydney',
                'University of Queensland', 'University of New South Wales', 'Monash University',
                'University of Western Australia', 'University of Adelaide', 'Macquarie University',
                'Queensland University of Technology', 'University of Technology Sydney',
                'Deakin University', 'Griffith University', 'La Trobe University'
            ],
            'DE': [
                'Technical University of Munich', 'Ludwig Maximilian University of Munich',
                'Heidelberg University', 'Humboldt University of Berlin', 'University of Freiburg',
                'RWTH Aachen University', 'University of Göttingen', 'University of Tübingen',
                'Free University of Berlin', 'University of Hamburg', 'University of Cologne',
                'Technical University of Berlin', 'University of Bonn', 'University of Mannheim'
            ]
        }
    
    def validate_university_country(self, university_name: str, country_code: str) -> Dict:
        """
        Validate if university exists in the specified country
        
        Args:
            university_name: Name of the university
            country_code: Country code (US, UK, CA, AU, DE, etc.)
            
        Returns:
            Dict with validation results
        """
        try:
            # Quick check against known universities
            quick_result = self._quick_validation(university_name, country_code)
            if quick_result['is_definitive']:
                return quick_result
            
            # AI-powered validation for unknown universities
            ai_result = self._ai_validation(university_name, country_code)
            return ai_result
            
        except Exception as e:
            logger.error(f"Error validating university-country: {e}")
            return {
                'has_discrepancy': False,
                'confidence_level': 'low',
                'is_valid': True,
                'message': 'Unable to validate due to technical error',
                'suggestions': [],
                'error': str(e)
            }
    
    def _quick_validation(self, university_name: str, country_code: str) -> Dict:
        """Quick validation against known university database"""
        
        if country_code not in self.known_universities:
            return {'is_definitive': False}
        
        known_unis = self.known_universities[country_code]
        
        # Exact match
        if university_name in known_unis:
            return {
                'is_definitive': True,
                'has_discrepancy': False,
                'confidence_level': 'high',
                'is_valid': True,
                'message': f'{university_name} is correctly located in {self._get_country_name(country_code)}',
                'suggestions': []
            }
        
        # Partial match check
        for known_uni in known_unis:
            if self._is_similar_name(university_name, known_uni):
                return {
                    'is_definitive': True,
                    'has_discrepancy': False,
                    'confidence_level': 'high',
                    'is_valid': True,
                    'message': f'{university_name} appears to be {known_uni} in {self._get_country_name(country_code)}',
                    'suggestions': [f'Did you mean "{known_uni}"?']
                }
        
        # Check if university exists in other countries
        for other_country, unis in self.known_universities.items():
            if other_country != country_code:
                for uni in unis:
                    if self._is_similar_name(university_name, uni):
                        return {
                            'is_definitive': True,
                            'has_discrepancy': True,
                            'confidence_level': 'high',
                            'is_valid': False,
                            'message': f'{university_name} appears to be located in {self._get_country_name(other_country)}, not {self._get_country_name(country_code)}',
                            'suggestions': [
                                f'Change country to {self._get_country_name(other_country)}',
                                f'Verify if you meant a different university in {self._get_country_name(country_code)}'
                            ],
                            'correct_country': other_country,
                            'correct_country_name': self._get_country_name(other_country)
                        }
        
        return {'is_definitive': False}
    
    def _ai_validation(self, university_name: str, country_code: str) -> Dict:
        """AI-powered validation using OpenAI"""
        
        country_name = self._get_country_name(country_code)
        
        prompt = f"""
        Analyze if the university "{university_name}" is located in {country_name}.
        
        Please provide a JSON response with the following structure:
        {{
            "has_discrepancy": boolean,
            "confidence_level": "high" | "medium" | "low",
            "is_valid": boolean,
            "message": "Brief explanation",
            "correct_country": "country name if different",
            "correct_country_code": "country code if different",
            "suggestions": ["list of suggestions"],
            "university_exists": boolean,
            "alternative_names": ["list of possible correct names"]
        }}
        
        Consider:
        1. Exact university name matches
        2. Common abbreviations and variations
        3. Campus locations and branches
        4. Similar sounding universities
        5. Typos or misspellings
        
        Be accurate and provide helpful suggestions.
        """
        
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are an expert in global universities and their locations. Provide accurate, helpful validation of university-country combinations."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=500
            )
            
            result_text = response.choices[0].message.content.strip()
            
            # Parse JSON response
            try:
                result = json.loads(result_text)
                
                # Ensure all required fields exist
                default_result = {
                    'has_discrepancy': False,
                    'confidence_level': 'medium',
                    'is_valid': True,
                    'message': 'University validation completed',
                    'suggestions': [],
                    'university_exists': True
                }
                
                # Merge with defaults
                for key, default_value in default_result.items():
                    if key not in result:
                        result[key] = default_value
                
                return result
                
            except json.JSONDecodeError:
                # Fallback parsing if JSON is malformed
                return self._parse_fallback_response(result_text, university_name, country_name)
                
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return {
                'has_discrepancy': False,
                'confidence_level': 'low',
                'is_valid': True,
                'message': 'Unable to validate university location',
                'suggestions': ['Please verify university name and country manually'],
                'error': str(e)
            }
    
    def _parse_fallback_response(self, response_text: str, university_name: str, country_name: str) -> Dict:
        """Fallback parsing when JSON parsing fails"""
        
        response_lower = response_text.lower()
        
        has_discrepancy = any(word in response_lower for word in [
            'not located', 'incorrect', 'wrong country', 'discrepancy', 
            'not in', 'actually in', 'located in'
        ])
        
        is_valid = not has_discrepancy
        
        confidence = 'medium'
        if 'definitely' in response_lower or 'certainly' in response_lower:
            confidence = 'high'
        elif 'might' in response_lower or 'possibly' in response_lower:
            confidence = 'low'
        
        return {
            'has_discrepancy': has_discrepancy,
            'confidence_level': confidence,
            'is_valid': is_valid,
            'message': f'AI analysis of {university_name} in {country_name}',
            'suggestions': ['Please verify university details manually'],
            'raw_response': response_text
        }
    
    def _is_similar_name(self, name1: str, name2: str) -> bool:
        """Check if two university names are similar"""
        
        # Normalize names
        name1_clean = self._normalize_university_name(name1)
        name2_clean = self._normalize_university_name(name2)
        
        # Exact match after normalization
        if name1_clean == name2_clean:
            return True
        
        # Check if one contains the other
        if name1_clean in name2_clean or name2_clean in name1_clean:
            return True
        
        # Check common abbreviations
        abbreviations = {
            'university': ['univ', 'u'],
            'college': ['coll', 'c'],
            'institute': ['inst', 'i'],
            'technology': ['tech', 't'],
            'science': ['sci', 's']
        }
        
        for full, abbrevs in abbreviations.items():
            for abbrev in abbrevs:
                if (full in name1_clean and abbrev in name2_clean) or \
                   (full in name2_clean and abbrev in name1_clean):
                    return True
        
        return False
    
    def _normalize_university_name(self, name: str) -> str:
        """Normalize university name for comparison"""
        
        # Convert to lowercase and remove extra spaces
        normalized = ' '.join(name.lower().split())
        
        # Remove common prefixes/suffixes
        prefixes_to_remove = ['the ', 'university of ', 'college of ']
        suffixes_to_remove = [' university', ' college', ' institute', ' school']
        
        for prefix in prefixes_to_remove:
            if normalized.startswith(prefix):
                normalized = normalized[len(prefix):]
        
        for suffix in suffixes_to_remove:
            if normalized.endswith(suffix):
                normalized = normalized[:-len(suffix)]
        
        return normalized.strip()
    
    def _get_country_name(self, country_code: str) -> str:
        """Get full country name from code"""
        
        country_names = {
            'US': 'United States',
            'UK': 'United Kingdom', 
            'CA': 'Canada',
            'AU': 'Australia',
            'DE': 'Germany',
            'FR': 'France',
            'NL': 'Netherlands',
            'SG': 'Singapore',
            'IN': 'India',
            'CH': 'Switzerland',
            'SE': 'Sweden',
            'NO': 'Norway',
            'DK': 'Denmark',
            'FI': 'Finland',
            'NZ': 'New Zealand',
            'JP': 'Japan',
            'KR': 'South Korea',
            'CN': 'China',
            'HK': 'Hong Kong'
        }
        
        return country_names.get(country_code, country_code)
    
    def batch_validate_universities(self, university_country_pairs: List[Tuple[str, str]]) -> List[Dict]:
        """Validate multiple university-country pairs"""
        
        results = []
        for university, country in university_country_pairs:
            result = self.validate_university_country(university, country)
            result['university_name'] = university
            result['country_code'] = country
            results.append(result)
        
        return results
    
    def get_suggestions_for_country(self, country_code: str, limit: int = 10) -> List[str]:
        """Get popular universities for a specific country"""
        
        if country_code in self.known_universities:
            return self.known_universities[country_code][:limit]
        
        return []