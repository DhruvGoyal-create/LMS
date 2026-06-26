"""
Course service for business logic related to courses.
"""
from django.db.models import Avg, Count, Q
from django.utils import timezone

from apps.courses.models import Course, Enrollment, Category
from apps.users.models import User


class CourseService:
    """Service class for course-related operations."""
    
    @staticmethod
    def get_featured_courses(limit=6):
        """Get featured courses for homepage."""
        return Course.objects.filter(
            status='published',
            is_featured=True
        ).select_related('instructor').annotate(
            avg_rating=Avg('enrollments__review__rating'),
            review_count=Count('enrollments__review')
        )[:limit]
    
    @staticmethod
    def get_popular_courses(limit=8):
        """Get most popular courses by enrollment."""
        return Course.objects.filter(
            status='published'
        ).select_related('instructor').annotate(
            avg_rating=Avg('enrollments__review__rating'),
            review_count=Count('enrollments__review')
        ).order_by('-enrollment_count')[:limit]
    
    @staticmethod
    def search_courses(query, category=None, level=None):
        """Search courses with filters."""
        courses = Course.objects.filter(
            status='published'
        ).select_related('instructor')
        
        if query:
            courses = courses.filter(
                Q(title__icontains=query) |
                Q(description__icontains=query) |
                Q(tags__icontains=query)
            )
        
        if category:
            courses = courses.filter(category__slug=category)
        
        if level:
            courses = courses.filter(level=level)
        
        return courses.annotate(
            avg_rating=Avg('enrollments__review__rating'),
            review_count=Count('enrollments__review')
        )
    
    @staticmethod
    def enroll_student(course, student):
        """Enroll a student in a course."""
        if not student.is_student:
            raise ValueError("Only students can enroll in courses.")
        
        enrollment, created = Enrollment.objects.get_or_create(
            course=course,
            student=student,
            defaults={'status': 'active'}
        )
        
        if created:
            course.enrollment_count += 1
            course.save()
        
        return enrollment, created
    
    @staticmethod
    def get_student_progress(enrollment):
        """Get detailed progress for a student's enrollment."""
        from apps.resources.models import Progress
        
        total_lessons = enrollment.course.modules.filter(
            is_published=True
        ).aggregate(
            total=Count('lessons')
        )['total'] or 0
        
        completed_lessons = Progress.objects.filter(
            enrollment=enrollment,
            status='completed'
        ).count()
        
        progress_percentage = (
            (completed_lessons / total_lessons * 100)
            if total_lessons > 0 else 0
        )
        
        return {
            'total_lessons': total_lessons,
            'completed_lessons': completed_lessons,
            'progress_percentage': round(progress_percentage, 2),
            'remaining_lessons': total_lessons - completed_lessons
        }
