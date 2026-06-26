# Learning Management System (LMS)

A production-ready Learning Management System built with Django and PostgreSQL.

## Features

- **User Management**: Role-based authentication (Student, Instructor, Admin)
- **Course Management**: Create, update, and manage courses with modules and lessons
- **Enrollment System**: Students can enroll in courses and track progress
- **Resource Management**: Upload and manage course materials (PDF, video, links)
- **Progress Tracking**: Track completion percentage for each course
- **Activity Logging**: Monitor user activities
- **RESTful API**: Complete API with JWT authentication
- **Dashboard**: Personalized dashboards for students and instructors

## Tech Stack

- **Backend**: Django 4.2+, Django REST Framework
- **Database**: PostgreSQL
- **Authentication**: JWT (JSON Web Tokens)
- **Task Queue**: Celery + Redis
- **Frontend**: Django Templates + Bootstrap 5
- **Documentation**: drf-spectacular (OpenAPI/Swagger)

## Project Structure

```
LMS/
├── apps/
│   ├── users/          # User management and authentication
│   ├── courses/        # Course, module, lesson, enrollment models
│   ├── resources/      # Resources, progress tracking, announcements
│   ├── dashboard/      # Dashboard views and templates
│   └── api/            # REST API serializers, views, permissions
├── lms_project/        # Django project settings
├── templates/          # HTML templates
├── static/             # CSS, JS, images
├── media/              # User-uploaded files
├── requirements.txt    # Python dependencies
└── manage.py          # Django management script
```

## Quick Start

### Prerequisites

- Python 3.9+
- PostgreSQL 12+
- Redis (for Celery)

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd LMS
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create PostgreSQL database:
```bash
createdb lms_db
```

5. Copy environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

6. Run migrations:
```bash
python manage.py migrate
```

7. Create superuser:
```bash
python manage.py createsuperuser
```

8. Collect static files:
```bash
python manage.py collectstatic
```

9. Run the development server:
```bash
python manage.py runserver
```

10. Start Celery worker (in another terminal):
```bash
celery -A lms_project worker -l info
```

Access the application at `http://127.0.0.1:8000/`

## API Documentation

- Swagger UI: `http://127.0.0.1:8000/api/docs/`
- ReDoc: `http://127.0.0.1:8000/api/redoc/`
- API Schema: `http://127.0.0.1:8000/api/schema/`

See [API_DOCUMENTATION.md](API_DOCUMENTATION.md) for detailed API reference.

## User Roles

### Student
- Browse and enroll in courses
- Access course content
- Track learning progress
- Download resources
- Rate and review courses

### Instructor
- Create and manage courses
- Upload resources
- View student progress
- Manage course content
- View course statistics

### Admin
- Manage all users
- Manage all courses
- View system statistics
- Moderate content
- Configure system settings

## Database Schema

### Core Models

- **User**: Custom user model with roles
- **Course**: Course information with instructor
- **Module**: Course sections
- **Lesson**: Individual learning units
- **Enrollment**: Student course enrollments
- **Resource**: Course materials
- **Progress**: Lesson completion tracking
- **ActivityLog**: User activity tracking

## Celery Tasks

- `send_course_enrollment_email`: Send email on enrollment
- `send_course_completion_email`: Send email on course completion
- `cleanup_old_activity_logs`: Clean up old logs
- `update_course_statistics`: Update course stats

## Environment Variables

```env
DEBUG=True
SECRET_KEY=your-secret-key
ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=lms_db
DB_USER=lms_user
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=5432

REDIS_URL=redis://localhost:6379/0

EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
```

## Deployment

### Production Checklist

1. Set `DEBUG=False` in `.env`
2. Generate new `SECRET_KEY`
3. Configure proper `ALLOWED_HOSTS`
4. Set up PostgreSQL database
5. Configure email backend
6. Set up Redis for Celery
7. Configure static files storage (AWS S3 or similar)
8. Set up SSL certificate
9. Configure gunicorn
10. Set up nginx reverse proxy

### Docker Deployment (Optional)

```bash
docker-compose up -d
```

## Testing

```bash
# Run tests
python manage.py test

# Run with coverage
coverage run manage.py test
coverage report
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For support, email support@lms.com or open an issue on GitHub.
test change
