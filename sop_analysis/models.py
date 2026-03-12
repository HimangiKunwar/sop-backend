from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator, FileExtensionValidator, URLValidator
from users.models import User
import os
import uuid
import json

def document_upload_path(instance, filename):
    """
    Generate upload path for documents
    Format: documents/<user_id>/<draft_id>/<uuid>_<filename>
    """
    ext = filename.split('.')[-1]
    filename = f"{uuid.uuid4()}_{filename}"
    return os.path.join('documents', str(instance.draft.user.id), str(instance.draft.id), filename)


class DocumentUpload(models.Model):
    """
    Model to store uploaded documents associated with drafts
    """
    DOCUMENT_CATEGORIES = [
        ('REFERENCE', 'Reference Document'),
        ('TEMPLATE', 'Template'),
        ('PREVIOUS_VERSION', 'Previous Version'),
        ('TRANSCRIPT', 'Transcript'),
        ('CERTIFICATE', 'Certificate'),
        ('RESUME', 'Resume/CV'),
        ('OTHER', 'Other'),
    ]
    
    # Relationships
    draft = models.ForeignKey(
        'SOPDraft',  # ✅ CHANGED FROM 'Draft' TO 'SOPDraft'
        on_delete=models.CASCADE,
        related_name='uploaded_documents'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='uploaded_documents'
    )
    
    # File information
    file = models.FileField(
        upload_to=document_upload_path,
        validators=[
            FileExtensionValidator(
                allowed_extensions=[
                    'pdf', 'doc', 'docx', 'txt', 
                    'jpg', 'jpeg', 'png', 
                    'xls', 'xlsx'
                ]
            )
        ],
        max_length=500
    )
    original_filename = models.CharField(max_length=255)
    file_size = models.BigIntegerField(help_text="File size in bytes")
    file_type = models.CharField(max_length=100)
    
    # Categorization
    category = models.CharField(
        max_length=50,
        choices=DOCUMENT_CATEGORIES,
        default='OTHER'
    )
    description = models.TextField(blank=True)
    
    # Metadata
    is_active = models.BooleanField(default=True)
    download_count = models.IntegerField(default=0)
    
    # Timestamps
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sop_analysis_documentupload'  # ✅ ADDED: Consistent with your other models
        ordering = ['-uploaded_at']
        verbose_name = 'Document Upload'
        verbose_name_plural = 'Document Uploads'
        indexes = [
            models.Index(fields=['draft', 'is_active']),
            models.Index(fields=['user', 'uploaded_at']),
        ]
    
    def __str__(self):
        return f"{self.original_filename} - {self.draft.title}"
    
    @property
    def file_size_mb(self):
        """Return file size in MB"""
        return round(self.file_size / (1024 * 1024), 2)
    
    @property
    def file_extension(self):
        """Get file extension"""
        return os.path.splitext(self.original_filename)[1].lower()
    
    def increment_download_count(self):
        """Increment download counter"""
        self.download_count += 1
        self.save(update_fields=['download_count'])
    
    def delete(self, *args, **kwargs):
        """Override delete to remove file from storage"""
        if self.file:
            if os.path.isfile(self.file.path):
                os.remove(self.file.path)
        super().delete(*args, **kwargs)


class SOPDraft(models.Model):
    """
    Model for storing SOP/PS drafts created by users
    """
    DOCUMENT_TYPE_CHOICES = [
        ('SOP', 'Statement of Purpose'),
        ('PS', 'Personal Statement'),
        ('LOR', 'Letter of Recommendation'),
        ('ESSAY', 'Application Essay'),
    ]
    
    COUNTRY_CHOICES = [
        ('US', 'United States'),
        ('UK', 'United Kingdom'),
        ('CA', 'Canada'),
        ('AU', 'Australia'),
        ('DE', 'Germany'),
        ('FR', 'France'),
        ('NL', 'Netherlands'),
        ('SG', 'Singapore'),
        ('OTHER', 'Other'),
    ]
    
    DEGREE_LEVEL_CHOICES = [
        ('UG', 'Undergraduate'),
        ('PG', 'Postgraduate'),
        ('PHD', 'PhD'),
        ('DIPLOMA', 'Diploma'),
    ]
    
    STATUS_CHOICES = [
        ('DRAFT', 'Draft'),
        ('ANALYZING', 'Analyzing'),
        ('ANALYZED', 'Analyzed'),
        ('REVISED', 'Revised'),
        ('FINAL', 'Final'),
    ]
    
    # Core Fields
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='sop_drafts'
    )
    title = models.CharField(max_length=255)
    document_type = models.CharField(
        max_length=10,
        choices=DOCUMENT_TYPE_CHOICES,
        default='SOP'
    )
    content = models.TextField(blank=True, null=True)
    document_file = models.FileField(
        upload_to='sop_documents/',
        blank=True,
        null=True
    )
    
    # Metadata
    word_count = models.IntegerField(default=0)
    target_country = models.CharField(
        max_length=10,
        choices=COUNTRY_CHOICES,
        blank=True,
        null=True
    )
    target_university = models.CharField(max_length=255, blank=True, null=True)
    target_program = models.CharField(max_length=255, blank=True, null=True)
    degree_level = models.CharField(
        max_length=10,
        choices=DEGREE_LEVEL_CHOICES,
        blank=True,
        null=True
    )
    field_of_study = models.CharField(max_length=255, blank=True, null=True)
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='DRAFT'
    )
    version_number = models.IntegerField(default=1)
    notes = models.TextField(blank=True, null=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sop_analysis_sopdraft'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at'], name='user_created_idx'),
            models.Index(fields=['status'], name='status_idx'),
        ]
        verbose_name = 'SOP Draft'
        verbose_name_plural = 'SOP Drafts'
    
    def __str__(self):
        return f"{self.title} - {self.user.username}"
    
    def calculate_word_count(self):
        """Calculate word count from content"""
        if self.content:
            self.word_count = len(self.content.split())
        return self.word_count
    
    def save(self, *args, **kwargs):
        """Override save to auto-calculate word count"""
        self.calculate_word_count()
        super().save(*args, **kwargs)
    
    def get_analysis(self):
        """Get associated analysis result"""
        try:
            return self.analysis_result
        except AnalysisResult.DoesNotExist:
            return None
        
    @property
    def document_count(self):
        '''Return count of uploaded documents'''
        return self.uploaded_documents.filter(is_active=True).count()
    
    


class AnalysisResult(models.Model):
    """
    Model for storing AI analysis results of SOP drafts
    """
    GRADE_CHOICES = [
        ('A+', 'Excellent (90-100)'),
        ('A', 'Very Good (80-89)'),
        ('B', 'Good (70-79)'),
        ('C', 'Average (60-69)'),
        ('D', 'Below Average (50-59)'),
        ('F', 'Poor (0-49)'),
    ]
    
    # Relationship
    draft = models.OneToOneField(
        SOPDraft,
        on_delete=models.CASCADE,
        related_name='analysis_result'
    )
    
    # Overall Scores (0-100)
    overall_score = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    structure_score = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    content_score = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    language_score = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    specificity_score = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    impact_score = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    
    # Discrepancy Detection
    has_discrepancy = models.BooleanField(default=False)
    discrepancy_details = models.JSONField(default=dict, blank=True, null=True)
    
    # Detailed Feedback (JSON)
    strengths = models.JSONField(default=list)
    weaknesses = models.JSONField(default=list)
    missing_elements = models.JSONField(default=list)
    suggestions = models.JSONField(default=list)
    replace_this_suggestions = models.JSONField(default=list, blank=True, null=True)
    detailed_analysis = models.JSONField(default=dict, blank=True, null=True)
    country_specific_feedback = models.JSONField(default=dict, blank=True, null=True)
    regional_analysis = models.JSONField(default=dict, blank=True, null=True)
    advanced_insights = models.JSONField(default=dict, blank=True, null=True)
    
    # Quality Scoring System
    quality_scores = models.JSONField(default=dict, blank=True, null=True)
    
    # Analysis Summary
    analysis_summary = models.TextField()
    grade = models.CharField(max_length=2, choices=GRADE_CHOICES)
    

    
    # Metadata
    analyzed_at = models.DateTimeField(auto_now_add=True)
    analysis_version = models.CharField(max_length=50, default='1.0')
    tokens_used = models.IntegerField(default=0)
    analysis_time_seconds = models.FloatField(default=0.0)
    
    class Meta:
        db_table = 'sop_analysis_analysisresult'
        ordering = ['-analyzed_at']
        verbose_name = 'Analysis Result'
        verbose_name_plural = 'Analysis Results'
    
    def __str__(self):
        return f"Analysis for {self.draft.title} - Score: {self.overall_score}"
    
    def get_grade(self):
        """Calculate letter grade from overall score"""
        score = self.overall_score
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
    
    def save(self, *args, **kwargs):
        """Override save to auto-calculate grade"""
        if not self.grade:
            self.grade = self.get_grade()
        super().save(*args, **kwargs)


class AIDetectionResult(models.Model):
    """
    AI Detection Results - Detects if content is AI-generated (like ZeroGPT)
    """
    RISK_LEVELS = [
        ('minimal', 'Minimal Risk'),
        ('low', 'Low Risk'),
        ('medium', 'Medium Risk'),
        ('high', 'High Risk'),
        ('critical', 'Critical Risk'),
    ]
    
    CONFIDENCE_LEVELS = [
        ('low', 'Low Confidence'),
        ('medium', 'Medium Confidence'),
        ('high', 'High Confidence'),
    ]
    
    # Relationship
    draft = models.OneToOneField(
        SOPDraft,
        on_delete=models.CASCADE,
        related_name='ai_detection_result'
    )
    
    # Core AI Detection Results
    overall_ai_probability = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],
        help_text="Overall AI probability percentage (0-100)"
    )
    risk_level = models.CharField(
        max_length=20,
        choices=RISK_LEVELS,
        default='minimal'
    )
    confidence_level = models.CharField(
        max_length=20,
        choices=CONFIDENCE_LEVELS,
        default='medium'
    )
    
    # Explanation
    explanation = models.TextField(
        blank=True,
        help_text="2-3 sentence explanation of the analysis"
    )
    
    # AI-like sentences detected
    ai_like_sentences = models.JSONField(
        default=list,
        help_text="List of sentences that appear AI-generated"
    )
    
    # Web Overlap (Plagiarism-related)
    web_overlap_score = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Web overlap percentage (0-100)"
    )
    web_sources = models.JSONField(
        default=list,
        help_text="List of web sources with similar content"
    )
    plagiarism_risk_level = models.CharField(
        max_length=20,
        choices=RISK_LEVELS,
        default='minimal'
    )
    
    # Detailed Analysis (JSON fields)
    sentence_analysis = models.JSONField(
        default=list,
        help_text="Sentence-by-sentence AI probability analysis"
    )
    detected_patterns = models.JSONField(
        default=list,
        help_text="AI patterns detected in the text"
    )
    writing_style_analysis = models.JSONField(
        default=dict,
        help_text="Perplexity, burstiness, and style metrics"
    )
    model_predictions = models.JSONField(
        default=dict,
        help_text="Predictions from different detection models"
    )
    human_vs_ai_breakdown = models.JSONField(
        default=dict,
        help_text="Percentage breakdown of human vs AI content"
    )
    recommendations = models.JSONField(
        default=list,
        help_text="Recommendations for improving authenticity"
    )
    
    # Processing Metadata
    processing_time_seconds = models.FloatField(
        default=0.0,
        help_text="Time taken for analysis in seconds"
    )
    is_completed = models.BooleanField(
        default=False,
        help_text="Whether the detection completed successfully"
    )
    error_message = models.TextField(
        blank=True,
        null=True,
        help_text="Error message if detection failed"
    )
    
    # Timestamps
    checked_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sop_analysis_aidetectionresult'
        ordering = ['-checked_at']
        verbose_name = 'AI Detection Result'
        verbose_name_plural = 'AI Detection Results'
        indexes = [
            models.Index(fields=['draft', 'is_completed']),
            models.Index(fields=['risk_level', 'overall_ai_probability']),
        ]
    
    def __str__(self):
        return f"AI Detection for {self.draft.title} - {self.overall_ai_probability}% AI probability"
    
    # ========================================================================
    # COMPUTED PROPERTIES - Required by Serializer
    # ========================================================================
    
    @property
    def ai_probability_percentage(self):
        """Get AI probability as formatted percentage string"""
        return f"{self.overall_ai_probability:.1f}%"
    
    @property
    def risk_level_display(self):
        """Get human-readable risk level"""
        return dict(self.RISK_LEVELS).get(self.risk_level, 'Unknown')
    
    @property
    def confidence_level_display(self):
        """Get human-readable confidence level"""
        return dict(self.CONFIDENCE_LEVELS).get(self.confidence_level, 'Unknown')
    
    @property
    def risk_color(self):
        """Get color code based on risk level"""
        colors = {
            'minimal': '#10B981',  # Green
            'low': '#3B82F6',      # Blue
            'medium': '#F59E0B',   # Amber
            'high': '#F97316',     # Orange
            'critical': '#EF4444', # Red
        }
        return colors.get(self.risk_level, '#6B7280')
    
    @property
    def classification(self):
        """Get classification based on AI probability"""
        if self.overall_ai_probability >= 70:
            return "AI-generated"
        elif self.overall_ai_probability <= 30:
            return "Human-written"
        else:
            return "Mixed/Uncertain"
    
    @property
    def human_percentage(self):
        """Get human-written percentage"""
        return 100 - self.overall_ai_probability
    
    @property
    def combined_risk_level(self):
        """Get combined risk level considering both AI and plagiarism"""
        risk_levels = {'minimal': 1, 'low': 2, 'medium': 3, 'high': 4, 'critical': 5}
        
        ai_risk = risk_levels.get(self.risk_level, 3)
        plagiarism_risk = risk_levels.get(self.plagiarism_risk_level, 1)
        
        combined_risk = max(ai_risk, plagiarism_risk)
        
        for level, value in risk_levels.items():
            if value == combined_risk:
                return level
        return 'medium'


class FeedbackCategory(models.Model):
    """
    Model for storing detailed feedback by category
    """
    CATEGORY_CHOICES = [
        ('STRUCTURE', 'Structure & Organization'),
        ('CONTENT', 'Content Quality'),
        ('LANGUAGE', 'Language & Grammar'),
        ('SPECIFICITY', 'Specificity & Details'),
        ('IMPACT', 'Impact & Persuasiveness'),
    ]
    
    PRIORITY_CHOICES = [
        ('HIGH', 'High Priority'),
        ('MEDIUM', 'Medium Priority'),
        ('LOW', 'Low Priority'),
    ]
    
    # Relationship
    analysis = models.ForeignKey(
        AnalysisResult,
        on_delete=models.CASCADE,
        related_name='feedback_categories'
    )
    
    # Category Info
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    score = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    feedback_text = models.TextField()
    suggestions = models.JSONField(default=list)
    priority = models.CharField(
        max_length=10,
        choices=PRIORITY_CHOICES,
        default='MEDIUM'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'sop_analysis_feedbackcategory'
        ordering = ['-priority', 'category']
        verbose_name = 'Feedback Category'
        verbose_name_plural = 'Feedback Categories'
    
    def __str__(self):
        return f"{self.get_category_display()} - {self.analysis.draft.title}"
    
# ============================================================================
# PHRASES LIBRARY MODELS
# ============================================================================

class PhraseCategory(models.Model):
    """
    Categories for organizing phrases
    """
    CATEGORY_TYPES = [
        ('INTRODUCTION', 'Introduction & Opening'),
        ('ACADEMIC', 'Academic Background'),
        ('EXPERIENCE', 'Work Experience'),
        ('RESEARCH', 'Research Experience'),
        ('GOALS', 'Goals & Aspirations'),
        ('MOTIVATION', 'Motivation & Interest'),
        ('SKILLS', 'Skills & Competencies'),
        ('ACHIEVEMENTS', 'Achievements & Awards'),
        ('CONCLUSION', 'Conclusion & Closing'),
        ('TRANSITION', 'Transition Phrases'),
        ('COUNTRY_SPECIFIC', 'Country-Specific'),
        ('OTHER', 'Other'),
    ]
    
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    category_type = models.CharField(
        max_length=20,
        choices=CATEGORY_TYPES,
        default='OTHER'
    )
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True)  # Icon name for frontend
    display_order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sop_analysis_phrasecategory'
        ordering = ['display_order', 'name']
        verbose_name = 'Phrase Category'
        verbose_name_plural = 'Phrase Categories'
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class PhrasesLibrary(models.Model):
    """
    Library of useful phrases for SOPs
    """
    QUALITY_LEVELS = [
        ('BEGINNER', 'Beginner'),
        ('INTERMEDIATE', 'Intermediate'),
        ('ADVANCED', 'Advanced'),
        ('EXPERT', 'Expert'),
    ]
    
    DOCUMENT_TYPES = [
        ('SOP', 'Statement of Purpose'),
        ('PS', 'Personal Statement'),
        ('LOR', 'Letter of Recommendation'),
        ('ESSAY', 'Application Essay'),
        ('ALL', 'All Documents'),
    ]
    
    TARGET_COUNTRIES = [
        ('US', 'United States'),
        ('UK', 'United Kingdom'),
        ('CA', 'Canada'),
        ('AU', 'Australia'),
        ('DE', 'Germany'),
        ('FR', 'France'),
        ('NL', 'Netherlands'),
        ('SG', 'Singapore'),
        ('ALL', 'All Countries'),
    ]
    
    # Core Fields
    title = models.CharField(max_length=255)
    phrase_text = models.TextField(help_text="The actual phrase or template")
    
    # Categorization
    category = models.ForeignKey(
        PhraseCategory,
        on_delete=models.CASCADE,
        related_name='phrases'
    )
    tags = models.JSONField(
        default=list,
        blank=True,
        help_text="List of tags for better searchability"
    )
    
    # Context & Usage
    context = models.TextField(
        help_text="When and how to use this phrase",
        blank=True
    )
    example_usage = models.TextField(
        blank=True,
        help_text="Example of phrase in context"
    )
    quality_level = models.CharField(
        max_length=15,
        choices=QUALITY_LEVELS,
        default='INTERMEDIATE'
    )
    
    # Applicability
    document_type = models.CharField(
        max_length=10,
        choices=DOCUMENT_TYPES,
        default='ALL'
    )
    target_country = models.CharField(
        max_length=10,
        choices=TARGET_COUNTRIES,
        default='ALL',
        help_text="Specific country this phrase is best suited for"
    )
    
    # Variations
    formal_variation = models.TextField(
        blank=True,
        help_text="More formal version of the phrase"
    )
    casual_variation = models.TextField(
        blank=True,
        help_text="More casual version of the phrase"
    )
    
    # Engagement Metrics
    views_count = models.IntegerField(default=0)
    usage_count = models.IntegerField(
        default=0,
        help_text="How many times users have used this phrase"
    )
    favorites_count = models.IntegerField(default=0)
    rating = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(5.0)]
    )
    rating_count = models.IntegerField(default=0)
    
    # Status
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_verified = models.BooleanField(
        default=False,
        help_text="Verified by experts"
    )
    
    # Relationships
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_phrases'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sop_analysis_phraseslibrary'
        ordering = ['-is_featured', '-rating', '-usage_count', '-created_at']
        verbose_name = 'Phrases Library'
        verbose_name_plural = 'Phrases Library'
        indexes = [
            models.Index(fields=['category', 'is_active']),
            models.Index(fields=['document_type', 'target_country']),
            models.Index(fields=['-rating', '-usage_count']),
            models.Index(fields=['is_featured', 'is_active']),
        ]
    
    def __str__(self):
        return self.title
    
    def increment_views(self):
        """Increment view counter"""
        self.views_count += 1
        self.save(update_fields=['views_count'])
    
    def increment_usage(self):
        """Increment usage counter"""
        self.usage_count += 1
        self.save(update_fields=['usage_count'])
    
    def add_rating(self, rating_value):
        """Add a new rating and recalculate average"""
        total_rating = (self.rating * self.rating_count) + rating_value
        self.rating_count += 1
        self.rating = total_rating / self.rating_count
        self.save(update_fields=['rating', 'rating_count'])
    
    @property
    def average_rating(self):
        """Get average rating rounded to 1 decimal"""
        return round(self.rating, 1)


class UserPhraseInteraction(models.Model):
    """
    Track user interactions with phrases (favorites, usage, ratings)
    """
    INTERACTION_TYPES = [
        ('VIEW', 'Viewed'),
        ('USE', 'Used'),
        ('FAVORITE', 'Favorited'),
        ('RATE', 'Rated'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='phrase_interactions'
    )
    phrase = models.ForeignKey(
        PhrasesLibrary,
        on_delete=models.CASCADE,
        related_name='user_interactions'
    )
    interaction_type = models.CharField(
        max_length=10,
        choices=INTERACTION_TYPES
    )
    rating = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    is_favorited = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sop_analysis_userphraseinteraction'
        ordering = ['-created_at']
        unique_together = [['user', 'phrase', 'interaction_type']]
        verbose_name = 'User Phrase Interaction'
        verbose_name_plural = 'User Phrase Interactions'
        indexes = [
            models.Index(fields=['user', 'is_favorited']),
            models.Index(fields=['phrase', 'interaction_type']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.phrase.title} - {self.interaction_type}"


# ============================================================================
# RESOURCE LIBRARY MODELS
# ============================================================================

class ResourceCategory(models.Model):
    """
    Categories for organizing resources
    """
    CATEGORY_TYPES = [
        ('WRITING', 'Writing Tips & Guides'),
        ('UNIVERSITY', 'University Information'),
        ('APPLICATION', 'Application Process'),
        ('TEMPLATES', 'Templates & Examples'),
        ('COUNTRY', 'Country-Specific Info'),
        ('FIELD', 'Field of Study Resources'),
        ('CAREER', 'Career Guidance'),
        ('INTERVIEW', 'Interview Preparation'),
        ('FUNDING', 'Funding & Scholarships'),
        ('OTHER', 'Other'),
    ]
    
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    category_type = models.CharField(
        max_length=20,
        choices=CATEGORY_TYPES,
        default='OTHER'
    )
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True)
    color = models.CharField(max_length=7, default='#667eea')  # Hex color
    display_order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sop_analysis_resourcecategory'
        ordering = ['display_order', 'name']
        verbose_name = 'Resource Category'
        verbose_name_plural = 'Resource Categories'
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


def resource_file_path(instance, filename):
    """Generate upload path for resource files"""
    ext = filename.split('.')[-1]
    filename = f"{uuid.uuid4()}_{filename}"
    return os.path.join('resources', str(instance.category.slug), filename)


class ResourceLibrary(models.Model):
    """
    Library of helpful resources for application process
    """
    RESOURCE_TYPES = [
        ('ARTICLE', 'Article'),
        ('VIDEO', 'Video'),
        ('PDF', 'PDF Document'),
        ('TEMPLATE', 'Template'),
        ('GUIDE', 'Guide'),
        ('CHECKLIST', 'Checklist'),
        ('TOOL', 'Tool/Website'),
        ('COURSE', 'Online Course'),
        ('WEBINAR', 'Webinar'),
        ('PODCAST', 'Podcast'),
        ('OTHER', 'Other'),
    ]
    
    DIFFICULTY_LEVELS = [
        ('BEGINNER', 'Beginner'),
        ('INTERMEDIATE', 'Intermediate'),
        ('ADVANCED', 'Advanced'),
        ('ALL', 'All Levels'),
    ]
    
    TARGET_AUDIENCES = [
        ('UG', 'Undergraduate'),
        ('PG', 'Postgraduate'),
        ('PHD', 'PhD'),
        ('ALL', 'All Levels'),
    ]
    
    # Core Fields
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    description = models.TextField()
    short_description = models.CharField(
        max_length=500,
        blank=True,
        help_text="Brief summary for cards"
    )
    
    # Resource Type & Access
    resource_type = models.CharField(
        max_length=15,
        choices=RESOURCE_TYPES,
        default='ARTICLE'
    )
    external_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        validators=[URLValidator()],
        help_text="External link to resource"
    )
    file = models.FileField(
        upload_to=resource_file_path,
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=['pdf', 'doc', 'docx', 'ppt', 'pptx', 'zip']
            )
        ]
    )
    
    # Categorization
    category = models.ForeignKey(
        ResourceCategory,
        on_delete=models.CASCADE,
        related_name='resources'
    )
    tags = models.JSONField(
        default=list,
        blank=True,
        help_text="List of tags"
    )
    
    # Target Audience
    difficulty_level = models.CharField(
        max_length=15,
        choices=DIFFICULTY_LEVELS,
        default='ALL'
    )
    target_audience = models.CharField(
        max_length=10,
        choices=TARGET_AUDIENCES,
        default='ALL'
    )
    target_countries = models.JSONField(
        default=list,
        blank=True,
        help_text="List of country codes this resource is relevant for"
    )
    
    # Content Details
    author = models.CharField(max_length=255, blank=True)
    source = models.CharField(
        max_length=255,
        blank=True,
        help_text="Source website or organization"
    )
    duration = models.CharField(
        max_length=50,
        blank=True,
        help_text="Duration for videos/courses (e.g., '10 min', '2 hours')"
    )
    
    # Thumbnail
    thumbnail_url = models.URLField(max_length=500, blank=True)
    thumbnail_file = models.ImageField(
        upload_to='resource_thumbnails/',
        blank=True,
        null=True
    )
    
    # Engagement Metrics
    views_count = models.IntegerField(default=0)
    downloads_count = models.IntegerField(default=0)
    favorites_count = models.IntegerField(default=0)
    rating = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(5.0)]
    )
    rating_count = models.IntegerField(default=0)
    
    # Status & Features
    is_featured = models.BooleanField(default=False)
    is_premium = models.BooleanField(
        default=False,
        help_text="Premium content for subscribers"
    )
    is_active = models.BooleanField(default=True)
    is_verified = models.BooleanField(
        default=False,
        help_text="Verified by experts"
    )
    
    # Relationships
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_resources'
    )
    
    # Timestamps
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sop_analysis_resourcelibrary'
        ordering = ['-is_featured', '-rating', '-views_count', '-created_at']
        verbose_name = 'Resource Library'
        verbose_name_plural = 'Resource Library'
        indexes = [
            models.Index(fields=['category', 'is_active']),
            models.Index(fields=['resource_type', 'difficulty_level']),
            models.Index(fields=['-rating', '-views_count']),
            models.Index(fields=['is_featured', 'is_active']),
            models.Index(fields=['slug']),
        ]
    
    def __str__(self):
        return self.title
    
    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            base_slug = slugify(self.title)
            slug = base_slug
            counter = 1
            while ResourceLibrary.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        
        if not self.short_description and self.description:
            self.short_description = self.description[:497] + '...' if len(self.description) > 500 else self.description
        
        super().save(*args, **kwargs)
    
    def increment_views(self):
        """Increment view counter"""
        self.views_count += 1
        self.save(update_fields=['views_count'])
    
    def increment_downloads(self):
        """Increment download counter"""
        self.downloads_count += 1
        self.save(update_fields=['downloads_count'])
    
    def add_rating(self, rating_value):
        """Add a new rating and recalculate average"""
        total_rating = (self.rating * self.rating_count) + rating_value
        self.rating_count += 1
        self.rating = total_rating / self.rating_count
        self.save(update_fields=['rating', 'rating_count'])
    
    @property
    def average_rating(self):
        """Get average rating rounded to 1 decimal"""
        return round(self.rating, 1)
    
    @property
    def file_size_mb(self):
        """Get file size in MB"""
        if self.file:
            return round(self.file.size / (1024 * 1024), 2)
        return None


class UserResourceInteraction(models.Model):
    """
    Track user interactions with resources
    """
    INTERACTION_TYPES = [
        ('VIEW', 'Viewed'),
        ('DOWNLOAD', 'Downloaded'),
        ('FAVORITE', 'Favorited'),
        ('RATE', 'Rated'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='resource_interactions'
    )
    resource = models.ForeignKey(
        ResourceLibrary,
        on_delete=models.CASCADE,
        related_name='user_interactions'
    )
    interaction_type = models.CharField(
        max_length=10,
        choices=INTERACTION_TYPES
    )
    rating = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    is_favorited = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sop_analysis_userresourceinteraction'
        ordering = ['-created_at']
        unique_together = [['user', 'resource', 'interaction_type']]
        verbose_name = 'User Resource Interaction'
        verbose_name_plural = 'User Resource Interactions'
        indexes = [
            models.Index(fields=['user', 'is_favorited']),
            models.Index(fields=['resource', 'interaction_type']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.resource.title} - {self.interaction_type}"


class PlagiarismResult(models.Model):
    """
    Model for storing enhanced plagiarism detection results
    """
    RISK_LEVELS = [
        ('minimal', 'Minimal Risk'),
        ('low', 'Low Risk'),
        ('medium', 'Medium Risk'),
        ('high', 'High Risk'),
        ('critical', 'Critical Risk'),
        ('unknown', 'Unknown'),
    ]
    
    CONFIDENCE_LEVELS = [
        ('low', 'Low Confidence'),
        ('medium', 'Medium Confidence'),
        ('high', 'High Confidence'),
    ]
    
    # Relationship
    draft = models.OneToOneField(
        SOPDraft,
        on_delete=models.CASCADE,
        related_name='plagiarism_result'
    )
    
    # Overall Results
    overall_similarity = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],
        help_text="Overall similarity percentage"
    )
    total_matches = models.IntegerField(
        default=0,
        help_text="Total number of matches found"
    )
    risk_level = models.CharField(
        max_length=10,
        choices=RISK_LEVELS,
        default='minimal'
    )
    confidence_level = models.CharField(
        max_length=10,
        choices=CONFIDENCE_LEVELS,
        default='medium'
    )
    
    # Enhanced Detection Results (JSON)
    sources_found = models.JSONField(
        default=list,
        help_text="List of sources with similarity matches from all engines"
    )
    highlighted_sections = models.JSONField(
        default=list,
        help_text="Sections of text to highlight as potential matches"
    )
    detection_engines = models.JSONField(
        default=dict,
        help_text="Results from multiple detection engines (Google, Bing, Academic, etc.)"
    )
    web_scan_results = models.JSONField(
        default=dict,
        help_text="Results from comprehensive web scanning"
    )
    academic_scan_results = models.JSONField(
        default=dict,
        help_text="Results from academic database scanning"
    )
    semantic_analysis = models.JSONField(
        default=dict,
        help_text="Semantic similarity analysis results"
    )
    recommendations = models.JSONField(
        default=list,
        help_text="Enhanced recommendations for improving originality"
    )
    
    # Enhanced Statistics
    statistics = models.JSONField(
        default=dict,
        help_text="Comprehensive processing statistics and metadata"
    )
    
    # Processing Info
    processing_time_seconds = models.FloatField(
        default=0.0,
        help_text="Time taken to complete plagiarism check"
    )
    pages_scanned = models.BigIntegerField(
        default=0,
        help_text="Number of web pages scanned across all engines"
    )
    databases_checked = models.IntegerField(
        default=0,
        help_text="Number of academic databases checked"
    )
    engines_used = models.IntegerField(
        default=0,
        help_text="Number of detection engines used"
    )
    domains_scanned = models.IntegerField(
        default=0,
        help_text="Number of different domains scanned"
    )
    
    # Status
    is_completed = models.BooleanField(
        default=False,
        help_text="Whether the plagiarism check completed successfully"
    )
    error_message = models.TextField(
        blank=True,
        null=True,
        help_text="Error message if check failed"
    )
    
    # Timestamps
    checked_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sop_analysis_plagiarismresult'
        ordering = ['-checked_at']
        verbose_name = 'Plagiarism Result'
        verbose_name_plural = 'Plagiarism Results'
        indexes = [
            models.Index(fields=['draft', 'is_completed']),
            models.Index(fields=['risk_level', 'overall_similarity']),
        ]
    
    def __str__(self):
        return f"Plagiarism check for {self.draft.title} - {self.overall_similarity}% similarity"
    
    @property
    def similarity_percentage(self):
        """Get similarity as formatted percentage"""
        return f"{self.overall_similarity:.1f}%"
    
    @property
    def risk_color(self):
        """Get color code for risk level"""
        colors = {
            'minimal': '#10B981',  # Green
            'low': '#F59E0B',      # Yellow
            'medium': '#F97316',   # Orange
            'high': '#EF4444',     # Red
            'unknown': '#6B7280'   # Gray
        }
        return colors.get(self.risk_level, '#6B7280')
    
    @property
    def sources_count(self):
        """Get count of sources found"""
        return len(self.sources_found) if self.sources_found else 0
    
    @property
    def highlighted_sections_count(self):
        """Get count of highlighted sections"""
        return len(self.highlighted_sections) if self.highlighted_sections else 0
    
    @property
    def engines_summary(self):
        """Get summary of detection engines used"""
        if not self.detection_engines:
            return "No engines used"
        
        engine_names = list(self.detection_engines.keys())
        if len(engine_names) <= 2:
            return ", ".join(engine_names)
        else:
            return f"{', '.join(engine_names[:2])} and {len(engine_names) - 2} more"
    
    @property
    def comprehensive_score(self):
        """Calculate comprehensive detection score based on multiple factors"""
        base_score = self.overall_similarity
        
        # Boost score based on number of engines that found matches
        engine_boost = min(len(self.detection_engines) * 5, 20)
        
        # Boost score based on number of sources
        source_boost = min(self.sources_count * 2, 15)
        
        return min(100, base_score + engine_boost + source_boost)


class AIDetectionResult(models.Model):
    """
    Model for storing AI detection results
    """
    RISK_LEVELS = [
        ('minimal', 'Minimal Risk'),
        ('low', 'Low Risk'),
        ('medium', 'Medium Risk'),
        ('high', 'High Risk'),
        ('critical', 'Critical Risk'),
    ]
    
    CONFIDENCE_LEVELS = [
        ('low', 'Low Confidence'),
        ('medium', 'Medium Confidence'),
        ('high', 'High Confidence'),
    ]
    
    # Relationship
    draft = models.OneToOneField(
        SOPDraft,
        on_delete=models.CASCADE,
        related_name='ai_detection_result'
    )
    
    # Overall Results
    overall_ai_probability = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],
        help_text="Overall AI probability percentage"
    )
    risk_level = models.CharField(
        max_length=10,
        choices=RISK_LEVELS,
        default='minimal'
    )
    confidence_level = models.CharField(
        max_length=10,
        choices=CONFIDENCE_LEVELS,
        default='medium'
    )
    
    # Enhanced Analysis Results
    explanation = models.TextField(
        blank=True,
        help_text="2-3 sentence explanation of the analysis"
    )
    ai_like_sentences = models.JSONField(
        default=list,
        help_text="List of sentences that appear AI-generated"
    )
    
    # Web Plagiarism Results
    web_overlap_score = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Web overlap percentage (0-100)"
    )
    web_sources = models.JSONField(
        default=list,
        help_text="List of web sources with similar content"
    )
    plagiarism_risk_level = models.CharField(
        max_length=20,
        choices=RISK_LEVELS,
        default='minimal'
    )
    
    # Detailed Analysis (JSON)
    sentence_analysis = models.JSONField(
        default=list,
        help_text="Sentence-by-sentence AI probability analysis (disabled to prevent debug output)"
    )
    detected_patterns = models.JSONField(
        default=list,
        help_text="AI patterns detected in the text"
    )
    writing_style_analysis = models.JSONField(
        default=dict,
        help_text="Perplexity, burstiness, and other style metrics"
    )
    model_predictions = models.JSONField(
        default=dict,
        help_text="Predictions for specific AI models (GPT, Claude, etc.)"
    )
    human_vs_ai_breakdown = models.JSONField(
        default=dict,
        help_text="Percentage breakdown of human vs AI content"
    )
    recommendations = models.JSONField(
        default=list,
        help_text="Recommendations for improving authenticity"
    )
    
    # Processing Info
    processing_time_seconds = models.FloatField(
        default=0.0,
        help_text="Time taken to complete AI detection"
    )
    
    # Status
    is_completed = models.BooleanField(
        default=False,
        help_text="Whether the AI detection completed successfully"
    )
    error_message = models.TextField(
        blank=True,
        null=True,
        help_text="Error message if check failed"
    )
    
    # Timestamps
    checked_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sop_analysis_aidetectionresult'
        ordering = ['-checked_at']
        verbose_name = 'AI Detection Result'
        verbose_name_plural = 'AI Detection Results'
        indexes = [
            models.Index(fields=['draft', 'is_completed']),
            models.Index(fields=['risk_level', 'overall_ai_probability']),
        ]
    
    def __str__(self):
        return f"AI detection for {self.draft.title} - {self.overall_ai_probability}% AI probability"
    
    @property
    def ai_probability_percentage(self):
        """Get AI probability as formatted percentage"""
        return f"{self.overall_ai_probability:.1f}%"
    
    @property
    def risk_color(self):
        """Get color code for risk level"""
        colors = {
            'minimal': '#10B981',  # Green
            'low': '#3B82F6',      # Blue
            'medium': '#F59E0B',   # Yellow
            'high': '#F97316',     # Orange
            'critical': '#EF4444', # Red
        }
        return colors.get(self.risk_level, '#6B7280')
    
    @property
    def risk_level_display(self):
        """Get display name for risk level"""
        return dict(self.RISK_LEVELS).get(self.risk_level, 'Unknown')
    
    @property
    def confidence_level_display(self):
        """Get display name for confidence level"""
        return dict(self.CONFIDENCE_LEVELS).get(self.confidence_level, 'Unknown')
    
    @property
    def classification(self):
        """Get classification based on AI probability"""
        if self.overall_ai_probability >= 70:
            return "AI-generated"
        elif self.overall_ai_probability <= 30:
            return "Human-written"
        else:
            return "Uncertain"
    
    @property
    def combined_risk_level(self):
        """Get combined risk level considering both AI and plagiarism"""
        risk_levels = {'minimal': 1, 'low': 2, 'medium': 3, 'high': 4, 'critical': 5}
        
        ai_risk = risk_levels.get(self.risk_level, 3)
        plagiarism_risk = risk_levels.get(self.plagiarism_risk_level, 1)
        
        combined_risk = max(ai_risk, plagiarism_risk)
        
        for level, value in risk_levels.items():
            if value == combined_risk:
                return level
        return 'medium'


class BenchmarkComparison(models.Model):
    """
    Model for storing benchmark comparison results
    """
    PERFORMANCE_LEVELS = [
        ('excellent', 'Excellent (Top 10%)'),
        ('good', 'Good (Top 25%)'),
        ('average', 'Average (Top 50%)'),
        ('below_average', 'Below Average (Bottom 50%)'),
        ('poor', 'Poor (Bottom 25%)'),
    ]
    
    # Relationship
    draft = models.OneToOneField(
        SOPDraft,
        on_delete=models.CASCADE,
        related_name='benchmark_comparison'
    )
    
    # Overall Benchmark Results
    overall_percentile = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],
        help_text="Overall percentile ranking (0-100)"
    )
    performance_level = models.CharField(
        max_length=20,
        choices=PERFORMANCE_LEVELS,
        default='average'
    )
    
    # Category-wise Benchmarks
    structure_percentile = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)]
    )
    content_percentile = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)]
    )
    language_percentile = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)]
    )
    specificity_percentile = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)]
    )
    impact_percentile = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)]
    )
    
    # Comparison Data (JSON)
    successful_sops_data = models.JSONField(
        default=dict,
        help_text="Data about successful SOPs for comparison"
    )
    peer_comparison = models.JSONField(
        default=dict,
        help_text="Comparison with peer drafts"
    )
    improvement_suggestions = models.JSONField(
        default=list,
        help_text="Specific suggestions based on benchmark analysis"
    )
    strengths_vs_benchmarks = models.JSONField(
        default=list,
        help_text="Areas where draft performs well vs benchmarks"
    )
    gaps_vs_benchmarks = models.JSONField(
        default=list,
        help_text="Areas where draft falls short vs benchmarks"
    )
    
    # Benchmark Statistics
    total_samples_compared = models.IntegerField(
        default=0,
        help_text="Number of successful SOPs used for comparison"
    )
    similar_profile_samples = models.IntegerField(
        default=0,
        help_text="Number of similar profile SOPs in comparison"
    )
    target_university_samples = models.IntegerField(
        default=0,
        help_text="Number of SOPs for same target university"
    )
    target_program_samples = models.IntegerField(
        default=0,
        help_text="Number of SOPs for same target program"
    )
    
    # Processing Info
    processing_time_seconds = models.FloatField(
        default=0.0,
        help_text="Time taken to complete benchmark comparison"
    )
    
    # Status
    is_completed = models.BooleanField(
        default=False,
        help_text="Whether the benchmark comparison completed successfully"
    )
    error_message = models.TextField(
        blank=True,
        null=True,
        help_text="Error message if comparison failed"
    )
    
    # Timestamps
    compared_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sop_analysis_benchmarkcomparison'
        ordering = ['-compared_at']
        verbose_name = 'Benchmark Comparison'
        verbose_name_plural = 'Benchmark Comparisons'
        indexes = [
            models.Index(fields=['draft', 'is_completed']),
            models.Index(fields=['performance_level', 'overall_percentile']),
        ]
    
    def __str__(self):
        return f"Benchmark comparison for {self.draft.title} - {self.overall_percentile}th percentile"
    
    @property
    def percentile_display(self):
        """Get formatted percentile display"""
        return f"{self.overall_percentile:.1f}th percentile"
    
    @property
    def performance_color(self):
        """Get color code for performance level"""
        colors = {
            'excellent': '#10B981',    # Green
            'good': '#3B82F6',         # Blue
            'average': '#F59E0B',      # Yellow
            'below_average': '#F97316', # Orange
            'poor': '#EF4444',         # Red
        }
        return colors.get(self.performance_level, '#6B7280')
    
    @property
    def performance_level_display(self):
        """Get display name for performance level"""
        return dict(self.PERFORMANCE_LEVELS).get(self.performance_level, 'Unknown')
    
    @property
    def category_percentiles(self):
        """Get all category percentiles as dict"""
        return {
            'structure': self.structure_percentile,
            'content': self.content_percentile,
            'language': self.language_percentile,
            'specificity': self.specificity_percentile,
            'impact': self.impact_percentile,
        }

