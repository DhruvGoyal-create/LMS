"""
Course management models.
"""
import uuid
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.core.validators import MinValueValidator, MaxValueValidator


class CourseLevel(models.TextChoices):
    """Course difficulty levels."""
    BEGINNER = 'beginner', _('Beginner')
    INTERMEDIATE = 'intermediate', _('Intermediate')
    ADVANCED = 'advanced', _('Advanced')


class CourseStatus(models.TextChoices):
    """Course publication status."""
    DRAFT = 'draft', _('Draft')
    PUBLISHED = 'published', _('Published')
    ARCHIVED = 'archived', _('Archived')


class Category(models.Model):
    """
    Course category model.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_('name'), max_length=100, unique=True)
    slug = models.SlugField(_('slug'), unique=True)
    description = models.TextField(_('description'), blank=True)
    icon = models.CharField(_('icon'), max_length=50, blank=True)
    parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='children'
    )
    is_active = models.BooleanField(_('active'), default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('category')
        verbose_name_plural = _('categories')
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Course(models.Model):
    """
    Course model - the main learning unit.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(_('title'), max_length=200)
    slug = models.SlugField(_('slug'), unique=True)
    description = models.TextField(_('description'))
    short_description = models.CharField(_('short description'), max_length=500, blank=True)
    
    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='courses_created',
        limit_choices_to={'role': 'instructor'}
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='courses'
    )
    
    thumbnail = models.ImageField(
        _('thumbnail'),
        upload_to='courses/thumbnails/',
        blank=True,
        null=True
    )
    trailer_video = models.URLField(_('trailer video URL'), blank=True)
    
    level = models.CharField(
        _('level'),
        max_length=20,
        choices=CourseLevel.choices,
        default=CourseLevel.BEGINNER
    )
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=CourseStatus.choices,
        default=CourseStatus.DRAFT
    )
    
    duration_hours = models.DecimalField(
        _('duration (hours)'),
        max_digits=5,
        decimal_places=2,
        default=0.00
    )
    price = models.DecimalField(
        _('price'),
        max_digits=10,
        decimal_places=2,
        default=0.00
    )
    
    requirements = models.TextField(_('requirements'), blank=True)
    objectives = models.TextField(_('learning objectives'), blank=True)
    tags = models.CharField(_('tags'), max_length=500, blank=True)
    
    is_featured = models.BooleanField(_('featured'), default=False)
    enrollment_count = models.PositiveIntegerField(_('enrollment count'), default=0)
    rating_average = models.DecimalField(
        _('average rating'),
        max_digits=2,
        decimal_places=1,
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(5.0)]
    )
    rating_count = models.PositiveIntegerField(_('rating count'), default=0)
    
    published_at = models.DateTimeField(_('published at'), null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('course')
        verbose_name_plural = _('courses')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['category', 'status']),
            models.Index(fields=['instructor', '-created_at']),
            models.Index(fields=['is_featured', '-created_at']),
        ]
    
    def __str__(self):
        return self.title
    
    @property
    def is_published(self):
        """Check if course is published."""
        return self.status == CourseStatus.PUBLISHED
    
    @property
    def is_free(self):
        """Check if course is free."""
        return self.price == 0
    
    def update_rating(self):
        """Update course rating based on approved reviews."""
        from django.db.models import Avg, Count
        rating_data = self.enrollments.filter(
            review__isnull=False,
            review__is_approved=True
        ).aggregate(
            avg_rating=Avg('review__rating'),
            rating_count=Count('review')
        )
        self.rating_average = rating_data['avg_rating'] or 0.0
        self.rating_count = rating_data['rating_count'] or 0
        self.save(update_fields=['rating_average', 'rating_count'])


class Module(models.Model):
    """
    Course module - a section within a course.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='modules'
    )
    title = models.CharField(_('title'), max_length=200)
    description = models.TextField(_('description'), blank=True)
    order = models.PositiveIntegerField(_('order'), default=0)
    duration_minutes = models.PositiveIntegerField(_('duration (minutes)'), default=0)
    is_published = models.BooleanField(_('published'), default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('module')
        verbose_name_plural = _('modules')
        ordering = ['course', 'order']
        unique_together = ['course', 'order']
    
    def __str__(self):
        return f"{self.course.title} - {self.title}"


class Lesson(models.Model):
    """
    Lesson model - individual learning unit within a module.
    """
    class LessonType(models.TextChoices):
        VIDEO = 'video', _('Video')
        TEXT = 'text', _('Text')
        QUIZ = 'quiz', _('Quiz')
        ASSIGNMENT = 'assignment', _('Assignment')
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    module = models.ForeignKey(
        Module,
        on_delete=models.CASCADE,
        related_name='lessons'
    )
    title = models.CharField(_('title'), max_length=200)
    description = models.TextField(_('description'), blank=True)
    lesson_type = models.CharField(
        _('type'),
        max_length=20,
        choices=LessonType.choices,
        default=LessonType.VIDEO
    )
    order = models.PositiveIntegerField(_('order'), default=0)
    
    content = models.TextField(_('content'), blank=True)
    video_url = models.URLField(_('video URL'), blank=True)
    duration_minutes = models.PositiveIntegerField(_('duration (minutes)'), default=0)
    
    is_free_preview = models.BooleanField(_('free preview'), default=False)
    is_published = models.BooleanField(_('published'), default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('lesson')
        verbose_name_plural = _('lessons')
        ordering = ['module', 'order']
        unique_together = ['module', 'order']
    
    def __str__(self):
        return f"{self.module.title} - {self.title}"


class Enrollment(models.Model):
    """
    Student enrollment in a course.
    """
    class Status(models.TextChoices):
        ACTIVE = 'active', _('Active')
        COMPLETED = 'completed', _('Completed')
        DROPPED = 'dropped', _('Dropped')
        SUSPENDED = 'suspended', _('Suspended')
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='enrollments',
        limit_choices_to={'role': 'student'}
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE
    )
    progress_percentage = models.DecimalField(
        _('progress percentage'),
        max_digits=5,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0.00), MaxValueValidator(100.00)]
    )
    enrolled_at = models.DateTimeField(_('enrolled at'), auto_now_add=True)
    completed_at = models.DateTimeField(_('completed at'), null=True, blank=True)
    last_accessed_at = models.DateTimeField(_('last accessed'), null=True, blank=True)
    
    class Meta:
        verbose_name = _('enrollment')
        verbose_name_plural = _('enrollments')
        unique_together = ['student', 'course']
        ordering = ['-enrolled_at']
        indexes = [
            models.Index(fields=['student', '-enrolled_at']),
            models.Index(fields=['course', 'status']),
        ]
    
    def __str__(self):
        return f"{self.student.email} - {self.course.title}"


class Review(models.Model):
    """
    Course review and rating by students.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment = models.OneToOneField(
        Enrollment,
        on_delete=models.CASCADE,
        related_name='review'
    )
    rating = models.PositiveSmallIntegerField(
        _('rating'),
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(_('comment'), blank=True)
    is_approved = models.BooleanField(_('approved'), default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('review')
        verbose_name_plural = _('reviews')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.enrollment.student.email} - {self.rating} stars"
