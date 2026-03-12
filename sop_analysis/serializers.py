from rest_framework import serializers
from .models import SOPDraft, AnalysisResult, FeedbackCategory, DocumentUpload, PhraseCategory, PhrasesLibrary, UserPhraseInteraction, ResourceCategory, ResourceLibrary, UserResourceInteraction, PlagiarismResult, AIDetectionResult, BenchmarkComparison
from users.serializers import UserProfileSerializer
from django.core.exceptions import ValidationError
from django.conf import settings


class DocumentUploadSerializer(serializers.ModelSerializer):
    """
    Serializer for document uploads
    """
    file_size_mb = serializers.ReadOnlyField()
    file_extension = serializers.ReadOnlyField()
    file_url = serializers.SerializerMethodField()
    uploaded_by = serializers.SerializerMethodField()
    draft_title = serializers.CharField(source='draft.title', read_only=True)
    
    class Meta:
        model = DocumentUpload
        fields = [
            'id',
            'draft',
            'draft_title',
            'file',
            'file_url',
            'original_filename',
            'file_size',
            'file_size_mb',
            'file_type',
            'file_extension',
            'category',
            'description',
            'is_active',
            'download_count',
            'uploaded_by',
            'uploaded_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'file_size',
            'file_type',
            'original_filename',
            'download_count',
            'uploaded_at',
            'updated_at',
        ]
    
    def get_file_url(self, obj):
        """Get full URL for the file"""
        request = self.context.get('request')
        if obj.file and hasattr(obj.file, 'url'):
            if request:
                return request.build_absolute_uri(obj.file.url)
            return obj.file.url
        return None
    
    def get_uploaded_by(self, obj):
        """Get uploader information"""
        return {
            'id': obj.user.id,
            'email': obj.user.email,
            'name': f"{obj.user.first_name} {obj.user.last_name}".strip() or obj.user.username,
        }
    
    def validate_file(self, value):
        """Validate uploaded file"""
        # Check file size (max 10MB)
        max_size = getattr(settings, 'MAX_UPLOAD_SIZE', 10 * 1024 * 1024)
        if value.size > max_size:
            raise serializers.ValidationError(
                f"File size cannot exceed {max_size / (1024 * 1024)}MB"
            )
        
        # Check file extension
        allowed_extensions = [
            'pdf', 'doc', 'docx', 'txt',
            'jpg', 'jpeg', 'png',
            'xls', 'xlsx'
        ]
        ext = value.name.split('.')[-1].lower()
        if ext not in allowed_extensions:
            raise serializers.ValidationError(
                f"File type .{ext} is not allowed. Allowed types: {', '.join(allowed_extensions)}"
            )
        
        return value
    
    def validate_draft(self, value):
        """Validate that the draft belongs to the user"""
        request = self.context.get('request')
        if request and value.user != request.user:
            raise serializers.ValidationError(
                "You don't have permission to upload documents to this draft"
            )
        return value
    
    def create(self, validated_data):
        """Create document upload with file metadata"""
        file = validated_data.get('file')
        validated_data['original_filename'] = file.name
        validated_data['file_size'] = file.size
        validated_data['file_type'] = file.content_type
        validated_data['user'] = self.context['request'].user
        
        return super().create(validated_data)


class DocumentUploadListSerializer(serializers.ModelSerializer):
    """
    Simplified serializer for listing documents
    """
    file_size_mb = serializers.ReadOnlyField()
    file_extension = serializers.ReadOnlyField()
    draft_title = serializers.CharField(source='draft.title', read_only=True)
    
    class Meta:
        model = DocumentUpload
        fields = [
            'id',
            'draft',
            'draft_title',
            'original_filename',
            'file_size_mb',
            'file_extension',
            'category',
            'download_count',
            'uploaded_at',
        ]


class SOPDraftWithDocumentsSerializer(serializers.ModelSerializer):
    """
    SOPDraft serializer with uploaded documents
    """
    uploaded_documents = DocumentUploadListSerializer(many=True, read_only=True)
    document_count = serializers.SerializerMethodField()
    
    class Meta:
        model = SOPDraft
        fields = [
            'id',
            'title',
            'document_type',
            'status',
            'word_count',
            'target_university',
            'target_program',
            'document_count',
            'uploaded_documents',
            'created_at',
            'updated_at',
        ]
    
    def get_document_count(self, obj):
        """Get count of active uploaded documents"""
        return obj.uploaded_documents.filter(is_active=True).count()


class FeedbackCategorySerializer(serializers.ModelSerializer):
    """Serializer for Feedback Category"""
    
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    
    class Meta:
        model = FeedbackCategory
        fields = [
            'id',
            'category',
            'category_display',
            'score',
            'feedback_text',
            'suggestions',
            'priority',
            'priority_display',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class PlagiarismResultSerializer(serializers.ModelSerializer):
    """
    Serializer for Plagiarism Detection Results
    """
    
    draft_title = serializers.CharField(source='draft.title', read_only=True)
    risk_level_display = serializers.CharField(source='get_risk_level_display', read_only=True)
    confidence_level_display = serializers.CharField(source='get_confidence_level_display', read_only=True)
    similarity_percentage = serializers.ReadOnlyField()
    risk_color = serializers.ReadOnlyField()
    sources_count = serializers.ReadOnlyField()
    highlighted_sections_count = serializers.ReadOnlyField()
    
    class Meta:
        model = PlagiarismResult
        fields = [
            'id',
            'draft',
            'draft_title',
            'overall_similarity',
            'similarity_percentage',
            'total_matches',
            'risk_level',
            'risk_level_display',
            'risk_color',
            'confidence_level',
            'confidence_level_display',
            'sources_found',
            'sources_count',
            'highlighted_sections',
            'highlighted_sections_count',
            'detection_engines',
            'recommendations',
            'statistics',
            'processing_time_seconds',
            'pages_scanned',
            'databases_checked',
            'is_completed',
            'error_message',
            'checked_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'draft',
            'overall_similarity',
            'total_matches',
            'risk_level',
            'confidence_level',
            'sources_found',
            'highlighted_sections',
            'detection_engines',
            'recommendations',
            'statistics',
            'processing_time_seconds',
            'pages_scanned',
            'databases_checked',
            'is_completed',
            'error_message',
            'checked_at',
            'updated_at',
        ]


class AnalysisResultSerializer(serializers.ModelSerializer):
    """Serializer for Analysis Result"""
    
    grade_display = serializers.CharField(source='get_grade_display', read_only=True)
    feedback_categories = FeedbackCategorySerializer(many=True, read_only=True)
    draft_title = serializers.CharField(source='draft.title', read_only=True)
    
    class Meta:
        model = AnalysisResult
        fields = [
            'id',
            'draft',
            'draft_title',
            'overall_score',
            'grade',
            'grade_display',
            'structure_score',
            'content_score',
            'language_score',
            'specificity_score',
            'impact_score',
            'has_discrepancy',
            'discrepancy_details',
            'strengths',
            'weaknesses',
            'missing_elements',
            'suggestions',
            'replace_this_suggestions',
            'detailed_analysis',
            'country_specific_feedback',
            'regional_analysis',
            'quality_scores',
            'advanced_insights',
            'feedback_categories',
            'analysis_summary',
            'analyzed_at',
            'analysis_version',
            'tokens_used',
            'analysis_time_seconds',
        ]
        read_only_fields = [
            'id',
            'draft',
            'grade',
            'analyzed_at',
            'tokens_used',
            'analysis_time_seconds',
        ]


class SOPDraftListSerializer(serializers.ModelSerializer):
    """Serializer for SOP Draft list view (minimal data)"""
    
    document_type_display = serializers.CharField(source='get_document_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    country_display = serializers.CharField(source='get_target_country_display', read_only=True)
    has_analysis = serializers.SerializerMethodField()
    has_plagiarism_check = serializers.SerializerMethodField()
    has_ai_detection_check = serializers.SerializerMethodField()
    analysis_score = serializers.SerializerMethodField()
    discrepancy_details = serializers.SerializerMethodField()
    
    class Meta:
        model = SOPDraft
        fields = [
            'id',
            'title',
            'document_type',
            'document_type_display',
            'status',
            'status_display',
            'word_count',
            'target_country',
            'country_display',
            'target_university',
            'target_program',
            'degree_level',
            'has_analysis',
            'has_plagiarism_check',
            'has_ai_detection_check',
            'analysis_score',
            'discrepancy_details',
            'version_number',
            'created_at',
            'updated_at',
        ]
    
    def get_has_analysis(self, obj):
        """Check if draft has analysis result"""
        # Use annotated field if available
        if hasattr(obj, 'has_analysis') and obj.has_analysis is not None:
            return obj.has_analysis
        
        # Fallback to checking the relationship
        try:
            return hasattr(obj, 'analysis_result') and obj.analysis_result is not None
        except AnalysisResult.DoesNotExist:
            return False
    
    def get_has_plagiarism_check(self, obj):
        """Check if draft has plagiarism check"""
        # Use annotated field if available
        if hasattr(obj, 'has_plagiarism_check') and obj.has_plagiarism_check is not None:
            return obj.has_plagiarism_check
        
        # Fallback to checking the relationship
        try:
            return hasattr(obj, 'plagiarism_result') and obj.plagiarism_result is not None
        except PlagiarismResult.DoesNotExist:
            return False
    
    def get_has_ai_detection_check(self, obj):
        """Check if draft has AI detection check"""
        # Use annotated field if available
        if hasattr(obj, 'has_ai_detection_check') and obj.has_ai_detection_check is not None:
            return obj.has_ai_detection_check
        
        # Fallback to checking the relationship
        try:
            from .models import AIDetectionResult
            return hasattr(obj, 'ai_detection_result') and obj.ai_detection_result is not None
        except:
            return False
    
    def get_discrepancy_details(self, obj):
        """Get discrepancy details from analysis result"""
        try:
            analysis_result = getattr(obj, 'analysis_result', None)
            if analysis_result and hasattr(analysis_result, 'discrepancy_details'):
                return analysis_result.discrepancy_details
        except (AttributeError, AnalysisResult.DoesNotExist):
            pass
        return None
    
    def get_analysis_score(self, obj):
        """Get final calculated score with AI and plagiarism penalties"""
        # Check if has_analysis annotation exists, otherwise check directly
        has_analysis = getattr(obj, 'has_analysis', None)
        if has_analysis is None:
            # Fallback: check if analysis_result exists directly
            try:
                has_analysis = hasattr(obj, 'analysis_result') and obj.analysis_result is not None
            except AnalysisResult.DoesNotExist:
                has_analysis = False
        
        if has_analysis:
            try:
                # Get the analysis result
                analysis_result = getattr(obj, 'analysis_result', None)
                if not analysis_result:
                    # No analysis result found
                    return None
                    
                base_score = float(analysis_result.overall_score)
                
                # Handle zero scores - return 0 instead of None for completed analysis
                if base_score <= 0:
                    # Analysis exists but score is 0 - return 0 to indicate analyzed but poor quality
                    return 0.0
                    
                original_score = base_score
                total_penalty = 0
                
                # Calculate AI detection penalty
                try:
                    ai_result = getattr(obj, 'ai_detection_result', None)
                    if ai_result and hasattr(ai_result, 'overall_ai_probability'):
                        ai_probability = ai_result.overall_ai_probability
                        if ai_probability and ai_probability > 0:
                            ai_penalty = (float(ai_probability) / 100) * 0.3 * original_score
                            total_penalty += ai_penalty
                except (AttributeError, Exception):
                    pass
                
                # Calculate plagiarism penalty
                try:
                    plagiarism_result = getattr(obj, 'plagiarism_result', None)
                    if plagiarism_result and hasattr(plagiarism_result, 'overall_similarity'):
                        similarity = plagiarism_result.overall_similarity
                        if similarity and similarity > 0:
                            plagiarism_penalty = (float(similarity) / 100) * 0.5 * original_score
                            total_penalty += plagiarism_penalty
                except (AttributeError, Exception):
                    pass
                
                final_score = original_score - total_penalty
                calculated_score = round(max(0, final_score), 1)
                
                # Score calculated successfully
                
                return calculated_score
            except (AttributeError, AnalysisResult.DoesNotExist, Exception) as e:
                # Error calculating score
                return None
        
        return None


class SOPDraftDetailSerializer(serializers.ModelSerializer):
    """Serializer for SOP Draft detail view (full data)"""
    
    user = UserProfileSerializer(read_only=True)
    document_type_display = serializers.CharField(source='get_document_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    country_display = serializers.CharField(source='get_target_country_display', read_only=True)
    degree_level_display = serializers.CharField(source='get_degree_level_display', read_only=True)
    has_analysis = serializers.BooleanField(read_only=True)
    analysis_result = AnalysisResultSerializer(read_only=True)
    has_plagiarism_check = serializers.SerializerMethodField()
    plagiarism_result = PlagiarismResultSerializer(read_only=True)
    has_ai_detection_check = serializers.SerializerMethodField()
    ai_detection_result = serializers.SerializerMethodField()
    
    class Meta:
        model = SOPDraft
        fields = [
            'id',
            'user',
            'title',
            'document_type',
            'document_type_display',
            'content',
            'document_file',
            'word_count',
            'target_country',
            'country_display',
            'target_university',
            'target_program',
            'degree_level',
            'degree_level_display',
            'field_of_study',
            'status',
            'status_display',
            'version_number',
            'notes',
            'has_analysis',
            'analysis_result',
            'has_plagiarism_check',
            'plagiarism_result',
            'has_ai_detection_check',
            'ai_detection_result',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'user',
            'word_count',
            'has_analysis',
            'has_plagiarism_check',
            'has_ai_detection_check',
            'created_at',
            'updated_at',
        ]
    
    def get_has_plagiarism_check(self, obj):
        """Check if plagiarism check exists for this draft"""
        # Use annotated field if available
        if hasattr(obj, 'has_plagiarism_check'):
            return obj.has_plagiarism_check
        
        # Fallback to checking the relationship
        try:
            return hasattr(obj, 'plagiarism_result') and obj.plagiarism_result is not None
        except PlagiarismResult.DoesNotExist:
            return False
    
    def get_has_ai_detection_check(self, obj):
        """Check if AI detection check exists for this draft"""
        # Use annotated field if available
        if hasattr(obj, 'has_ai_detection_check'):
            return obj.has_ai_detection_check
        
        # Fallback to checking the relationship
        try:
            return hasattr(obj, 'ai_detection_result') and obj.ai_detection_result is not None
        except AIDetectionResult.DoesNotExist:
            return False
    
    def get_ai_detection_result(self, obj):
        """Get AI detection result if it exists"""
        try:
            if hasattr(obj, 'ai_detection_result') and obj.ai_detection_result:
                return AIDetectionResultSerializer(obj.ai_detection_result, context=self.context).data
        except AIDetectionResult.DoesNotExist:
            pass
        return None


class SOPDraftCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating SOP Draft"""
    
    class Meta:
        model = SOPDraft
        fields = [
            'title',
            'document_type',
            'content',
            'document_file',
            'target_country',
            'target_university',
            'target_program',
            'degree_level',
            'field_of_study',
            'notes',
        ]
    
    def validate_content(self, value):
        """Validate content length"""
        if value:
            word_count = len(value.split())
            if word_count > 5000:
                raise serializers.ValidationError(
                    "Content must not exceed 5000 words"
                )
        return value


class SOPDraftUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating SOP Draft"""
    
    class Meta:
        model = SOPDraft
        fields = [
            'title',
            'document_type',
            'content',
            'document_file',
            'target_country',
            'target_university',
            'target_program',
            'degree_level',
            'field_of_study',
            'status',
            'version_number',
            'notes',
        ]
    
    def validate_content(self, value):
        """Validate content length only"""
        if value:
            word_count = len(value.split())
            if word_count > 5000:
                raise serializers.ValidationError(
                    "Content must not exceed 5000 words"
                )
        return value
    
    # Allow mismatched fields - discrepancy will be detected during analysis

# ============================================================================
# PHRASE LIBRARY SERIALIZERS
# ============================================================================

class PhraseCategorySerializer(serializers.ModelSerializer):
    """Serializer for Phrase Categories"""
    
    phrase_count = serializers.SerializerMethodField()
    category_type_display = serializers.CharField(
        source='get_category_type_display',
        read_only=True
    )
    
    class Meta:
        model = PhraseCategory
        fields = [
            'id',
            'name',
            'slug',
            'category_type',
            'category_type_display',
            'description',
            'icon',
            'display_order',
            'is_active',
            'phrase_count',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'slug', 'created_at', 'updated_at']
    
    def get_phrase_count(self, obj):
        """Get count of active phrases in this category"""
        return obj.phrases.filter(is_active=True).count()


class PhrasesLibraryListSerializer(serializers.ModelSerializer):
    """Simplified serializer for listing phrases"""
    
    category_name = serializers.CharField(source='category.name', read_only=True)
    quality_level_display = serializers.CharField(
        source='get_quality_level_display',
        read_only=True
    )
    average_rating = serializers.ReadOnlyField()
    is_user_favorite = serializers.SerializerMethodField()
    
    class Meta:
        model = PhrasesLibrary
        fields = [
            'id',
            'title',
            'phrase_text',
            'category',
            'category_name',
            'quality_level',
            'quality_level_display',
            'document_type',
            'target_country',
            'views_count',
            'usage_count',
            'average_rating',
            'rating_count',
            'is_featured',
            'is_verified',
            'is_user_favorite',
            'created_at',
        ]
    
    def get_is_user_favorite(self, obj):
        """Check if current user has favorited this phrase"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return UserPhraseInteraction.objects.filter(
                user=request.user,
                phrase=obj,
                is_favorited=True
            ).exists()
        return False


class PhrasesLibraryDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for individual phrase"""
    
    category_details = PhraseCategorySerializer(source='category', read_only=True)
    quality_level_display = serializers.CharField(
        source='get_quality_level_display',
        read_only=True
    )
    document_type_display = serializers.CharField(
        source='get_document_type_display',
        read_only=True
    )
    target_country_display = serializers.CharField(
        source='get_target_country_display',
        read_only=True
    )
    average_rating = serializers.ReadOnlyField()
    is_user_favorite = serializers.SerializerMethodField()
    user_rating = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()
    
    class Meta:
        model = PhrasesLibrary
        fields = [
            'id',
            'title',
            'phrase_text',
            'category',
            'category_details',
            'tags',
            'context',
            'example_usage',
            'quality_level',
            'quality_level_display',
            'document_type',
            'document_type_display',
            'target_country',
            'target_country_display',
            'formal_variation',
            'casual_variation',
            'views_count',
            'usage_count',
            'favorites_count',
            'rating',
            'average_rating',
            'rating_count',
            'is_featured',
            'is_active',
            'is_verified',
            'is_user_favorite',
            'user_rating',
            'created_by',
            'created_by_name',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'views_count',
            'usage_count',
            'favorites_count',
            'rating',
            'rating_count',
            'created_at',
            'updated_at',
        ]
    
    def get_is_user_favorite(self, obj):
        """Check if current user has favorited this phrase"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return UserPhraseInteraction.objects.filter(
                user=request.user,
                phrase=obj,
                is_favorited=True
            ).exists()
        return False
    
    def get_user_rating(self, obj):
        """Get current user's rating for this phrase"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            interaction = UserPhraseInteraction.objects.filter(
                user=request.user,
                phrase=obj,
                interaction_type='RATE'
            ).first()
            return interaction.rating if interaction else None
        return None
    
    def get_created_by_name(self, obj):
        """Get creator name"""
        if obj.created_by:
            return f"{obj.created_by.first_name} {obj.created_by.last_name}".strip() or obj.created_by.username
        return "System"


class PhrasesLibraryCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating phrases"""
    
    class Meta:
        model = PhrasesLibrary
        fields = [
            'title',
            'phrase_text',
            'category',
            'tags',
            'context',
            'example_usage',
            'quality_level',
            'document_type',
            'target_country',
            'formal_variation',
            'casual_variation',
        ]
    
    def validate_phrase_text(self, value):
        """Validate phrase text"""
        if len(value) < 10:
            raise serializers.ValidationError(
                "Phrase text must be at least 10 characters long"
            )
        return value
    
    def validate_tags(self, value):
        """Validate tags"""
        if not isinstance(value, list):
            raise serializers.ValidationError("Tags must be a list")
        if len(value) > 10:
            raise serializers.ValidationError(
                "Maximum 10 tags allowed"
            )
        return value


class UserPhraseInteractionSerializer(serializers.ModelSerializer):
    """Serializer for user phrase interactions"""
    
    phrase_title = serializers.CharField(source='phrase.title', read_only=True)
    interaction_type_display = serializers.CharField(
        source='get_interaction_type_display',
        read_only=True
    )
    
    class Meta:
        model = UserPhraseInteraction
        fields = [
            'id',
            'phrase',
            'phrase_title',
            'interaction_type',
            'interaction_type_display',
            'rating',
            'is_favorited',
            'notes',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_rating(self, value):
        """Validate rating if interaction type is RATE"""
        if self.initial_data.get('interaction_type') == 'RATE':
            if not value or value < 1 or value > 5:
                raise serializers.ValidationError(
                    "Rating must be between 1 and 5"
                )
        return value


# ============================================================================
# RESOURCE LIBRARY SERIALIZERS
# ============================================================================

class ResourceCategorySerializer(serializers.ModelSerializer):
    """Serializer for Resource Categories"""
    
    resource_count = serializers.SerializerMethodField()
    category_type_display = serializers.CharField(
        source='get_category_type_display',
        read_only=True
    )
    
    class Meta:
        model = ResourceCategory
        fields = [
            'id',
            'name',
            'slug',
            'category_type',
            'category_type_display',
            'description',
            'icon',
            'color',
            'display_order',
            'is_active',
            'resource_count',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'slug', 'created_at', 'updated_at']
    
    def get_resource_count(self, obj):
        """Get count of active resources in this category"""
        return obj.resources.filter(is_active=True).count()


class ResourceLibraryListSerializer(serializers.ModelSerializer):
    """Simplified serializer for listing resources"""
    
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_color = serializers.CharField(source='category.color', read_only=True)
    resource_type_display = serializers.CharField(
        source='get_resource_type_display',
        read_only=True
    )
    difficulty_level_display = serializers.CharField(
        source='get_difficulty_level_display',
        read_only=True
    )
    average_rating = serializers.ReadOnlyField()
    is_user_favorite = serializers.SerializerMethodField()
    thumbnail = serializers.SerializerMethodField()
    
    class Meta:
        model = ResourceLibrary
        fields = [
            'id',
            'title',
            'slug',
            'short_description',
            'resource_type',
            'resource_type_display',
            'category',
            'category_name',
            'category_color',
            'difficulty_level',
            'difficulty_level_display',
            'target_audience',
            'author',
            'source',
            'duration',
            'thumbnail',
            'views_count',
            'downloads_count',
            'average_rating',
            'rating_count',
            'is_featured',
            'is_premium',
            'is_verified',
            'is_user_favorite',
            'published_at',
            'created_at',
        ]
    
    def get_is_user_favorite(self, obj):
        """Check if current user has favorited this resource"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return UserResourceInteraction.objects.filter(
                user=request.user,
                resource=obj,
                is_favorited=True
            ).exists()
        return False
    
    def get_thumbnail(self, obj):
        """Get thumbnail URL"""
        request = self.context.get('request')
        if obj.thumbnail_file:
            if request:
                return request.build_absolute_uri(obj.thumbnail_file.url)
            return obj.thumbnail_file.url
        return obj.thumbnail_url or None


class ResourceLibraryDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for individual resource"""
    
    category_details = ResourceCategorySerializer(source='category', read_only=True)
    resource_type_display = serializers.CharField(
        source='get_resource_type_display',
        read_only=True
    )
    difficulty_level_display = serializers.CharField(
        source='get_difficulty_level_display',
        read_only=True
    )
    target_audience_display = serializers.CharField(
        source='get_target_audience_display',
        read_only=True
    )
    average_rating = serializers.ReadOnlyField()
    file_size_mb = serializers.ReadOnlyField()
    is_user_favorite = serializers.SerializerMethodField()
    user_rating = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()
    thumbnail = serializers.SerializerMethodField()
    file_url = serializers.SerializerMethodField()
    
    class Meta:
        model = ResourceLibrary
        fields = [
            'id',
            'title',
            'slug',
            'description',
            'short_description',
            'resource_type',
            'resource_type_display',
            'external_url',
            'file',
            'file_url',
            'file_size_mb',
            'category',
            'category_details',
            'tags',
            'difficulty_level',
            'difficulty_level_display',
            'target_audience',
            'target_audience_display',
            'target_countries',
            'author',
            'source',
            'duration',
            'thumbnail',
            'thumbnail_url',
            'views_count',
            'downloads_count',
            'favorites_count',
            'rating',
            'average_rating',
            'rating_count',
            'is_featured',
            'is_premium',
            'is_active',
            'is_verified',
            'is_user_favorite',
            'user_rating',
            'created_by',
            'created_by_name',
            'published_at',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'slug',
            'views_count',
            'downloads_count',
            'favorites_count',
            'rating',
            'rating_count',
            'created_at',
            'updated_at',
        ]
    
    def get_is_user_favorite(self, obj):
        """Check if current user has favorited this resource"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return UserResourceInteraction.objects.filter(
                user=request.user,
                resource=obj,
                is_favorited=True
            ).exists()
        return False
    
    def get_user_rating(self, obj):
        """Get current user's rating for this resource"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            interaction = UserResourceInteraction.objects.filter(
                user=request.user,
                resource=obj,
                interaction_type='RATE'
            ).first()
            return interaction.rating if interaction else None
        return None
    
    def get_created_by_name(self, obj):
        """Get creator name"""
        if obj.created_by:
            return f"{obj.created_by.first_name} {obj.created_by.last_name}".strip() or obj.created_by.username
        return "System"
    
    def get_thumbnail(self, obj):
        """Get thumbnail URL"""
        request = self.context.get('request')
        if obj.thumbnail_file:
            if request:
                return request.build_absolute_uri(obj.thumbnail_file.url)
            return obj.thumbnail_file.url
        return obj.thumbnail_url or None
    
    def get_file_url(self, obj):
        """Get file URL"""
        request = self.context.get('request')
        if obj.file:
            if request:
                return request.build_absolute_uri(obj.file.url)
            return obj.file.url
        return None


class ResourceLibraryCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating resources"""
    
    class Meta:
        model = ResourceLibrary
        fields = [
            'title',
            'description',
            'short_description',
            'resource_type',
            'external_url',
            'file',
            'category',
            'tags',
            'difficulty_level',
            'target_audience',
            'target_countries',
            'author',
            'source',
            'duration',
            'thumbnail_url',
            'thumbnail_file',
        ]
    
    def validate(self, data):
        """Validate that either external_url or file is provided"""
        if not data.get('external_url') and not data.get('file'):
            raise serializers.ValidationError(
                "Either external_url or file must be provided"
            )
        return data
    
    def validate_tags(self, value):
        """Validate tags"""
        if not isinstance(value, list):
            raise serializers.ValidationError("Tags must be a list")
        if len(value) > 15:
            raise serializers.ValidationError(
                "Maximum 15 tags allowed"
            )
        return value
    
    def validate_target_countries(self, value):
        """Validate target countries"""
        if not isinstance(value, list):
            raise serializers.ValidationError("Target countries must be a list")
        return value


class UserResourceInteractionSerializer(serializers.ModelSerializer):
    """Serializer for user resource interactions"""
    
    resource_title = serializers.CharField(source='resource.title', read_only=True)
    interaction_type_display = serializers.CharField(
        source='get_interaction_type_display',
        read_only=True
    )
    
    class Meta:
        model = UserResourceInteraction
        fields = [
            'id',
            'resource',
            'resource_title',
            'interaction_type',
            'interaction_type_display',
            'rating',
            'is_favorited',
            'notes',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_rating(self, value):
        """Validate rating if interaction type is RATE"""
        if self.initial_data.get('interaction_type') == 'RATE':
            if not value or value < 1 or value > 5:
                raise serializers.ValidationError(
                    "Rating must be between 1 and 5"
                )
        return value


# ============================================================================
# STATS SERIALIZERS
# ============================================================================

class LibraryStatsSerializer(serializers.Serializer):
    """Serializer for library statistics"""
    
    total_phrases = serializers.IntegerField()
    total_resources = serializers.IntegerField()
    favorite_phrases = serializers.IntegerField()
    favorite_resources = serializers.IntegerField()
    recent_phrases = PhrasesLibraryListSerializer(many=True)
    recent_resources = ResourceLibraryListSerializer(many=True)
    popular_phrase_categories = PhraseCategorySerializer(many=True)
    popular_resource_categories = ResourceCategorySerializer(many=True)


class AIDetectionResultSerializer(serializers.ModelSerializer):
    """
    Serializer for AI Detection Results
    """
    
    # Read-only fields from model
    draft_title = serializers.CharField(source='draft.title', read_only=True)
    
    # Computed properties from model
    ai_probability_percentage = serializers.ReadOnlyField()
    risk_level_display = serializers.ReadOnlyField()
    confidence_level_display = serializers.ReadOnlyField()
    risk_color = serializers.ReadOnlyField()
    classification = serializers.ReadOnlyField()
    human_percentage = serializers.ReadOnlyField()
    combined_risk_level = serializers.ReadOnlyField()
    
    class Meta:
        model = AIDetectionResult
        fields = [
            # Identification
            'id',
            'draft',
            'draft_title',
            
            # Core Results
            'overall_ai_probability',
            'ai_probability_percentage',  # Computed: "45.0%"
            'risk_level',
            'risk_level_display',         # Computed: "Medium Risk"
            'risk_color',                 # Computed: "#F59E0B"
            'confidence_level',
            'confidence_level_display',   # Computed: "High Confidence"
            'classification',             # Computed: "AI-generated" / "Human-written" / "Mixed"
            'human_percentage',           # Computed: 100 - ai_probability
            
            # Explanation
            'explanation',
            
            # Detected Content
            'ai_like_sentences',
            'detected_patterns',
            
            # Web/Plagiarism
            'web_overlap_score',
            'web_sources',
            'plagiarism_risk_level',
            'combined_risk_level',        # Computed: max of AI and plagiarism risk
            
            # Detailed Analysis
            'sentence_analysis',
            'writing_style_analysis',
            'model_predictions',
            'human_vs_ai_breakdown',
            
            # Recommendations
            'recommendations',
            
            # Processing Info
            'processing_time_seconds',
            'is_completed',
            'error_message',
            
            # Timestamps
            'checked_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'draft',
            'overall_ai_probability',
            'risk_level',
            'confidence_level',
            'explanation',
            'ai_like_sentences',
            'detected_patterns',
            'web_overlap_score',
            'web_sources',
            'plagiarism_risk_level',
            'sentence_analysis',
            'writing_style_analysis',
            'model_predictions',
            'human_vs_ai_breakdown',
            'recommendations',
            'processing_time_seconds',
            'is_completed',
            'error_message',
            'checked_at',
            'updated_at',
        ]





class BenchmarkComparisonSerializer(serializers.ModelSerializer):
    """
    Serializer for Benchmark Comparison Results
    """
    
    draft_title = serializers.CharField(source='draft.title', read_only=True)
    performance_level_display = serializers.ReadOnlyField()
    percentile_display = serializers.ReadOnlyField()
    performance_color = serializers.ReadOnlyField()
    category_percentiles = serializers.ReadOnlyField()
    
    class Meta:
        model = BenchmarkComparison
        fields = [
            'id',
            'draft',
            'draft_title',
            'overall_percentile',
            'percentile_display',
            'performance_level',
            'performance_level_display',
            'performance_color',
            'structure_percentile',
            'content_percentile',
            'language_percentile',
            'specificity_percentile',
            'impact_percentile',
            'category_percentiles',
            'successful_sops_data',
            'peer_comparison',
            'improvement_suggestions',
            'strengths_vs_benchmarks',
            'gaps_vs_benchmarks',
            'total_samples_compared',
            'similar_profile_samples',
            'target_university_samples',
            'target_program_samples',
            'processing_time_seconds',
            'is_completed',
            'error_message',
            'compared_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'draft',
            'overall_percentile',
            'performance_level',
            'structure_percentile',
            'content_percentile',
            'language_percentile',
            'specificity_percentile',
            'impact_percentile',
            'successful_sops_data',
            'peer_comparison',
            'improvement_suggestions',
            'strengths_vs_benchmarks',
            'gaps_vs_benchmarks',
            'total_samples_compared',
            'similar_profile_samples',
            'target_university_samples',
            'target_program_samples',
            'processing_time_seconds',
            'is_completed',
            'error_message',
            'compared_at',
            'updated_at',
        ]