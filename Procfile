# Railway Procfile - ensure migrations run and admin user is created
web: chmod +x start.sh && ./start.sh
release: python manage.py migrate --noinput && python create_admin_railway.py