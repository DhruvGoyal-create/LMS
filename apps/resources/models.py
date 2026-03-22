"""
Resource management models for course materials.
"""
import uuid
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _


class ResourceType(models.TextChoices):
    """Resource type choices."""
    PDF = 'pdf', _('PDF Document')
    VIDEO = 'video', _('Video')
    AUDIO = 'audio', _('Audio')
    IMAGE = 'image', _('Image')
    LINK = 'link', _('External Link')
    CODE = 'code', _('Code/File')
    OTHER = 'other', _('Other')


class Resource(models.Model):
    """
    Course resource model for file uploads and links.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(_('title'), max_length=200)
    description = models.TextField(_('description'), blank=True)
    
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.CASCADE,
        related_name='resources'
    )
    lesson = models.ForeignKey(
        'courses.Lesson',
        on_delete=models.CASCADE,
        related_name='resources',
        null=True,
        blank=True
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='uploaded_resources'
    )
    
    resource_type = models.CharField(
        _('resource type'),
        max_length=20,
        choices=ResourceType.choices,
        default=ResourceType.PDF
    )
    
    file = models.FileField(
        _('file'),
        upload_to='resources/%Y/%m/',
        blank=True,
        null=True
    )
    external_url = models.URLField(_('external URL'), blank=True)
    file_size = models.PositiveIntegerField(_('file size (bytes)'), default=0)
    
    is_downloadable = models.BooleanField(_('downloadable'), default=True)
    is_published = models.BooleanField(_('published'), default=True)
    download_count = models.PositiveIntegerField(_('download count'), default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('resource')
        verbose_name_plural = _('resources')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['course', '-created_at']),
            models.Index(fields=['resource_type', '-created_at']),
        ]
    
    def __str__(self):
        return self.title
    
    @property
    def is_external(self):
        """Check if resource is external link."""
        return bool(self.external_url) and not self.file
    
    def get_file_extension(self):
        """Get file extension."""
        if self.file:
            return self.file.name.split('.')[-1].lower()
        return None


class Progress(models.Model):
    """
    Track user progress through lessons and courses.
    """
    class Status(models.TextChoices):
        NOT_STARTED = 'not_started', _('Not Started')
        IN_PROGRESS = 'in_progress', _('In Progress')
        COMPLETED = 'completed', _('Completed')
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment = models.ForeignKey(
        'courses.Enrollment',
        on_delete=models.CASCADE,
        related_name='progress_records'
    )
    lesson = models.ForeignKey(
        'courses.Lesson',
        on_delete=models.CASCADE,
        related_name='progress_records'
    )
    
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=Status.choices,
        default=Status.NOT_STARTED
    )
    completion_percentage = models.DecimalField(
        _('completion percentage'),
        max_digits=5,
        decimal_places=2,
        default=0.00
    )
    time_spent_minutes = models.PositiveIntegerField(_('time spent (minutes)'), default=0)
    
    started_at = models.DateTimeField(_('started at'), null=True, blank=True)
    completed_at = models.DateTimeField(_('completed at'), null=True, blank=True)
    last_accessed_at = models.DateTimeField(_('last accessed'), auto_now=True)
    
    notes = models.TextField(_('student notes'), blank=True)
    
    class Meta:
        verbose_name = _('progress')
        verbose_name_plural = _('progress records')
        unique_together = ['enrollment', 'lesson']
        ordering = ['-last_accessed_at']
        indexes = [
            models.Index(fields=['enrollment', 'status']),
            models.Index(fields=['lesson', 'status']),
        ]
    
    def __str__(self):
        return f"{self.enrollment.student.email} - {self.lesson.title}"


class Announcement(models.Model):
    """
    Course announcements by instructors.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.CASCADE,
        related_name='announcements'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='announcements'
    )
    title = models.CharField(_('title'), max_length=200)
    content = models.TextField(_('content'))
    is_pinned = models.BooleanField(_('pinned'), default=False)
    is_published = models.BooleanField(_('published'), default=True)
    published_at = models.DateTimeField(_('published at'), null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('announcement')
        verbose_name_plural = _('announcements')
        ordering = ['-is_pinned', '-published_at', '-created_at']
    
    def __str__(self):
        return f"{self.course.title} - {self.title}"


class Bookmark(models.Model):
    """
    User bookmarks for lessons and resources.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='bookmarks'
    )
    lesson = models.ForeignKey(
        'courses.Lesson',
        on_delete=models.CASCADE,
        related_name='bookmarks',
        null=True,
        blank=True
    )
    resource = models.ForeignKey(
        Resource,
        on_delete=models.CASCADE,
        related_name='bookmarks',
        null=True,
        blank=True
    )
    note = models.TextField(_('note'), blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = _('bookmark')
        verbose_name_plural = _('bookmarks')
        unique_together = ['user', 'lesson', 'resource']
        ordering = ['-created_at']
    
    def __str__(self):
        item = self.lesson or self.resource
        return f"{self.user.email} - {item}"


class Note(models.Model):
    """
    User notes for lessons.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notes'
    )
    lesson = models.ForeignKey(
        'courses.Lesson',
        on_delete=models.CASCADE,
        related_name='user_notes'
    )
    content = models.TextField(_('note content'))
    timestamp_seconds = models.PositiveIntegerField(
        _('video timestamp (seconds)'),
        default=0,
        help_text=_('For video lessons, the timestamp where note was taken')
    )
    is_private = models.BooleanField(_('private note'), default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('note')
        verbose_name_plural = _('notes')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'lesson']),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.lesson.title}"


class LearningAnalytics(models.Model):
    """
    Detailed learning analytics for users.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='learning_analytics'
    )
    
    # Time tracking
    total_time_spent_minutes = models.PositiveIntegerField(default=0)
    daily_streak = models.PositiveIntegerField(default=0)
    last_study_date = models.DateField(null=True, blank=True)
    
    # Learning metrics
    courses_completed = models.PositiveIntegerField(default=0)
    lessons_completed = models.PositiveIntegerField(default=0)
    quizzes_taken = models.PositiveIntegerField(default=0)
    average_quiz_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00
    )
    
    # Engagement
    total_logins = models.PositiveIntegerField(default=0)
    last_login_at = models.DateTimeField(null=True, blank=True)
    
    # AI recommendations tracking
    recommendations_clicked = models.PositiveIntegerField(default=0)
    recommendations_converted = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('learning analytics')
        verbose_name_plural = _('learning analytics')
    
    def __str__(self):
        return f"Analytics for {self.user.email}"
    
    def update_streak(self):
        """Update daily learning streak."""
        from datetime import date, timedelta
        
        today = date.today()
        
        if self.last_study_date == today:
            return  # Already studied today
        
        if self.last_study_date == today - timedelta(days=1):
            self.daily_streak += 1
        else:
            self.daily_streak = 1
        
        self.last_study_date = today
        self.save(update_fields=['daily_streak', 'last_study_date'])
