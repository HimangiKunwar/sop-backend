from django.contrib import admin
from django.utils.html import format_html
from .models import SOPDraft, AnalysisResult, FeedbackCategory


@admin.register(SOPDraft)
class SOPDraftAdmin(admin.ModelAdmin):
    """Admin interface for SOP Drafts"""
    
    list_display = [
        'id',
        'title',
        'user',
        'document_type',
        'word_count',
        'status_badge',
        'has_analysis_badge',
        'created_at',
    ]
    
    list_filter = [
        'document_type',
        'status',
        'degree_level',
        'target_country',
        'created_at',
    ]
    
    search_fields = [
        'title',
        'user__username',
        'user__email',
        'target_university',
        'target_program',
        'content',
    ]
    
    readonly_fields = [
        'id',
        'word_count',
        'created_at',
        'updated_at',
    ]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'user', 'title', 'document_type', 'status', 'version_number')
        }),
        ('Content', {
            'fields': ('content', 'document_file', 'word_count')
        }),
        ('Target Information', {
            'fields': (
                'target_country',
                'target_university',
                'target_program',
                'degree_level',
                'field_of_study'
            )
        }),
        ('Additional Info', {
            'fields': ('notes',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    
    def status_badge(self, obj):
        """Display status with color badge"""
        colors = {
            'DRAFT': 'gray',
            'ANALYZING': 'blue',
            'ANALYZED': 'green',
            'REVISED': 'orange',
            'FINAL': 'purple',
        }
        color = colors.get(obj.status, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 10px; border-radius: 3px;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    
    def has_analysis_badge(self, obj):
        """Display if draft has analysis"""
        if obj.has_analysis():
            return format_html(
                '<span style="color: green; font-weight: bold;">✓ Yes</span>'
            )
        return format_html(
            '<span style="color: red;">✗ No</span>'
        )
    has_analysis_badge.short_description = 'Analyzed'


@admin.register(AnalysisResult)
class AnalysisResultAdmin(admin.ModelAdmin):
    """Admin interface for Analysis Results"""
    
    list_display = [
        'id',
        'draft_title',
        'draft_user',
        'overall_score',
        'grade_badge',
        'analyzed_at',
    ]
    
    list_filter = [
        'grade',
        'analyzed_at',
        'analysis_version',
    ]
    
    search_fields = [
        'draft__title',
        'draft__user__username',
        'analysis_summary',
    ]
    
    readonly_fields = [
        'id',
        'analyzed_at',
        'tokens_used',
        'analysis_time_seconds',
        'grade',
    ]
    
    fieldsets = (
        ('Draft Information', {
            'fields': ('id', 'draft')
        }),
        ('Overall Scores', {
            'fields': (
                'overall_score',
                'grade',
                'structure_score',
                'content_score',
                'language_score',
                'specificity_score',
                'impact_score',
            )
        }),
        ('Detailed Feedback', {
            'fields': (
                'strengths',
                'weaknesses',
                'missing_elements',
                'suggestions',
                'country_specific_feedback',
            )
        }),
        ('Summary', {
            'fields': ('analysis_summary',)
        }),
        ('Metadata', {
            'fields': (
                'analyzed_at',
                'analysis_version',
                'tokens_used',
                'analysis_time_seconds',
            ),
            'classes': ('collapse',)
        }),
    )
    
    date_hierarchy = 'analyzed_at'
    ordering = ['-analyzed_at']
    
    def draft_title(self, obj):
        """Get draft title"""
        return obj.draft.title
    draft_title.short_description = 'Draft Title'
    
    def draft_user(self, obj):
        """Get draft user"""
        return obj.draft.user.username
    draft_user.short_description = 'User'
    
    def grade_badge(self, obj):
        """Display grade with color badge"""
        colors = {
            'A+': '#4CAF50',
            'A': '#8BC34A',
            'B': '#FFC107',
            'C': '#FF9800',
            'D': '#FF5722',
            'F': '#F44336',
        }
        color = colors.get(obj.grade, '#757575')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 5px 15px; border-radius: 3px; font-weight: bold;">{}</span>',
            color,
            obj.grade
        )
    grade_badge.short_description = 'Grade'


@admin.register(FeedbackCategory)
class FeedbackCategoryAdmin(admin.ModelAdmin):
    """Admin interface for Feedback Categories"""
    
    list_display = [
        'id',
        'analysis_draft',
        'category',
        'score',
        'priority_badge',
        'created_at',
    ]
    
    list_filter = [
        'category',
        'priority',
        'created_at',
    ]
    
    search_fields = [
        'analysis__draft__title',
        'feedback_text',
    ]
    
    readonly_fields = [
        'id',
        'created_at',
    ]
    
    fieldsets = (
        ('Analysis Information', {
            'fields': ('id', 'analysis', 'category', 'priority')
        }),
        ('Feedback', {
            'fields': ('score', 'feedback_text', 'suggestions')
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    
    def analysis_draft(self, obj):
        """Get analysis draft title"""
        return obj.analysis.draft.title
    analysis_draft.short_description = 'Draft'
    
    def priority_badge(self, obj):
        """Display priority with color badge"""
        colors = {
            'HIGH': 'red',
            'MEDIUM': 'orange',
            'LOW': 'green',
        }
        color = colors.get(obj.priority, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 10px; border-radius: 3px;">{}</span>',
            color,
            obj.get_priority_display()
        )
    priority_badge.short_description = 'Priority'