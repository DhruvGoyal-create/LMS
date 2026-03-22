.PHONY: help install migrate run test lint docker-build docker-up docker-down celery

help:
	@echo "Available commands:"
	@echo "  install      - Install Python dependencies"
	@echo "  migrate      - Run Django migrations"
	@echo "  run          - Run development server"
	@echo "  test         - Run tests"
	@echo "  lint         - Run linting"
	@echo "  docker-build - Build Docker images"
	@echo "  docker-up    - Start Docker containers"
	@echo "  docker-down  - Stop Docker containers"
	@echo "  celery       - Start Celery worker"

install:
	pip install -r requirements.txt

migrate:
	python manage.py migrate

migrations:
	python manage.py makemigrations

run:
	python manage.py runserver

test:
	python manage.py test

createsuperuser:
	python manage.py createsuperuser

collectstatic:
	python manage.py collectstatic --noinput

shell:
	python manage.py shell

dbshell:
	python manage.py dbshell

celery:
	celery -A lms_project worker -l info

celery-beat:
	celery -A lms_project beat -l info

docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .pytest_cache .coverage htmlcov
