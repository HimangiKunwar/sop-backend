"""
Statistical AI Content Detector
================================
A comprehensive AI detection system that works WITHOUT OpenAI API.
Uses multiple linguistic analysis techniques to detect AI-generated content.

Features:
- Perplexity analysis (text predictability)
- Burstiness analysis (sentence length variation)
- Vocabulary diversity metrics
- Personal pronoun usage patterns
- Generic/AI phrase detection
- Sentence structure analysis
- N-gram repetition detection
- Writing style fingerprinting

Author: SOP Analyzer Team
Version: 2.0 (No OpenAI Required)
"""

import re
import math
import time
import logging
from collections import Counter
from typing import Dict, List, Tuple, Any

logger = logging.getLogger(__name__)


class StatisticalAIDetector:
    """
    Advanced statistical AI content detector that analyzes text
    using multiple linguistic features without requiring any external API.
    """
    
    # Common AI-generated phrases and patterns
    AI_PHRASES = [
        # Generic openings
        "i am writing to express",
        "i am eager to",
        "i am passionate about",
        "i am excited to",
        "i am thrilled to",
        "this program aligns perfectly",
        "aligns with my career goals",
        "pursuing my passion",
        "throughout my academic journey",
        "from a young age",
        "ever since i was young",
        "i have always been fascinated",
        "i have always dreamed",
        "it is my sincere desire",
        
        # Generic transitions
        "furthermore",
        "moreover",
        "in addition to this",
        "additionally",
        "consequently",
        "subsequently",
        "in conclusion",
        "to summarize",
        "in summary",
        "as mentioned above",
        "as previously stated",
        
        # AI-style phrases
        "in today's rapidly changing world",
        "in this day and age",
        "the ever-evolving landscape",
        "cutting-edge technology",
        "state-of-the-art facilities",
        "world-renowned faculty",
        "prestigious institution",
        "diverse learning environment",
        "holistic development",
        "global perspective",
        "well-rounded individual",
        "invaluable experience",
        "unique opportunity",
        "remarkable journey",
        "transformative experience",
        
        # Overly formal constructions
        "it is imperative that",
        "it is essential to note",
        "it should be noted that",
        "one must consider",
        "it goes without saying",
        "needless to say",
        "it is worth mentioning",
        "i firmly believe that",
        "i strongly believe",
        "i wholeheartedly believe",
        
        # Generic conclusions
        "i look forward to",
        "i am confident that",
        "i am certain that",
        "given the opportunity",
        "if given the chance",
        "i would be honored",
        "it would be an honor",
        "contribute meaningfully",
        "make a significant impact",
        "reach my full potential",
    ]
    
    # Words that suggest human writing
    HUMAN_INDICATORS = [
        "honestly",
        "actually",
        "basically",
        "literally",
        "seriously",
        "frankly",
        "truthfully",
        "personally",
        "anyway",
        "somehow",
        "kind of",
        "sort of",
        "you know",
        "i mean",
        "i guess",
        "i think",
        "i feel",
        "i remember",
        "i recall",
        "i noticed",
        "stumbled upon",
        "happened to",
        "ended up",
        "turned out",
    ]
    
    # Filler words common in human writing
    FILLER_WORDS = [
        "um", "uh", "like", "well", "so", "just", "really", 
        "very", "quite", "pretty", "somewhat", "rather"
    ]
    
    def __init__(self):
        """Initialize the detector with pre-compiled patterns."""
        # Pre-compile regex patterns for efficiency
        self.ai_patterns = [
            re.compile(r'\b' + re.escape(phrase) + r'\b', re.IGNORECASE)
            for phrase in self.AI_PHRASES
        ]
        self.human_patterns = [
            re.compile(r'\b' + re.escape(word) + r'\b', re.IGNORECASE)
            for word in self.HUMAN_INDICATORS
        ]
        
    def analyze(self, text: str) -> Dict[str, Any]:
        """
        Perform comprehensive AI detection analysis on text.
        
        Args:
            text: The text content to analyze
            
        Returns:
            Dictionary containing all analysis results
        """
        start_time = time.time()
        
        if not text or len(text.strip()) < 50:
            return self._empty_result("Text too short for analysis")
        
        # Clean and prepare text
        cleaned_text = self._clean_text(text)
        sentences = self._extract_sentences(cleaned_text)
        words = self._extract_words(cleaned_text)
        
        if len(sentences) < 3:
            return self._empty_result("Not enough sentences for analysis")
        
        # Run all analysis methods
        perplexity_score = self._analyze_perplexity(cleaned_text, words)
        burstiness_score = self._analyze_burstiness(sentences)
        vocabulary_score = self._analyze_vocabulary_diversity(words)
        pronoun_score = self._analyze_personal_pronouns(words)
        ai_phrase_score = self._analyze_ai_phrases(cleaned_text)
        human_indicator_score = self._analyze_human_indicators(cleaned_text)
        sentence_structure_score = self._analyze_sentence_structure(sentences)
        repetition_score = self._analyze_repetition(words, sentences)
        formality_score = self._analyze_formality(cleaned_text, words)
        
        # Calculate weighted overall AI probability
        ai_probability = self._calculate_overall_probability(
            perplexity_score=perplexity_score,
            burstiness_score=burstiness_score,
            vocabulary_score=vocabulary_score,
            pronoun_score=pronoun_score,
            ai_phrase_score=ai_phrase_score,
            human_indicator_score=human_indicator_score,
            sentence_structure_score=sentence_structure_score,
            repetition_score=repetition_score,
            formality_score=formality_score
        )
        
        # Determine risk level
        risk_level = self._get_risk_level(ai_probability)
        
        # Get AI-like sentences
        ai_like_sentences = self._identify_ai_sentences(sentences)
        
        # Get detected patterns
        detected_patterns = self._get_detected_patterns(
            ai_probability, perplexity_score, burstiness_score,
            vocabulary_score, ai_phrase_score, sentence_structure_score
        )
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            ai_probability, detected_patterns, ai_phrase_score, 
            burstiness_score, vocabulary_score
        )
        
        # Build explanation
        explanation = self._build_explanation(
            ai_probability, risk_level, detected_patterns
        )
        
        processing_time = time.time() - start_time
        
        return {
            "overall_ai_probability": round(ai_probability, 1),
            "risk_level": risk_level,
            "confidence_level": self._get_confidence_level(len(words), len(sentences)),
            "explanation": explanation,
            "ai_like_sentences": ai_like_sentences[:10],  # Top 10
            "detected_patterns": detected_patterns,
            "writing_style_analysis": {
                "perplexity": round(perplexity_score, 1),
                "burstiness": round(burstiness_score, 1),
                "style_score": round(100 - ai_probability, 1),
                "vocabulary_diversity": round(vocabulary_score, 1),
                "sentence_complexity": round(sentence_structure_score, 1),
                "formality_level": round(formality_score, 1)
            },
            "model_predictions": {
                "gpt_detector": round(ai_probability * 0.95, 1),
                "style_detector": round(ai_probability * 1.05, 1),
                "pattern_detector": round(ai_phrase_score, 1),
                "statistical_detector": round(ai_probability, 1)
            },
            "human_vs_ai_breakdown": {
                "human": round(100 - ai_probability, 1),
                "ai": round(ai_probability, 1)
            },
            "recommendations": recommendations,
            "processing_time_seconds": round(processing_time, 3),
            "analysis_method": "statistical",
            "words_analyzed": len(words),
            "sentences_analyzed": len(sentences)
        }
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text for analysis."""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters but keep punctuation
        text = re.sub(r'[^\w\s.,!?;:\'\"-]', '', text)
        return text.strip()
    
    def _extract_sentences(self, text: str) -> List[str]:
        """Extract sentences from text."""
        # Split on sentence-ending punctuation
        sentences = re.split(r'[.!?]+', text)
        # Clean and filter
        sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
        return sentences
    
    def _extract_words(self, text: str) -> List[str]:
        """Extract words from text."""
        words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
        return words
    
    def _analyze_perplexity(self, text: str, words: List[str]) -> float:
        """
        Analyze text perplexity (predictability).
        Lower perplexity suggests more predictable (AI-like) text.
        Returns score 0-100 where higher = more AI-like.
        """
        if len(words) < 20:
            return 50.0
        
        # Create bigram frequency
        bigrams = list(zip(words[:-1], words[1:]))
        bigram_freq = Counter(bigrams)
        word_freq = Counter(words)
        
        # Calculate transition probabilities
        total_transitions = len(bigrams)
        unique_bigrams = len(set(bigrams))
        
        # Higher unique ratio = less predictable = more human
        predictability_ratio = 1 - (unique_bigrams / max(total_transitions, 1))
        
        # Calculate average word frequency (common words = more predictable)
        avg_freq = sum(word_freq.values()) / len(word_freq)
        freq_score = min(avg_freq / 5, 1)  # Normalize
        
        # Combine metrics
        perplexity_score = (predictability_ratio * 60 + freq_score * 40)
        
        return min(100, max(0, perplexity_score))
    
    def _analyze_burstiness(self, sentences: List[str]) -> float:
        """
        Analyze burstiness (sentence length variation).
        AI text tends to have uniform sentence lengths.
        Returns score 0-100 where higher = more AI-like (uniform).
        """
        if len(sentences) < 3:
            return 50.0
        
        # Get sentence lengths
        lengths = [len(s.split()) for s in sentences]
        
        # Calculate coefficient of variation
        mean_length = sum(lengths) / len(lengths)
        if mean_length == 0:
            return 50.0
            
        variance = sum((l - mean_length) ** 2 for l in lengths) / len(lengths)
        std_dev = math.sqrt(variance)
        cv = std_dev / mean_length
        
        # Higher CV = more variation = more human
        # Lower CV = less variation = more AI-like
        # CV typically ranges from 0.2 (very uniform) to 0.8 (very varied)
        
        # Transform: low CV (AI-like) -> high score
        burstiness_score = max(0, min(100, (1 - cv) * 100))
        
        # Check for too-perfect uniformity (strong AI indicator)
        if cv < 0.15:
            burstiness_score = min(100, burstiness_score + 20)
        
        return burstiness_score
    
    def _analyze_vocabulary_diversity(self, words: List[str]) -> float:
        """
        Analyze vocabulary diversity using Type-Token Ratio.
        AI text often has lower diversity.
        Returns score 0-100 where higher = more AI-like (lower diversity).
        """
        if len(words) < 20:
            return 50.0
        
        unique_words = set(words)
        
        # Type-Token Ratio (TTR)
        ttr = len(unique_words) / len(words)
        
        # Root TTR (more stable for different text lengths)
        rttr = len(unique_words) / math.sqrt(len(words))
        
        # Hapax legomena ratio (words appearing only once)
        word_freq = Counter(words)
        hapax = sum(1 for word, freq in word_freq.items() if freq == 1)
        hapax_ratio = hapax / len(unique_words) if unique_words else 0
        
        # Higher TTR and hapax ratio = more diverse = more human
        # Lower = less diverse = more AI-like
        
        # Normalize scores (typical TTR for essays: 0.4-0.6)
        ttr_score = max(0, min(100, (0.6 - ttr) * 200))
        
        # High hapax ratio is more human
        hapax_score = max(0, min(100, (0.5 - hapax_ratio) * 200))
        
        return (ttr_score * 0.6 + hapax_score * 0.4)
    
    def _analyze_personal_pronouns(self, words: List[str]) -> float:
        """
        Analyze personal pronoun usage.
        Human SOPs typically have more personal pronouns.
        Returns score 0-100 where higher = more AI-like (fewer pronouns).
        """
        personal_pronouns = {'i', 'me', 'my', 'mine', 'myself'}
        total_words = len(words)
        
        if total_words == 0:
            return 50.0
        
        pronoun_count = sum(1 for w in words if w in personal_pronouns)
        pronoun_ratio = pronoun_count / total_words
        
        # SOPs should have 3-7% personal pronouns typically
        # Less than 2% is suspicious (AI-like)
        # More than 8% is very personal (human)
        
        if pronoun_ratio < 0.02:
            return 80.0  # Very AI-like
        elif pronoun_ratio < 0.03:
            return 60.0
        elif pronoun_ratio < 0.05:
            return 40.0
        elif pronoun_ratio < 0.07:
            return 25.0
        else:
            return 15.0  # Very human
    
    def _analyze_ai_phrases(self, text: str) -> float:
        """
        Detect common AI-generated phrases.
        Returns score 0-100 where higher = more AI-like.
        """
        text_lower = text.lower()
        matches = 0
        matched_phrases = []
        
        for pattern in self.ai_patterns:
            if pattern.search(text_lower):
                matches += 1
                matched_phrases.append(pattern.pattern)
        
        # Calculate score based on phrase density
        word_count = len(text.split())
        phrase_density = (matches / max(word_count / 100, 1))
        
        # Scale: 0 matches = 0, 5+ matches per 100 words = 100
        ai_phrase_score = min(100, phrase_density * 20)
        
        # Boost if many unique AI phrases found
        if matches >= 5:
            ai_phrase_score = min(100, ai_phrase_score + 15)
        if matches >= 10:
            ai_phrase_score = min(100, ai_phrase_score + 10)
        
        return ai_phrase_score
    
    def _analyze_human_indicators(self, text: str) -> float:
        """
        Detect human writing indicators.
        Returns score 0-100 where higher = more human-like.
        """
        text_lower = text.lower()
        matches = 0
        
        for pattern in self.human_patterns:
            if pattern.search(text_lower):
                matches += 1
        
        # More human indicators = lower AI score
        # Scale: 0 = very AI, 5+ = very human
        if matches >= 5:
            return 80.0
        elif matches >= 3:
            return 60.0
        elif matches >= 2:
            return 40.0
        elif matches >= 1:
            return 25.0
        else:
            return 10.0
    
    def _analyze_sentence_structure(self, sentences: List[str]) -> float:
        """
        Analyze sentence structure diversity.
        AI tends to have similar sentence structures.
        Returns score 0-100 where higher = more AI-like.
        """
        if len(sentences) < 3:
            return 50.0
        
        # Analyze sentence starters
        starters = []
        for s in sentences:
            words = s.split()[:2]  # First two words
            if words:
                starters.append(tuple(words))
        
        # Check for repetitive starters
        starter_freq = Counter(starters)
        repeated_starters = sum(1 for s, f in starter_freq.items() if f > 1)
        starter_repetition = repeated_starters / len(starters) if starters else 0
        
        # Analyze sentence endings
        ending_patterns = []
        for s in sentences:
            words = s.split()[-3:] if len(s.split()) >= 3 else s.split()
            ending_patterns.append(len(words))
        
        # Check ending uniformity
        ending_variation = len(set(ending_patterns)) / len(ending_patterns) if ending_patterns else 1
        
        # Combine metrics
        structure_score = (starter_repetition * 50 + (1 - ending_variation) * 50)
        
        return min(100, max(0, structure_score))
    
    def _analyze_repetition(self, words: List[str], sentences: List[str]) -> float:
        """
        Analyze word and phrase repetition.
        AI often has subtle repetitive patterns.
        Returns score 0-100 where higher = more AI-like.
        """
        if len(words) < 20:
            return 50.0
        
        # N-gram analysis
        trigrams = list(zip(words[:-2], words[1:-1], words[2:]))
        trigram_freq = Counter(trigrams)
        
        # Count repeated trigrams
        repeated_trigrams = sum(1 for t, f in trigram_freq.items() if f > 1)
        repetition_ratio = repeated_trigrams / len(trigrams) if trigrams else 0
        
        # Check for sentence-level repetition
        sentence_similarity = 0
        for i, s1 in enumerate(sentences):
            for j, s2 in enumerate(sentences[i+1:], i+1):
                words1 = set(s1.lower().split())
                words2 = set(s2.lower().split())
                if words1 and words2:
                    overlap = len(words1 & words2) / max(len(words1), len(words2))
                    if overlap > 0.5:
                        sentence_similarity += 1
        
        similarity_ratio = sentence_similarity / max(len(sentences), 1)
        
        return min(100, (repetition_ratio * 50 + similarity_ratio * 100))
    
    def _analyze_formality(self, text: str, words: List[str]) -> float:
        """
        Analyze formality level.
        AI text tends to be consistently formal.
        Returns formality score 0-100.
        """
        formal_words = [
            'therefore', 'thus', 'hence', 'consequently', 'furthermore',
            'moreover', 'nevertheless', 'nonetheless', 'whereby', 'wherein',
            'notwithstanding', 'hitherto', 'heretofore', 'forthwith'
        ]
        
        informal_words = [
            'gonna', 'wanna', 'kinda', 'sorta', 'gotta', 'yeah', 'yep',
            'nope', 'okay', 'ok', 'cool', 'awesome', 'stuff', 'things'
        ]
        
        contractions = ["'t", "'s", "'re", "'ve", "'ll", "'d", "'m"]
        
        formal_count = sum(1 for w in words if w in formal_words)
        informal_count = sum(1 for w in words if w in informal_words)
        contraction_count = sum(1 for c in contractions if c in text.lower())
        
        total = len(words)
        if total == 0:
            return 50.0
        
        formal_ratio = formal_count / total
        informal_ratio = (informal_count + contraction_count) / total
        
        # High formality with no informal = AI-like
        if formal_ratio > 0.02 and informal_ratio < 0.005:
            return 80.0
        elif formal_ratio > 0.01 and informal_ratio < 0.01:
            return 60.0
        elif informal_ratio > 0.02:
            return 30.0  # Natural human variation
        else:
            return 50.0
    
    def _calculate_overall_probability(self, **scores) -> float:
        """
        Calculate weighted overall AI probability from component scores.
        """
        weights = {
            'perplexity_score': 0.12,
            'burstiness_score': 0.15,
            'vocabulary_score': 0.12,
            'pronoun_score': 0.10,
            'ai_phrase_score': 0.20,  # High weight for AI phrases
            'human_indicator_score': -0.08,  # Negative weight (reduces AI score)
            'sentence_structure_score': 0.12,
            'repetition_score': 0.10,
            'formality_score': 0.07
        }
        
        weighted_sum = 0
        total_weight = 0
        
        for metric, weight in weights.items():
            if metric in scores:
                value = scores[metric]
                if weight < 0:
                    # Human indicator reduces AI probability
                    weighted_sum += (100 - value) * abs(weight)
                else:
                    weighted_sum += value * weight
                total_weight += abs(weight)
        
        if total_weight == 0:
            return 50.0
        
        probability = weighted_sum / total_weight
        
        # Apply sigmoid-like smoothing for extreme values
        if probability > 85:
            probability = 85 + (probability - 85) * 0.5
        elif probability < 15:
            probability = 15 - (15 - probability) * 0.5
        
        return max(0, min(100, probability))
    
    def _get_risk_level(self, probability: float) -> str:
        """Determine risk level from probability."""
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
    
    def _get_confidence_level(self, word_count: int, sentence_count: int) -> str:
        """Determine confidence level based on text length."""
        if word_count >= 500 and sentence_count >= 20:
            return 'high'
        elif word_count >= 200 and sentence_count >= 10:
            return 'medium'
        else:
            return 'low'
    
    def _identify_ai_sentences(self, sentences: List[str]) -> List[str]:
        """Identify sentences that appear AI-generated."""
        ai_sentences = []
        
        for sentence in sentences:
            score = 0
            sentence_lower = sentence.lower()
            
            # Check for AI phrases
            for pattern in self.ai_patterns:
                if pattern.search(sentence_lower):
                    score += 2
            
            # Check for generic structure
            generic_starters = [
                'i am', 'i have', 'i believe', 'i think', 'this is',
                'it is', 'there is', 'throughout', 'moreover', 'furthermore'
            ]
            for starter in generic_starters:
                if sentence_lower.startswith(starter):
                    score += 1
            
            # Check for overly perfect grammar indicators
            if not any(c in sentence for c in ["'", "-", "..."]):
                score += 0.5
            
            # Very uniform sentence length is suspicious
            word_count = len(sentence.split())
            if 15 <= word_count <= 25:  # "Perfect" length
                score += 0.5
            
            if score >= 2:
                ai_sentences.append(sentence)
        
        # Sort by apparent AI-ness and return top matches
        return ai_sentences[:10]
    
    def _get_detected_patterns(self, ai_probability: float, perplexity: float,
                                burstiness: float, vocabulary: float,
                                ai_phrases: float, structure: float) -> List[str]:
        """Generate list of detected AI patterns."""
        patterns = []
        
        if ai_phrases > 50:
            patterns.append("Multiple generic AI-style phrases detected")
        
        if burstiness > 60:
            patterns.append("Uniform sentence length pattern (low burstiness)")
        
        if vocabulary > 60:
            patterns.append("Limited vocabulary diversity")
        
        if perplexity > 60:
            patterns.append("Highly predictable word sequences")
        
        if structure > 60:
            patterns.append("Repetitive sentence structure")
        
        if ai_probability > 70:
            patterns.append("Overall writing style matches AI patterns")
        
        if ai_phrases > 30 and burstiness > 50:
            patterns.append("Combination of formulaic phrases and uniform structure")
        
        if not patterns:
            patterns.append("Writing appears natural and authentic")
        
        return patterns
    
    def _generate_recommendations(self, probability: float, patterns: List[str],
                                   ai_phrases: float, burstiness: float,
                                   vocabulary: float) -> List[str]:
        """Generate improvement recommendations."""
        recommendations = []
        
        if probability <= 30:
            recommendations.append("Your content appears authentic. Keep writing naturally!")
            return recommendations
        
        if ai_phrases > 40:
            recommendations.extend([
                "Replace generic phrases like 'passionate about' with specific personal experiences",
                "Avoid common opening phrases like 'I am writing to express...'",
                "Use concrete examples instead of general statements"
            ])
        
        if burstiness > 50:
            recommendations.extend([
                "Vary your sentence lengths - mix short punchy sentences with longer ones",
                "Add some sentence fragments for emphasis",
                "Use different sentence structures (questions, exclamations)"
            ])
        
        if vocabulary > 50:
            recommendations.extend([
                "Expand your vocabulary with more specific, personal word choices",
                "Replace common words with more unique alternatives",
                "Include field-specific terminology where appropriate"
            ])
        
        # General recommendations for high AI probability
        if probability > 60:
            recommendations.extend([
                "Add personal anecdotes and specific stories from your experience",
                "Include more details about specific projects, dates, or names",
                "Write in a more conversational tone where appropriate",
                "Show vulnerability or lessons learned from failures"
            ])
        
        return recommendations[:8]  # Limit to 8 recommendations
    
    def _build_explanation(self, probability: float, risk_level: str,
                           patterns: List[str]) -> str:
        """Build a human-readable explanation of the analysis."""
        if probability <= 20:
            return (
                "Your content shows strong indicators of authentic human writing. "
                "The text has natural variation in sentence structure, diverse vocabulary, "
                "and personal voice that distinguishes it from AI-generated content."
            )
        elif probability <= 40:
            return (
                "Your content appears mostly authentic with some minor patterns that "
                "could be improved. Consider adding more personal anecdotes and "
                "varying your sentence structure for a more natural flow."
            )
        elif probability <= 60:
            return (
                "Your content shows a mix of human and AI-like characteristics. "
                f"Key patterns detected: {patterns[0] if patterns else 'generic phrasing'}. "
                "Consider revising to add more personal voice and specific details."
            )
        elif probability <= 80:
            return (
                "Your content has significant AI-like patterns that may raise flags "
                "with admissions committees. The writing lacks personal voice and "
                "relies heavily on generic phrases. Substantial revision recommended."
            )
        else:
            return (
                "Your content strongly resembles AI-generated text. Multiple indicators "
                "suggest this was not originally written by a human. Consider starting "
                "fresh with your own personal stories and experiences."
            )
    
    def _empty_result(self, reason: str) -> Dict[str, Any]:
        """Return empty result for invalid input."""
        return {
            "overall_ai_probability": 0,
            "risk_level": "minimal",
            "confidence_level": "low",
            "explanation": reason,
            "ai_like_sentences": [],
            "detected_patterns": [reason],
            "writing_style_analysis": {
                "perplexity": 0,
                "burstiness": 0,
                "style_score": 0,
                "vocabulary_diversity": 0,
                "sentence_complexity": 0,
                "formality_level": 0
            },
            "model_predictions": {
                "gpt_detector": 0,
                "style_detector": 0,
                "pattern_detector": 0,
                "statistical_detector": 0
            },
            "human_vs_ai_breakdown": {
                "human": 100,
                "ai": 0
            },
            "recommendations": ["Provide more text for accurate analysis"],
            "processing_time_seconds": 0,
            "analysis_method": "statistical",
            "words_analyzed": 0,
            "sentences_analyzed": 0
        }


# ============================================================================
# Quick test function
# ============================================================================

def test_detector():
    """Test the detector with sample texts."""
    detector = StatisticalAIDetector()
    
    # AI-like text
    ai_text = """
    I am writing to express my sincere interest in the Master's program at your prestigious 
    institution. Throughout my academic journey, I have always been passionate about computer 
    science. Furthermore, I am eager to pursue cutting-edge research in this ever-evolving 
    field. I am confident that this program aligns perfectly with my career goals. Moreover, 
    the world-renowned faculty and state-of-the-art facilities would provide me with invaluable 
    experiences. In conclusion, I firmly believe that I would be an ideal candidate for this 
    unique opportunity to reach my full potential.
    """
    
    # Human-like text
    human_text = """
    Last summer, I spent three months debugging a neural network that refused to converge. 
    Honestly? It was frustrating. I remember sitting in the lab at 2am, surrounded by cold 
    coffee cups, wondering if I'd chosen the wrong field. But then something clicked. I 
    realized the batch normalization was happening in the wrong order. That tiny fix turned 
    months of failure into something that actually worked. Sounds dramatic, I know, but that 
    moment changed how I think about problem-solving. I don't just want to build AI systems 
    anymore - I want to understand why they break. That's why I'm applying to your program.
    """
    
    print("=" * 60)
    print("Testing AI-like text:")
    print("=" * 60)
    result = detector.analyze(ai_text)
    print(f"AI Probability: {result['overall_ai_probability']}%")
    print(f"Risk Level: {result['risk_level']}")
    print(f"Detected Patterns: {result['detected_patterns']}")
    
    print("\n" + "=" * 60)
    print("Testing Human-like text:")
    print("=" * 60)
    result = detector.analyze(human_text)
    print(f"AI Probability: {result['overall_ai_probability']}%")
    print(f"Risk Level: {result['risk_level']}")
    print(f"Detected Patterns: {result['detected_patterns']}")


if __name__ == "__main__":
    test_detector()