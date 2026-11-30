release: python manage.py migrate --noinput && python manage.py seed_shop
web: gunicorn hakimi.wsgi --workers 3 --timeout 60
