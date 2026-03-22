# LMS Architecture Documentation

## A. Updated Project Structure

```
LMS/
├── apps/
│   ├── __init__.py
│   ├── api/                    # REST API endpoints
│   │   ├── urls.py            # API routes (/api/)
│   │   ├── views.py           # API views with JWT auth
│   │   ├── serializers.py     # DRF serializers
│   │   └── permissions.py     # Custom permissions
│   ├── courses/               # Course management
│   │   ├── models.py          # Course, Module, Lesson, Enrollment, Review
│   │   ├── admin.py
│   │   └── signals.py
│   ├── dashboard/             # Dashboard UI
│   │   ├── urls.py            # Dashboard routes
│   │   └── views.py           # Dashboard views
│   ├── resources/             # Learning resources
│   │   ├── models.py          # Resource, Progress, Bookmark, Note, LearningAnalytics
│   │   └── tasks.py           # Celery tasks
│   ├── services/              # Business logic layer
│   │   ├── __init__.py
│   │   ├── course_service.py  # Course business logic
│   │   ├── notification_service.py  # Email notifications
│   │   └── ai_service.py      # AI-powered recommendations
│   └── users/                 # User management
│       ├── models.py          # User, ActivityLog, Notification
│       ├── views.py           # Auth UI views
│       └── urls.py            # Auth routes
├── lms_project/               # Django settings
│   ├── settings.py
│   ├── urls.py               # Main URL router
│   └── celery_app.py         # Celery configuration
├── templates/                 # HTML templates
│   ├── base.html
│   ├── users/                # Auth templates
│   │   ├── login.html
│   │   ├── register.html
│   │   └── landing.html
│   └── dashboard/            # Dashboard templates
│       ├── dashboard.html
│       ├── course_explore.html
│       └── notifications.html
├── static/                    # Static assets
│   ├── css/main.css
│   └── js/api.js             # Reusable API client
├── logs/                      # Application logs
├── requirements.txt
├── docker-compose.yml
└── .env.example              # Environment variables template
```

---

## B. Django Models (Production-Ready)

### 1. User Model (`apps/users/models.py`)

```python
class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom User model with role-based access control.
    
    Roles:
    - student: Can enroll in courses, track progress
    - instructor: Can create and manage courses
    - admin: Full system access
    """
    id = UUIDField(primary_key=True)
    email = EmailField(unique=True)  # Primary identifier
    username = CharField(unique=True)
    first_name, last_name = CharField(max_length=150)
    
    role = CharField(choices=['student', 'instructor', 'admin'])
    avatar = ImageField(upload_to='avatars/')
    bio = TextField()
    
    is_staff, is_active, is_verified = BooleanField()
    date_joined, last_login, updated_at = DateTimeField()
    
    # Indexes for performance
    class Meta:
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['role']),
        ]
```

### 2. Course Models (`apps/courses/models.py`)

```python
class Course(models.Model):
    """
    Main learning unit.
    
    Relationships:
    - instructor: ForeignKey to User
    - category: ForeignKey to Category
    - modules: Reverse FK from Module
    - enrollments: Reverse FK from Enrollment
    """
    id = UUIDField(primary_key=True)
    title, slug, description = CharField/SlugField/TextField
    instructor = ForeignKey(User, limit_choices_to={'role': 'instructor'})
    category = ForeignKey(Category, on_delete=SET_NULL)
    
    level = CharField(choices=['beginner', 'intermediate', 'advanced'])
    status = CharField(choices=['draft', 'published', 'archived'])
    
    duration_hours, price = DecimalField()
    enrollment_count, rating_average = IntegerField/DecimalField
    
    # Performance indexes
    class Meta:
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['category', 'status']),
            models.Index(fields=['is_featured', '-created_at']),
        ]

class Enrollment(models.Model):
    """
    Student enrollment in a course.
    
    Unique constraint: One enrollment per student per course.
    """
    student = ForeignKey(User, limit_choices_to={'role': 'student'})
    course = ForeignKey(Course)
    status = CharField(choices=['active', 'completed', 'dropped'])
    progress_percentage = DecimalField(0-100)
    enrolled_at, completed_at, last_accessed_at = DateTimeField()
    
    class Meta:
        unique_together = ['student', 'course']

class Module(models.Model):
    """Course section containing lessons."""
    course = ForeignKey(Course, related_name='modules')
    title, description = CharField/TextField
    order = PositiveIntegerField()
    
    class Meta:
        unique_together = ['course', 'order']

class Lesson(models.Model):
    """Individual learning unit."""
    module = ForeignKey(Module, related_name='lessons')
    title, content = CharField/TextField
    lesson_type = CharField(choices=['video', 'text', 'quiz', 'assignment'])
    order = PositiveIntegerField()
    video_url = URLField()
    is_free_preview = BooleanField()
```

### 3. Resource & Progress Models (`apps/resources/models.py`)

```python
class Resource(models.Model):
    """Course materials (PDF, video, links)."""
    course = ForeignKey(Course, related_name='resources')
    lesson = ForeignKey(Lesson, null=True)
    resource_type = CharField(choices=['pdf', 'video', 'audio', 'link'])
    file = FileField(upload_to='resources/%Y/%m/')
    external_url = URLField()

class Progress(models.Model):
    """
    Track lesson completion per enrollment.
    
    Unique constraint: One progress record per enrollment per lesson.
    """
    enrollment = ForeignKey(Enrollment, related_name='progress_records')
    lesson = ForeignKey(Lesson, related_name='progress_records')
    status = CharField(choices=['not_started', 'in_progress', 'completed'])
    time_spent_minutes = PositiveIntegerField()
    notes = TextField()  # Student notes for this lesson

class Bookmark(models.Model):
    """User bookmarks for lessons/resources."""
    user = ForeignKey(User, related_name='bookmarks')
    lesson = ForeignKey(Lesson, null=True)
    resource = ForeignKey(Resource, null=True)
    note = TextField()

class Note(models.Model):
    """User notes with video timestamp support."""
    user = ForeignKey(User, related_name='notes')
    lesson = ForeignKey(Lesson, related_name='user_notes')
    content = TextField()
    timestamp_seconds = PositiveIntegerField()  # For video notes
    is_private = BooleanField(default=True)

class LearningAnalytics(models.Model):
    """Aggregated learning statistics per user."""
    user = OneToOneField(User, related_name='learning_analytics')
    
    # Time tracking
    total_time_spent_minutes = PositiveIntegerField(default=0)
    daily_streak = PositiveIntegerField(default=0)
    last_study_date = DateField()
    
    # Metrics
    courses_completed = PositiveIntegerField(default=0)
    lessons_completed = PositiveIntegerField(default=0)
    quizzes_taken, average_quiz_score = IntegerField/DecimalField
    
    # AI tracking
    recommendations_clicked = PositiveIntegerField(default=0)
    recommendations_converted = PositiveIntegerField(default=0)
```

### 4. Notification Model (`apps/users/models.py`)

```python
class Notification(models.Model):
    """User notification system."""
    user = ForeignKey(User, related_name='notifications')
    notification_type = CharField(choices=[
        'course_update', 'new_course', 'assignment_due',
        'course_completed', 'enrollment_confirmed', 'achievement'
    ])
    title, message = CharField/TextField
    course = ForeignKey(Course, null=True)  # Optional link
    is_read, is_important = BooleanField()
    created_at, read_at = DateTimeField()
```

---

## C. API Endpoints Design

### Authentication Endpoints

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/api/auth/register/` | User registration | Public |
| POST | `/api/auth/login/` | JWT token obtain | Public |
| POST | `/api/auth/refresh/` | JWT token refresh | Public |
| POST | `/api/auth/logout/` | Token blacklist | JWT |
| GET | `/api/auth/me/` | Current user info | JWT |
| POST | `/api/auth/change-password/` | Password change | JWT |

### Dashboard Endpoints

| Method | Endpoint | Description | Query Params |
|--------|----------|-------------|--------------|
| GET | `/api/dashboard/` | Complete dashboard data | course_status, category |
| GET | `/api/dashboard/stats/` | User statistics | - |
| GET | `/api/dashboard/activity/` | Recent activity | page, per_page |
| GET | `/api/dashboard/my-courses/` | Enrolled courses | status, category, page, per_page |

### Course Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/courses/` | List all courses |
| POST | `/api/courses/` | Create course (instructor) |
| GET | `/api/courses/{id}/` | Course detail |
| PUT | `/api/courses/{id}/` | Update course |
| DELETE | `/api/courses/{id}/` | Delete course |
| POST | `/api/courses/{id}/enroll/` | Enroll in course |
| GET | `/api/courses/{id}/modules/` | List modules |
| GET | `/api/courses/{id}/reviews/` | Course reviews |

### Response Format

```json
{
    "results": [...],
    "pagination": {
        "page": 1,
        "per_page": 10,
        "total": 100,
        "total_pages": 10
    }
}
```

---

## D. Dashboard UI Structure

### Layout Components

```
Dashboard Layout (Coursera-style)
├── Sidebar (Fixed, 250px)
│   ├── Logo
│   ├── Navigation
│   │   ├── Dashboard
│   │   ├── Explore
│   │   ├── My Courses
│   │   ├── Notifications
│   │   └── Profile
│   └── User Info
├── Main Content
│   ├── Header
│   │   ├── Search
│   │   └── User Menu
│   ├── Stats Cards (4 columns)
│   ├── Continue Learning Section
│   ├── My Courses Section
│   ├── Recommended Courses (AI)
│   └── Recent Activity
```

### Key Features

1. **Continue Learning**: Shows 3 most recently accessed courses with progress
2. **My Courses**: Filterable grid with category/status filters
3. **AI Recommendations**: Personalized suggestions with confidence scores
4. **Real-time Updates**: Dashboard data loaded via `/api/dashboard/`

---

## E. AI Integration Setup

### Configuration

1. **Environment Variables** (`.env` file):

```bash
# OpenAI Configuration
OPENAI_API_KEY=sk-your-openai-api-key-here

# OR Google AI Studio
GOOGLE_AI_API_KEY=your-google-ai-key-here

# Fallback mode works without API keys
```

2. **Secure API Key Handling**:

```python
# apps/services/ai_service.py
import os
from django.conf import settings

class AIService:
    def __init__(self):
        # Try settings first, then environment
        openai_key = getattr(settings, 'OPENAI_API_KEY', None) \
                     or os.getenv('OPENAI_API_KEY')
        
        if openai_key:
            self.provider = 'openai'
            openai.api_key = openai_key
        else:
            self.provider = 'fallback'  # Rule-based recommendations
```

3. **Qoder/Agent Prompt for API Keys**:

```
To enable AI-powered recommendations, please provide one of the following:

1. OpenAI API Key (recommended): sk-...
2. Google AI Studio API Key: ...

These will be securely stored in your .env file and never committed to version control.

If you don't have an API key, the system will use rule-based recommendations instead.
```

### AI Features

| Feature | Description | Fallback |
|---------|-------------|----------|
| Course Recommendations | AI analyzes user history and suggests courses | Popular courses in same category |
| Learning Path Generation | Creates personalized study plans | Standard curriculum paths |
| Content Summarization | Summarizes course descriptions | Truncated text |

---

## F. Authentication Strategy

### JWT-Based Authentication (Selected)

**Why JWT over Session-based:**
- Stateless - scales better horizontally
- Works with mobile apps and SPAs
- Token expiration built-in
- No server-side session storage

### Implementation

```python
# settings.py
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
}
```

### Token Flow

```
1. User logs in via POST /api/auth/login/
2. Server returns {access_token, refresh_token}
3. Client stores tokens in localStorage
4. Client sends access_token in Authorization header
5. When access_token expires, use refresh_token to get new one
6. On logout, blacklist the refresh_token
```

### Frontend Token Management

```javascript
// static/js/api.js
class ApiClient {
    async request(endpoint, options = {}) {
        const token = localStorage.getItem('access_token');
        
        const response = await fetch(url, {
            headers: {
                'Authorization': `Bearer ${token}`,
                ...options.headers
            }
        });
        
        if (response.status === 401) {
            // Token expired, try refresh
            await this.refreshToken();
            return this.request(endpoint, options);  // Retry
        }
    }
}
```

### Protected Routes

```python
# API views
class DashboardDataView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Only accessible with valid JWT
        ...
```

---

## G. Service Layer Architecture

### Design Principle: "Fat Services, Thin Views"

```python
# BAD: Business logic in view
class EnrollView(APIView):
    def post(self, request, course_id):
        course = Course.objects.get(id=course_id)
        enrollment = Enrollment.objects.create(
            student=request.user,
            course=course
        )
        # Send email
        send_mail(...)
        # Update analytics
        analytics = LearningAnalytics.objects.get(user=request.user)
        analytics.enrolled_courses += 1
        analytics.save()
        return Response({'status': 'enrolled'})

# GOOD: Business logic in service
class EnrollView(APIView):
    def post(self, request, course_id):
        result = CourseService.enroll_student(
            student=request.user,
            course_id=course_id
        )
        return Response(result)
```

### Services

| Service | Responsibility |
|---------|---------------|
| CourseService | Enrollment, progress tracking, search |
| NotificationService | Email notifications |
| AIService | Recommendations, learning paths |

---

## H. Step-by-Step Implementation Summary

### Phase 1: Database Enhancement
1. ✅ Added Bookmark model for saving lessons/resources
2. ✅ Added Note model with video timestamp support
3. ✅ Added LearningAnalytics model for tracking
4. ✅ Added Notification model for user alerts

### Phase 2: AI Integration
1. ✅ Created AIService with OpenAI/Google support
2. ✅ Implemented course recommendations (AI + fallback)
3. ✅ Added learning path generation
4. ✅ Secure API key handling via environment variables

### Phase 3: API Enhancement
1. ✅ Created comprehensive `/api/dashboard/` endpoint
2. ✅ Added filtering (status, category) to course endpoints
3. ✅ Implemented pagination for all list endpoints
4. ✅ Added AI recommendations to dashboard response

### Phase 4: Frontend Updates
1. ✅ Dashboard loads data via API
2. ✅ AI recommendations rendered dynamically
3. ✅ Continue learning section with progress
4. ✅ Filter bar for course filtering

### Phase 5: Authentication
1. ✅ JWT-based authentication confirmed
2. ✅ Token refresh handling in API client
3. ✅ Protected routes working
4. ✅ Consistent auth across UI and API

---

## I. Production Deployment Checklist

### Security
- [ ] Set `DEBUG=False` in production
- [ ] Use HTTPS only
- [ ] Configure secure cookie settings
- [ ] Set strong `SECRET_KEY`
- [ ] Add rate limiting to API
- [ ] Configure CORS properly

### Performance
- [ ] Enable Django caching (Redis)
- [ ] Use CDN for static files
- [ ] Database connection pooling
- [ ] Enable Gzip compression

### Monitoring
- [ ] Set up Sentry for error tracking
- [ ] Configure logging
- [ ] Database query monitoring
- [ ] API response time tracking

### Backups
- [ ] Automated database backups
- [ ] Media file backups
- [ ] Test restore procedures
