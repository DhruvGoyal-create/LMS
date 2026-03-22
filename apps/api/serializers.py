"""
API serializers for the LMS.
"""
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from apps.users.models import ActivityLog
from apps.courses.models import (
    Category, Course, Module, Lesson, Enrollment, Review
)
from apps.resources.models import Resource, Progress, Announcement

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """User serializer for read operations."""
    full_name = serializers.CharField(source='get_full_name', read_only=True)
    
    class Meta:
        model = User
        fields = [
            'id', 'email', 'username', 'first_name', 'last_name',
            'full_name', 'role', 'avatar', 'bio', 'phone_number',
            'is_verified', 'date_joined', 'updated_at'
        ]
        read_only_fields = ['id', 'email', 'date_joined', 'updated_at']


class UserCreateSerializer(serializers.ModelSerializer):
    """User serializer for registration."""
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password]
    )
    password_confirm = serializers.CharField(write_only=True, required=True)
    
    class Meta:
        model = User
        fields = [
            'email', 'username', 'first_name', 'last_name',
            'password', 'password_confirm', 'role'
        ]
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError(
                {"password": "Password fields didn't match."}
            )
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        user = User.objects.create_user(**validated_data)
        return user


class ChangePasswordSerializer(serializers.Serializer):
    """Serializer for password change."""
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, validators=[validate_password])
    new_password_confirm = serializers.CharField(required=True)
    
    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError(
                {"new_password": "New password fields didn't match."}
            )
        return attrs


class ActivityLogSerializer(serializers.ModelSerializer):
    """Activity log serializer."""
    user_email = serializers.CharField(source='user.email', read_only=True)
    
    class Meta:
        model = ActivityLog
        fields = ['id', 'user_email', 'activity_type', 'description', 'created_at']


class CategorySerializer(serializers.ModelSerializer):
    """Category serializer."""
    course_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = [
            'id', 'name', 'slug', 'description', 'icon',
            'parent', 'is_active', 'course_count', 'created_at'
        ]
    
    def get_course_count(self, obj):
        return obj.courses.filter(status='published').count()


class LessonSerializer(serializers.ModelSerializer):
    """Lesson serializer."""
    is_completed = serializers.SerializerMethodField()
    
    class Meta:
        model = Lesson
        fields = [
            'id', 'title', 'description', 'lesson_type', 'order',
            'content', 'video_url', 'duration_minutes', 'is_free_preview',
            'is_published', 'is_completed', 'created_at'
        ]
    
    def get_is_completed(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            progress = Progress.objects.filter(
                enrollment__student=request.user,
                lesson=obj,
                status='completed'
            ).first()
            return progress is not None
        return False


class ModuleSerializer(serializers.ModelSerializer):
    """Module serializer with nested lessons."""
    lessons = LessonSerializer(many=True, read_only=True)
    completed_lessons_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Module
        fields = [
            'id', 'title', 'description', 'order', 'duration_minutes',
            'is_published', 'lessons', 'completed_lessons_count', 'created_at'
        ]
    
    def get_completed_lessons_count(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return Progress.objects.filter(
                enrollment__student=request.user,
                lesson__module=obj,
                status='completed'
            ).count()
        return 0


class CourseListSerializer(serializers.ModelSerializer):
    """Course serializer for list views."""
    instructor_name = serializers.CharField(source='instructor.get_full_name', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    is_enrolled = serializers.SerializerMethodField()
    
    class Meta:
        model = Course
        fields = [
            'id', 'title', 'slug', 'short_description', 'thumbnail',
            'instructor_name', 'category_name', 'level', 'status',
            'duration_hours', 'price', 'rating_average', 'rating_count',
            'enrollment_count', 'is_featured', 'is_enrolled', 'created_at'
        ]
    
    def get_is_enrolled(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return Enrollment.objects.filter(
                student=request.user,
                course=obj
            ).exists()
        return False


class CourseDetailSerializer(serializers.ModelSerializer):
    """Course serializer for detail views."""
    instructor = UserSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    modules = ModuleSerializer(many=True, read_only=True)
    is_enrolled = serializers.SerializerMethodField()
    enrollment = serializers.SerializerMethodField()
    
    class Meta:
        model = Course
        fields = [
            'id', 'title', 'slug', 'description', 'short_description',
            'thumbnail', 'trailer_video', 'instructor', 'category',
            'level', 'status', 'duration_hours', 'price', 'requirements',
            'objectives', 'tags', 'rating_average', 'rating_count',
            'enrollment_count', 'is_featured', 'is_enrolled', 'enrollment',
            'modules', 'published_at', 'created_at'
        ]
    
    def get_is_enrolled(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return Enrollment.objects.filter(
                student=request.user,
                course=obj
            ).exists()
        return False
    
    def get_enrollment(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            enrollment = Enrollment.objects.filter(
                student=request.user,
                course=obj
            ).first()
            if enrollment:
                return EnrollmentSerializer(enrollment).data
        return None


class CourseCreateSerializer(serializers.ModelSerializer):
    """Course serializer for create/update operations."""
    
    class Meta:
        model = Course
        fields = [
            'id', 'title', 'slug', 'description', 'short_description',
            'thumbnail', 'trailer_video', 'category', 'level', 'status',
            'duration_hours', 'price', 'requirements', 'objectives', 'tags'
        ]
        read_only_fields = ['id']


class EnrollmentSerializer(serializers.ModelSerializer):
    """Enrollment serializer."""
    course_title = serializers.CharField(source='course.title', read_only=True)
    course_thumbnail = serializers.ImageField(source='course.thumbnail', read_only=True)
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    
    class Meta:
        model = Enrollment
        fields = [
            'id', 'student', 'student_name', 'course', 'course_title',
            'course_thumbnail', 'status', 'progress_percentage',
            'enrolled_at', 'completed_at', 'last_accessed_at'
        ]
        read_only_fields = ['id', 'enrolled_at', 'completed_at']


class ProgressSerializer(serializers.ModelSerializer):
    """Progress serializer."""
    lesson_title = serializers.CharField(source='lesson.title', read_only=True)
    course_title = serializers.CharField(source='enrollment.course.title', read_only=True)
    
    class Meta:
        model = Progress
        fields = [
            'id', 'enrollment', 'lesson', 'lesson_title', 'course_title',
            'status', 'completion_percentage', 'time_spent_minutes',
            'started_at', 'completed_at', 'last_accessed_at', 'notes'
        ]
        read_only_fields = ['id', 'last_accessed_at']


class ResourceSerializer(serializers.ModelSerializer):
    """Resource serializer."""
    uploaded_by_name = serializers.CharField(source='uploaded_by.get_full_name', read_only=True)
    file_extension = serializers.CharField(source='get_file_extension', read_only=True)
    
    class Meta:
        model = Resource
        fields = [
            'id', 'title', 'description', 'course', 'lesson',
            'uploaded_by', 'uploaded_by_name', 'resource_type',
            'file', 'external_url', 'file_size', 'file_extension',
            'is_downloadable', 'is_published', 'download_count', 'created_at'
        ]
        read_only_fields = ['id', 'uploaded_by', 'download_count']


class AnnouncementSerializer(serializers.ModelSerializer):
    """Announcement serializer."""
    author_name = serializers.CharField(source='author.get_full_name', read_only=True)
    
    class Meta:
        model = Announcement
        fields = [
            'id', 'course', 'author', 'author_name', 'title',
            'content', 'is_pinned', 'is_published', 'published_at', 'created_at'
        ]


class DashboardStatsSerializer(serializers.Serializer):
    """Dashboard statistics serializer."""
    enrolled_courses = serializers.IntegerField()
    completed_courses = serializers.IntegerField()
    in_progress_courses = serializers.IntegerField()
    total_learning_hours = serializers.FloatField()
    average_progress = serializers.FloatField()
    certificates_earned = serializers.IntegerField()
    recent_activities = ActivityLogSerializer(many=True)


class MyCourseSerializer(serializers.Serializer):
    """My courses serializer."""
    id = serializers.UUIDField()
    title = serializers.CharField()
    thumbnail = serializers.ImageField()
    instructor_name = serializers.CharField()
    progress_percentage = serializers.DecimalField(max_digits=5, decimal_places=2)
    status = serializers.CharField()
    last_accessed_at = serializers.DateTimeField()
    total_lessons = serializers.IntegerField()
    completed_lessons = serializers.IntegerField()
