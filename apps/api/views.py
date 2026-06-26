"""
API views for the LMS.
"""
from django.contrib.auth import get_user_model
from django.db.models import Count, Avg, Q, Sum
from django.utils import timezone
from rest_framework import viewsets, status, generics, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend

from apps.users.models import ActivityLog, Notification
from apps.courses.models import Category, Course, Module, Lesson, Enrollment, Review
from apps.resources.models import Resource, Progress, Announcement

from . import serializers
from . import permissions

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """User registration view."""
    queryset = User.objects.all()
    serializer_class = serializers.UserCreateSerializer
    permission_classes = [AllowAny]
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        # Log activity
        ActivityLog.objects.create(
            user=user,
            activity_type='other',
            description='User registered',
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        # Generate tokens
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'user': serializers.UserSerializer(user).data,
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        }, status=status.HTTP_201_CREATED)


class CurrentUserView(generics.RetrieveUpdateAPIView):
    """Get/update current user."""
    serializer_class = serializers.UserSerializer
    permission_classes = [IsAuthenticated]
    
    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    """Change user password."""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        serializer = serializers.ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = request.user
        if not user.check_password(serializer.validated_data['old_password']):
            return Response(
                {'old_password': ['Wrong password.']},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        
        # Log activity
        ActivityLog.objects.create(
            user=user,
            activity_type='password_change',
            description='Password changed',
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        return Response({'message': 'Password changed successfully.'})


class UserViewSet(viewsets.ModelViewSet):
    """User management viewset."""
    queryset = User.objects.all()
    serializer_class = serializers.UserSerializer
    permission_classes = [IsAuthenticated, permissions.IsAdmin]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['role', 'is_active', 'is_verified']
    search_fields = ['email', 'username', 'first_name', 'last_name']


class CategoryViewSet(viewsets.ModelViewSet):
    """Category management viewset."""
    queryset = Category.objects.filter(is_active=True)
    serializer_class = serializers.CategorySerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'slug'
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return [permissions.IsAdmin()]


class CourseViewSet(viewsets.ModelViewSet):
    """Course management viewset."""
    queryset = Course.objects.filter(status='published')
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category', 'level', 'is_featured']
    search_fields = ['title', 'description', 'tags']
    ordering_fields = ['created_at', 'price', 'rating_average', 'enrollment_count']
    lookup_field = 'slug'
    
    def get_serializer_class(self):
        if self.action == 'list':
            return serializers.CourseListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return serializers.CourseCreateSerializer
        return serializers.CourseDetailSerializer
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        elif self.action in ['create']:
            return [permissions.IsInstructor()]
        elif self.action in ['update', 'partial_update', 'destroy']:
            return [permissions.IsCourseInstructorOrAdmin()]
        return [IsAuthenticated()]
    
    def get_queryset(self):
        queryset = Course.objects.all()
        
        # Filter by status based on user role
        user = self.request.user
        if not user.is_authenticated:
            queryset = queryset.filter(status='published')
        elif not (user.is_admin_user or user.is_instructor):
            queryset = queryset.filter(status='published')
        
        return queryset.select_related('instructor', 'category').prefetch_related('modules', 'modules__lessons')
    
    def perform_create(self, serializer):
        serializer.save(instructor=self.request.user)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def enroll(self, request, slug=None):
        """Enroll in a course."""
        course = self.get_object()
        user = request.user
        
        if not user.is_student:
            return Response(
                {'error': 'Only students can enroll in courses.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if Enrollment.objects.filter(student=user, course=course).exists():
            return Response(
                {'error': 'Already enrolled in this course.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        enrollment = Enrollment.objects.create(student=user, course=course)
        
        # Update course enrollment count
        course.enrollment_count += 1
        course.save()
        
        # Log activity
        ActivityLog.objects.create(
            user=user,
            activity_type='course_enroll',
            description=f'Enrolled in course: {course.title}',
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        return Response(
            serializers.EnrollmentSerializer(enrollment).data,
            status=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, permissions.IsInstructor])
    def publish(self, request, slug=None):
        """Publish a course."""
        course = self.get_object()
        course.status = 'published'
        course.published_at = timezone.now()
        course.save()
        return Response({'status': 'Course published successfully.'})


class EnrollmentViewSet(viewsets.ModelViewSet):
    """Enrollment management viewset."""
    serializer_class = serializers.EnrollmentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'course']
    
    def get_queryset(self):
        user = self.request.user
        if user.is_admin_user:
            return Enrollment.objects.all()
        return Enrollment.objects.filter(student=user)
    
    def get_permissions(self):
        if self.action in ['destroy']:
            return [permissions.IsAdmin()]
        return [IsAuthenticated()]


class ResourceViewSet(viewsets.ModelViewSet):
    """Resource management viewset."""
    serializer_class = serializers.ResourceSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['course', 'resource_type', 'is_published']
    search_fields = ['title', 'description']
    
    def get_queryset(self):
        user = self.request.user
        
        # Admin: full access to all resources
        if user.is_admin_user:
            return Resource.objects.all().select_related('course', 'uploaded_by')
        
        # Instructor: resources for courses they created
        elif user.is_instructor:
            return Resource.objects.filter(
                course__instructor=user
            ).select_related('course', 'uploaded_by')
        
        # Student: only resources from courses they are enrolled in
        elif user.is_student:
            return Resource.objects.filter(
                course__enrollments__student=user,
                is_published=True
            ).distinct().select_related('course', 'uploaded_by')
        
        # No role or unauthenticated: empty queryset
        return Resource.objects.none()
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsInstructor()]
        return [IsAuthenticated()]
    
    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user)


class ProgressViewSet(viewsets.ModelViewSet):
    """Progress tracking viewset."""
    serializer_class = serializers.ProgressSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Progress.objects.filter(enrollment__student=self.request.user)
    
    def perform_create(self, serializer):
        # Ensure user can only create progress for their own enrollments
        enrollment = serializer.validated_data['enrollment']
        if enrollment.student != self.request.user:
            raise PermissionError("Can only update progress for own enrollments.")
        serializer.save()
    
    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """Mark lesson as completed."""
        progress = self.get_object()
        progress.status = 'completed'
        progress.completion_percentage = 100.00
        progress.completed_at = timezone.now()
        progress.save()
        
        # Update enrollment progress
        enrollment = progress.enrollment
        total_lessons = Lesson.objects.filter(module__course=enrollment.course).count()
        completed_lessons = Progress.objects.filter(
            enrollment=enrollment,
            status='completed'
        ).count()
        
        enrollment.progress_percentage = (completed_lessons / total_lessons) * 100 if total_lessons > 0 else 0
        if enrollment.progress_percentage >= 100:
            enrollment.status = 'completed'
            enrollment.completed_at = timezone.now()
        enrollment.save()
        
        return Response(serializers.ProgressSerializer(progress).data)


class DashboardStatsView(APIView):
    """Dashboard statistics view."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        if user.is_student:
            # Student stats
            enrollments = Enrollment.objects.filter(student=user)
            enrolled_courses = enrollments.count()
            completed_courses = enrollments.filter(status='completed').count()
            in_progress_courses = enrollments.filter(status='active').count()
            
            total_learning_hours = Progress.objects.filter(
                enrollment__student=user
            ).aggregate(total=Sum('time_spent_minutes'))['total'] or 0
            total_learning_hours = total_learning_hours / 60
            
            avg_progress = enrollments.aggregate(
                avg=Avg('progress_percentage')
            )['avg'] or 0
            
            certificates = completed_courses  # Simplified
            
            recent_activities = ActivityLog.objects.filter(
                user=user
            ).order_by('-created_at')[:10]
            
            data = {
                'enrolled_courses': enrolled_courses,
                'completed_courses': completed_courses,
                'in_progress_courses': in_progress_courses,
                'total_learning_hours': round(total_learning_hours, 2),
                'average_progress': round(avg_progress, 2),
                'certificates_earned': certificates,
                'recent_activities': serializers.ActivityLogSerializer(
                    recent_activities, many=True
                ).data
            }
            
        elif user.is_instructor:
            # Instructor stats
            courses = Course.objects.filter(instructor=user)
            total_courses = courses.count()
            total_students = Enrollment.objects.filter(
                course__instructor=user
            ).values('student').distinct().count()
            total_revenue = 0  # Simplified
            
            recent_activities = ActivityLog.objects.filter(
                user=user
            ).order_by('-created_at')[:10]
            
            data = {
                'total_courses': total_courses,
                'total_students': total_students,
                'total_revenue': total_revenue,
                'average_rating': 0,  # Simplified
                'recent_activities': serializers.ActivityLogSerializer(
                    recent_activities, many=True
                ).data
            }
        else:
            # Admin stats
            data = {
                'total_users': User.objects.count(),
                'total_courses': Course.objects.count(),
                'total_enrollments': Enrollment.objects.count(),
                'recent_activities': []
            }
        
        return Response(data)


class ActivityLogView(generics.ListAPIView):
    """Activity log list view."""
    serializer_class = serializers.ActivityLogSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.is_admin_user:
            return ActivityLog.objects.all()
        return ActivityLog.objects.filter(user=user)


class MyCoursesView(APIView):
    """Get user's enrolled courses with progress - supports filtering and pagination."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        if not user.is_student:
            return Response({'error': 'Only students have enrolled courses.'}, status=403)
        
        # Get filter parameters
        status_filter = request.query_params.get('status')
        category_slug = request.query_params.get('category')
        
        enrollments = Enrollment.objects.filter(
            student=user
        ).select_related('course', 'course__instructor', 'course__category')
        
        # Apply filters
        if status_filter:
            enrollments = enrollments.filter(status=status_filter)
        
        if category_slug:
            enrollments = enrollments.filter(course__category__slug=category_slug)
        
        # Pagination
        page = int(request.query_params.get('page', 1))
        per_page = int(request.query_params.get('per_page', 10))
        total = enrollments.count()
        
        start = (page - 1) * per_page
        end = start + per_page
        enrollments = enrollments[start:end]
        
        courses_data = []
        for enrollment in enrollments:
            course = enrollment.course
            total_lessons = Lesson.objects.filter(module__course=course).count()
            completed_lessons = Progress.objects.filter(
                enrollment=enrollment,
                status='completed'
            ).count()
            
            courses_data.append({
                'id': course.id,
                'title': course.title,
                'slug': course.slug,
                'thumbnail': course.thumbnail.url if course.thumbnail else None,
                'instructor_name': course.instructor.get_full_name(),
                'category': course.category.name if course.category else None,
                'progress_percentage': float(enrollment.progress_percentage),
                'status': enrollment.status,
                'last_accessed_at': enrollment.last_accessed_at,
                'total_lessons': total_lessons,
                'completed_lessons': completed_lessons,
                'enrolled_at': enrollment.enrolled_at
            })
        
        return Response({
            'results': courses_data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'total_pages': (total + per_page - 1) // per_page
            }
        })


class DashboardDataView(APIView):
    """
    Comprehensive dashboard data endpoint.
    
    Returns all dashboard data in a single request:
    - User stats and analytics
    - Enrolled courses with progress
    - AI-powered recommended courses
    - Continue learning section
    - Recent activity
    - Notifications
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        # Get filter parameters
        course_status = request.query_params.get('course_status')
        category = request.query_params.get('category')
        
        data = {
            'user': self._get_user_data(user),
            'stats': self._get_user_stats(user),
            'continue_learning': self._get_continue_learning(user),
            'enrolled_courses': self._get_enrolled_courses(user, course_status, category),
            'recommended_courses': self._get_recommended_courses(user),
            'recent_activity': self._get_recent_activity(user),
            'notifications': self._get_notifications(user),
        }
        
        return Response(data)
    
    def _get_user_data(self, user):
        """Get basic user information."""
        return {
            'id': str(user.id),
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'full_name': user.get_full_name(),
            'role': user.role,
            'avatar': user.avatar.url if user.avatar else None,
            'date_joined': user.date_joined
        }
    
    def _get_user_stats(self, user):
        """Get user learning statistics."""
        if user.is_student:
            enrollments = Enrollment.objects.filter(student=user)
            
            # Get or create analytics
            from apps.resources.models import LearningAnalytics
            analytics, _ = LearningAnalytics.objects.get_or_create(user=user)
            
            return {
                'enrolled_courses': enrollments.count(),
                'completed_courses': enrollments.filter(status='completed').count(),
                'in_progress_courses': enrollments.filter(status='active').count(),
                'total_learning_hours': analytics.total_time_spent_minutes // 60,
                'daily_streak': analytics.daily_streak,
                'certificates_earned': enrollments.filter(status='completed').count()
            }
        elif user.is_instructor:
            courses = Course.objects.filter(instructor=user)
            return {
                'total_courses': courses.count(),
                'published_courses': courses.filter(status='published').count(),
                'total_students': Enrollment.objects.filter(
                    course__instructor=user
                ).values('student').distinct().count(),
                'total_revenue': 0
            }
        return {}
    
    def _get_continue_learning(self, user):
        """Get courses to continue learning (in progress)."""
        if not user.is_student:
            return []
        
        enrollments = Enrollment.objects.filter(
            student=user,
            status='active'
        ).select_related('course', 'course__instructor').order_by('-last_accessed_at')[:3]
        
        courses = []
        for enrollment in enrollments:
            course = enrollment.course
            courses.append({
                'id': str(course.id),
                'title': course.title,
                'slug': course.slug,
                'thumbnail': course.thumbnail.url if course.thumbnail else None,
                'instructor_name': course.instructor.get_full_name(),
                'progress_percentage': float(enrollment.progress_percentage),
                'last_accessed_at': enrollment.last_accessed_at
            })
        
        return courses
    
    def _get_enrolled_courses(self, user, status_filter=None, category_slug=None):
        """Get enrolled courses with optional filtering."""
        if not user.is_student:
            return []
        
        enrollments = Enrollment.objects.filter(
            student=user
        ).select_related('course', 'course__instructor', 'course__category')
        
        if status_filter:
            enrollments = enrollments.filter(status=status_filter)
        
        if category_slug:
            enrollments = enrollments.filter(course__category__slug=category_slug)
        
        courses = []
        for enrollment in enrollments[:6]:
            course = enrollment.course
            courses.append({
                'id': str(course.id),
                'title': course.title,
                'slug': course.slug,
                'thumbnail': course.thumbnail.url if course.thumbnail else None,
                'instructor_name': course.instructor.get_full_name(),
                'category': course.category.name if course.category else None,
                'progress_percentage': float(enrollment.progress_percentage),
                'status': enrollment.status
            })
        
        return courses
    
    def _get_recommended_courses(self, user):
        """Get AI-powered course recommendations."""
        from apps.services.ai_service import ai_service
        
        recommendations = ai_service.get_recommendations(user, limit=4)
        
        # Get full course data for recommendations
        course_ids = [rec.course_id for rec in recommendations]
        courses = Course.objects.filter(id__in=course_ids, status='published')
        
        course_map = {str(c.id): c for c in courses}
        
        result = []
        for rec in recommendations:
            course = course_map.get(rec.course_id)
            if course:
                result.append({
                    'id': rec.course_id,
                    'title': rec.course_title,
                    'slug': course.slug,
                    'thumbnail': course.thumbnail.url if course.thumbnail else None,
                    'instructor_name': course.instructor.get_full_name(),
                    'category': course.category.name if course.category else None,
                    'level': course.level,
                    'price': float(course.price),
                    'rating': float(course.rating_average),
                    'enrollment_count': course.enrollment_count,
                    'reason': rec.reason,
                    'confidence': rec.confidence_score
                })
        
        return result
    
    def _get_recent_activity(self, user):
        """Get recent user activity."""
        activities = ActivityLog.objects.filter(
            user=user
        ).order_by('-created_at')[:5]
        
        return [
            {
                'type': activity.activity_type,
                'description': activity.description,
                'created_at': activity.created_at
            }
            for activity in activities
        ]
    
    def _get_notifications(self, user):
        """Get unread notifications."""
        try:
            notifications = Notification.objects.filter(
                user=user,
                is_read=False
            ).order_by('-created_at')[:5]

            return [
                {
                    'id': str(n.id),
                    'type': n.notification_type,
                    'title': n.title,
                    'message': n.message,
                    'is_important': n.is_important,
                    'created_at': n.created_at
                }
                for n in notifications
            ]
        except Exception:
            return []
