#!/usr/bin/env bash
# Render Build Script for Django Backend
# Exit immediately if a command exits with a non-zero status
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt

# Collect static files with WhiteNoise manifest compression
python manage.py collectstatic --no-input

# Verify no un-generated model migrations exist, then apply migrations to PostgreSQL
python manage.py makemigrations --check --dry-run
python manage.py migrate --no-input
python manage.py create_admin