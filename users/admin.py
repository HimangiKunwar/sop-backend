# users/admin.py

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = [
        'username', 'email', 'first_name', 'last_name',
        'target_degree', 'field_of_study', 'is_staff'
    ]
    list_filter = ['target_degree', 'is_staff', 'is_active', 'created_at']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Academic Information', {
            'fields': ('target_degree', 'field_of_study', 'target_countries')
        }),
        ('Profile', {
            'fields': ('phone_number', 'profile_picture', 'bio')
        }),
    )