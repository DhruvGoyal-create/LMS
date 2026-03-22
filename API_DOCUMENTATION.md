# LMS API Documentation

## Base URL
```
/api/
```

## Authentication

The API uses JWT (JSON Web Token) authentication.

### Login
```http
POST /api/auth/login/
```

**Request Body:**
```json
{
    "email": "user@example.com",
    "password": "yourpassword"
}
```

**Response:**
```json
{
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "access": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

### Register
```http
POST /api/auth/register/
```

**Request Body:**
```json
{
    "email": "user@example.com",
    "username": "username",
    "first_name": "John",
    "last_name": "Doe",
    "password": "securepassword123",
    "password_confirm": "securepassword123",
    "role": "student"
}
```

**Response:**
```json
{
    "user": {
        "id": "uuid",
        "email": "user@example.com",
        "username": "username",
        "first_name": "John",
        "last_name": "Doe",
        "role": "student"
    },
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "access": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

### Refresh Token
```http
POST /api/auth/refresh/
```

**Request Body:**
```json
{
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

### Get Current User
```http
GET /api/auth/me/
Authorization: Bearer <access_token>
```

**Response:**
```json
{
    "id": "uuid",
    "email": "user@example.com",
    "username": "username",
    "first_name": "John",
    "last_name": "Doe",
    "full_name": "John Doe",
    "role": "student",
    "avatar": null,
    "bio": "",
    "phone_number": "",
    "is_verified": false,
    "date_joined": "2024-01-01T00:00:00Z"
}
```

## Users

### List Users (Admin Only)
```http
GET /api/users/
Authorization: Bearer <access_token>
```

**Query Parameters:**
- `role`: Filter by role (student, instructor, admin)
- `is_active`: Filter by active status
- `search`: Search by email, username, or name

### Get User Details
```http
GET /api/users/{id}/
Authorization: Bearer <access_token>
```

## Courses

### List Courses
```http
GET /api/courses/
```

**Query Parameters:**
- `category`: Filter by category slug
- `level`: Filter by level (beginner, intermediate, advanced)
- `is_featured`: Filter featured courses
- `search`: Search by title or description
- `ordering`: Order by field (-created_at, price, rating_average)

**Response:**
```json
{
    "count": 100,
    "next": "http://api.example.com/api/courses/?page=2",
    "previous": null,
    "results": [
        {
            "id": "uuid",
            "title": "Python Programming",
            "slug": "python-programming",
            "short_description": "Learn Python from scratch",
            "thumbnail": "http://example.com/media/...",
            "instructor_name": "John Doe",
            "category_name": "Programming",
            "level": "beginner",
            "duration_hours": "20.00",
            "price": "49.99",
            "rating_average": "4.5",
            "rating_count": 120,
            "enrollment_count": 500,
            "is_enrolled": false
        }
    ]
}
```

### Get Course Details
```http
GET /api/courses/{slug}/
```

**Response:**
```json
{
    "id": "uuid",
    "title": "Python Programming",
    "slug": "python-programming",
    "description": "Full course description...",
    "short_description": "Learn Python from scratch",
    "thumbnail": "http://example.com/media/...",
    "trailer_video": "https://youtube.com/...",
    "instructor": {
        "id": "uuid",
        "email": "instructor@example.com",
        "full_name": "John Doe"
    },
    "category": {
        "id": "uuid",
        "name": "Programming",
        "slug": "programming"
    },
    "level": "beginner",
    "status": "published",
    "duration_hours": "20.00",
    "price": "49.99",
    "requirements": "Basic computer knowledge",
    "objectives": "Learn Python programming",
    "rating_average": "4.5",
    "rating_count": 120,
    "enrollment_count": 500,
    "is_enrolled": true,
    "enrollment": {
        "id": "uuid",
        "status": "active",
        "progress_percentage": "45.00"
    },
    "modules": [
        {
            "id": "uuid",
            "title": "Getting Started",
            "order": 1,
            "lessons": [
                {
                    "id": "uuid",
                    "title": "Introduction",
                    "lesson_type": "video",
                    "duration_minutes": 15,
                    "is_completed": false
                }
            ]
        }
    ]
}
```

### Create Course (Instructor Only)
```http
POST /api/courses/
Authorization: Bearer <access_token>
Content-Type: application/json

{
    "title": "New Course",
    "slug": "new-course",
    "description": "Course description",
    "short_description": "Short description",
    "category": "uuid",
    "level": "beginner",
    "duration_hours": "10.00",
    "price": "29.99",
    "requirements": "Requirements...",
    "objectives": "Objectives..."
}
```

### Enroll in Course
```http
POST /api/courses/{slug}/enroll/
Authorization: Bearer <access_token>
```

## Enrollments

### List My Enrollments
```http
GET /api/enrollments/
Authorization: Bearer <access_token>
```

**Response:**
```json
{
    "count": 5,
    "results": [
        {
            "id": "uuid",
            "course_title": "Python Programming",
            "course_thumbnail": "http://example.com/media/...",
            "status": "active",
            "progress_percentage": "45.00",
            "enrolled_at": "2024-01-01T00:00:00Z",
            "completed_at": null
        }
    ]
}
```

## Resources

### List Resources
```http
GET /api/resources/
Authorization: Bearer <access_token>
```

**Query Parameters:**
- `course`: Filter by course ID
- `resource_type`: Filter by type (pdf, video, audio, etc.)

### Upload Resource (Instructor Only)
```http
POST /api/resources/
Authorization: Bearer <access_token>
Content-Type: multipart/form-data

{
    "title": "Lecture Notes",
    "description": "PDF notes for lecture 1",
    "course": "uuid",
    "lesson": "uuid",
    "resource_type": "pdf",
    "file": <file>,
    "is_downloadable": true
}
```

## Progress

### List My Progress
```http
GET /api/progress/
Authorization: Bearer <access_token>
```

### Update Progress
```http
POST /api/progress/
Authorization: Bearer <access_token>
Content-Type: application/json

{
    "enrollment": "uuid",
    "lesson": "uuid",
    "status": "completed",
    "completion_percentage": "100.00",
    "time_spent_minutes": 30
}
```

### Mark Lesson Complete
```http
POST /api/progress/{id}/complete/
Authorization: Bearer <access_token>
```

## Dashboard

### Get Dashboard Stats
```http
GET /api/dashboard/stats/
Authorization: Bearer <access_token>
```

**Student Response:**
```json
{
    "enrolled_courses": 5,
    "completed_courses": 2,
    "in_progress_courses": 3,
    "total_learning_hours": 45.5,
    "average_progress": 65.5,
    "certificates_earned": 2,
    "recent_activities": [
        {
            "id": "uuid",
            "activity_type": "course_enroll",
            "description": "Enrolled in Python Programming",
            "created_at": "2024-01-01T00:00:00Z"
        }
    ]
}
```

**Instructor Response:**
```json
{
    "total_courses": 10,
    "total_students": 500,
    "total_revenue": 15000.00,
    "average_rating": 4.5,
    "recent_activities": []
}
```

### Get My Courses
```http
GET /api/dashboard/my-courses/
Authorization: Bearer <access_token>
```

### Get Activity Log
```http
GET /api/dashboard/activity/
Authorization: Bearer <access_token>
```

## Categories

### List Categories
```http
GET /api/categories/
```

**Response:**
```json
[
    {
        "id": "uuid",
        "name": "Programming",
        "slug": "programming",
        "description": "Programming courses",
        "course_count": 50
    }
]
```

## Error Responses

### 400 Bad Request
```json
{
    "field_name": ["Error message"]
}
```

### 401 Unauthorized
```json
{
    "detail": "Authentication credentials were not provided."
}
```

### 403 Forbidden
```json
{
    "detail": "You do not have permission to perform this action."
}
```

### 404 Not Found
```json
{
    "detail": "Not found."
}
```

## Rate Limiting

- Anonymous users: 100 requests per day
- Authenticated users: 1000 requests per day

## Pagination

List endpoints support pagination with the following query parameters:
- `page`: Page number (default: 1)
- `page_size`: Items per page (default: 20, max: 100)

Example:
```
GET /api/courses/?page=2&page_size=50
```
