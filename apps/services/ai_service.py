"""
AI Service for course recommendations and learning assistance.

This service integrates with OpenAI or Google AI Studio API for:
- Course recommendations based on user behavior
- Learning path suggestions
- Content summarization
- Chatbot assistance

API keys are loaded from environment variables for security.
"""
import os
import json
from typing import List, Dict, Optional
from dataclasses import dataclass

import openai
from django.conf import settings
from django.core.cache import cache

from apps.courses.models import Course, Enrollment, Category
from apps.users.models import User


@dataclass
class CourseRecommendation:
    """Data class for course recommendations."""
    course_id: str
    course_title: str
    reason: str
    confidence_score: float


class AIService:
    """
    AI Service for intelligent course recommendations and learning assistance.
    
    Configuration:
        Set OPENAI_API_KEY or GOOGLE_AI_API_KEY in your .env file.
        The service will use the available API.
    """
    
    def __init__(self):
        self.provider = None
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize AI client based on available API keys."""
        # Check for OpenAI API key
        openai_key = getattr(settings, 'OPENAI_API_KEY', None) or os.getenv('OPENAI_API_KEY')
        if openai_key:
            self.provider = 'openai'
            openai.api_key = openai_key
            self.client = openai
            return
        
        # Check for Google AI Studio API key
        google_key = getattr(settings, 'GOOGLE_AI_API_KEY', None) or os.getenv('GOOGLE_AI_API_KEY')
        if google_key:
            self.provider = 'google'
            # Google AI integration would go here
            # For now, we'll use a placeholder
            self.client = None
            return
        
        # No API key found - service will work in fallback mode
        self.provider = 'fallback'
        self.client = None
    
    def is_available(self) -> bool:
        """Check if AI service is properly configured."""
        return self.provider in ['openai', 'google'] and self.client is not None
    
    def get_recommendations(
        self,
        user: User,
        limit: int = 5,
        include_reasoning: bool = True
    ) -> List[CourseRecommendation]:
        """
        Get personalized course recommendations for a user.
        
        Uses AI to analyze user history and suggest relevant courses.
        Falls back to rule-based recommendations if AI is unavailable.
        """
        cache_key = f'ai_recommendations_{user.id}'
        cached = cache.get(cache_key)
        if cached:
            return [CourseRecommendation(**rec) for rec in cached]
        
        if self.is_available():
            recommendations = self._get_ai_recommendations(user, limit, include_reasoning)
        else:
            recommendations = self._get_fallback_recommendations(user, limit)
        
        # Cache recommendations for 1 hour
        cache.set(cache_key, [rec.__dict__ for rec in recommendations], 3600)
        
        return recommendations
    
    def _get_ai_recommendations(
        self,
        user: User,
        limit: int,
        include_reasoning: bool
    ) -> List[CourseRecommendation]:
        """Get recommendations using OpenAI API."""
        try:
            # Gather user context
            user_context = self._build_user_context(user)
            
            # Get available courses
            available_courses = Course.objects.filter(
                status='published'
            ).exclude(
                enrollments__student=user
            ).values('id', 'title', 'description', 'category__name', 'level')
            
            courses_text = "\n".join([
                f"{c['id']}: {c['title']} ({c['category__name']}, {c['level']})"
                for c in available_courses[:50]  # Limit context size
            ])
            
            prompt = f"""Based on the user's learning history and preferences, recommend the most relevant courses.

User Profile:
{user_context}

Available Courses:
{courses_text}

Please recommend {limit} courses that would be most relevant for this user.
Respond in JSON format:
[
    {{
        "course_id": "uuid",
        "reason": "Why this course is recommended",
        "confidence": 0.85
    }}
]
"""
            
            response = self.client.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are an expert educational advisor."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            # Parse AI response
            content = response.choices[0].message.content
            recommendations_data = json.loads(content)
            
            # Build recommendation objects
            recommendations = []
            for rec_data in recommendations_data[:limit]:
                try:
                    course = Course.objects.get(id=rec_data['course_id'])
                    recommendations.append(CourseRecommendation(
                        course_id=str(course.id),
                        course_title=course.title,
                        reason=rec_data.get('reason', 'Recommended based on your interests'),
                        confidence_score=rec_data.get('confidence', 0.5)
                    ))
                except Course.DoesNotExist:
                    continue
            
            return recommendations
            
        except Exception as e:
            # Log error and fall back to rule-based
            print(f"AI recommendation error: {e}")
            return self._get_fallback_recommendations(user, limit)
    
    def _get_fallback_recommendations(
        self,
        user: User,
        limit: int
    ) -> List[CourseRecommendation]:
        """
        Get rule-based recommendations when AI is unavailable.
        
        Strategy:
        1. Same category as enrolled courses
        2. Same difficulty level
        3. Popular courses
        """
        recommendations = []
        
        # Get user's enrolled course categories
        enrolled_categories = Category.objects.filter(
            courses__enrollments__student=user
        ).distinct()
        
        # Get user's preferred level
        enrolled_levels = Enrollment.objects.filter(
            student=user
        ).values_list('course__level', flat=True)
        
        preferred_level = enrolled_levels.first() if enrolled_levels else 'beginner'
        
        # Find courses in same categories
        category_courses = Course.objects.filter(
            status='published',
            category__in=enrolled_categories
        ).exclude(
            enrollments__student=user
        ).order_by('-enrollment_count')[:limit]
        
        for course in category_courses:
            recommendations.append(CourseRecommendation(
                course_id=str(course.id),
                course_title=course.title,
                reason=f"Popular in {course.category.name if course.category else 'your interests'}",
                confidence_score=0.7
            ))
        
        # If not enough, add popular courses
        if len(recommendations) < limit:
            popular_courses = Course.objects.filter(
                status='published'
            ).exclude(
                enrollments__student=user
            ).exclude(
                id__in=[rec.course_id for rec in recommendations]
            ).order_by('-enrollment_count')[:limit - len(recommendations)]
            
            for course in popular_courses:
                recommendations.append(CourseRecommendation(
                    course_id=str(course.id),
                    course_title=course.title,
                    reason="Popular among learners",
                    confidence_score=0.5
                ))
        
        return recommendations
    
    def _build_user_context(self, user: User) -> str:
        """Build context string for AI based on user data."""
        context_parts = [
            f"Role: {user.role}",
            f"Member since: {user.date_joined.strftime('%Y-%m-%d')}",
        ]
        
        # Add enrolled courses
        enrollments = Enrollment.objects.filter(student=user).select_related('course')
        if enrollments:
            context_parts.append("\nEnrolled Courses:")
            for enrollment in enrollments:
                context_parts.append(
                    f"- {enrollment.course.title} ({enrollment.progress_percentage}% complete)"
                )
        
        # Add completed categories
        completed_categories = Category.objects.filter(
            courses__enrollments__student=user,
            courses__enrollments__status='completed'
        ).distinct()
        
        if completed_categories:
            context_parts.append(f"\nCompleted Categories: {', '.join(c.name for c in completed_categories)}")
        
        return "\n".join(context_parts)
    
    def generate_learning_path(
        self,
        user: User,
        goal: str,
        timeframe_weeks: int = 12
    ) -> Dict:
        """
        Generate a personalized learning path for a user.
        
        Args:
            user: The user to create path for
            goal: Learning goal (e.g., "Become a Python developer")
            timeframe_weeks: Number of weeks to complete
        """
        if not self.is_available():
            return {
                'error': 'AI service not available',
                'fallback': True,
                'message': 'Please configure OPENAI_API_KEY or GOOGLE_AI_API_KEY in your .env file'
            }
        
        try:
            prompt = f"""Create a learning path for a student with the following goal:

Goal: {goal}
Timeframe: {timeframe_weeks} weeks
User Role: {user.role}

Provide a structured learning path with:
1. Weekly milestones
2. Suggested courses or topics
3. Estimated time commitment per week
4. Key skills to develop

Respond in JSON format:
{{
    "title": "Learning Path Title",
    "description": "Brief description",
    "weeks": [
        {{
            "week": 1,
            "focus": "Main topic for this week",
            "tasks": ["Task 1", "Task 2"],
            "estimated_hours": 5
        }}
    ],
    "recommended_courses": ["Course 1", "Course 2"]
}}
"""
            
            response = self.client.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are an expert curriculum designer."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1000
            )
            
            content = response.choices[0].message.content
            return json.loads(content)
            
        except Exception as e:
            return {
                'error': str(e),
                'fallback': True
            }
    
    def summarize_content(self, content: str, max_length: int = 200) -> str:
        """Summarize course content using AI."""
        if not self.is_available():
            return content[:max_length] + "..." if len(content) > max_length else content
        
        try:
            response = self.client.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "Summarize educational content concisely."},
                    {"role": "user", "content": f"Summarize this in {max_length} characters:\n\n{content}"}
                ],
                temperature=0.5,
                max_tokens=150
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception:
            return content[:max_length] + "..." if len(content) > max_length else content


# Singleton instance
ai_service = AIService()
