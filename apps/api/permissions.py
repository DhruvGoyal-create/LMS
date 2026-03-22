"""
Custom permission classes for the API.
"""
from rest_framework import permissions


class IsAdmin(permissions.BasePermission):
    """Permission to only allow admin users."""
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_admin_user


class IsInstructor(permissions.BasePermission):
    """Permission to only allow instructor users."""
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and (
            request.user.is_instructor or request.user.is_admin_user
        )


class IsStudent(permissions.BasePermission):
    """Permission to only allow student users."""
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_student


class IsOwnerOrAdmin(permissions.BasePermission):
    """Permission to only allow owners of an object or admins."""
    
    def has_object_permission(self, request, view, obj):
        if request.user.is_admin_user:
            return True
        return hasattr(obj, 'user') and obj.user == request.user


class IsCourseInstructorOrAdmin(permissions.BasePermission):
    """Permission to only allow course instructors or admins."""
    
    def has_object_permission(self, request, view, obj):
        if request.user.is_admin_user:
            return True
        return obj.instructor == request.user


class ReadOnly(permissions.BasePermission):
    """Permission to only allow read-only access."""
    
    def has_permission(self, request, view):
        return request.method in permissions.SAFE_METHODS


class IsEnrolledOrInstructor(permissions.BasePermission):
    """Permission to allow enrolled students or course instructors."""
    
    def has_object_permission(self, request, view, obj):
        if request.user.is_admin_user:
            return True
        if obj.instructor == request.user:
            return True
        # Check if user is enrolled
        from apps.courses.models import Enrollment
        return Enrollment.objects.filter(
            student=request.user,
            course=obj,
            status='active'
        ).exists()
