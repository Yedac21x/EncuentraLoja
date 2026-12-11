web: python manage.py migrate --noinput && python manage.py ensure_categories && python manage.py ensure_roles && gunicorn encuentraloja.wsgi:application --bind 0.0.0.0:$PORT --log-file -
