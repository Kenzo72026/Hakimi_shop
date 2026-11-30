#!/usr/bin/env bash
# Script de build pour l'hébergeur (Render)
set -o errexit
pip install -r requirements.txt
python manage.py optimize_images
python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py seed_shop
# compte administrateur créé au premier déploiement (variables DJANGO_SUPERUSER_*)
if [ -n "$DJANGO_SUPERUSER_USERNAME" ]; then
  python manage.py createsuperuser --noinput || true
fi
