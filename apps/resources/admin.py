"""
Admin configuration for the resources app.
"""
from django.contrib import admin
from .models import Resource, Progress, Announcement


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'resource_type', 'file_size', 'download_count', 'created_at')
    list_filter = ('resource_type', 'is_published', 'is_downloadable', 'created_at')
    search_fields = ('title', 'course__title', 'uploaded_by__email')


@admin.register(Progress)
class ProgressAdmin(admin.ModelAdmin):
    list_display = ('enrollment', 'lesson', 'status', 'completion_percentage', 'last_accessed_at')
    list_filter = ('status', 'completed_at')
    search_fields = ('enrollment__student__email', 'lesson__title')


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'author', 'is_pinned', 'is_published', 'published_at')
    list_filter = ('is_pinned', 'is_published', 'created_at')
    search_fields = ('title', 'content', 'course__title')
