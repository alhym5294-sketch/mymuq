# 🚀 Deployment Checklist - دلال

## ✅ Pre-Deployment Checklist

### 1. Environment Variables
- [ ] `SECRET_KEY` - Generate strong key: `python -c "import secrets; print(secrets.token_urlsafe(50))"`
- [ ] `DATABASE_URL` - PostgreSQL connection string (use Railway reference: `${{Postgres.DATABASE_URL}}`)
- [ ] `ALLOWED_HOSTS` - Railway domain + custom domain
- [ ] `DEBUG` - Set to `False`
- [ ] `CSRF_TRUSTED_ORIGINS` - HTTPS origins
- [ ] `DJANGO_SUPERUSER_USERNAME` - Admin username
- [ ] `DJANGO_SUPERUSER_PASSWORD` - Strong password
- [ ] `DJANGO_SUPERUSER_EMAIL` - Admin email

### 2. Railway Configuration
- [ ] PostgreSQL service added
- [ ] DATABASE_URL linked to PostgreSQL service
- [ ] Health check path: `/health/`
- [ ] Build command: Auto-detected from Dockerfile
- [ ] Start command: `/app/entrypoint.sh`
- [ ] Port: Railway PORT (auto)

### 3. Database
- [ ] Migrations are up to date
- [ ] No pending model changes
- [ ] AUTO_APPLY_MIGRATIONS = true (for Railway)
- [ ] DATABASE_BACKUP_ON_DEPLOY = true (recommended)

### 4. Static & Media Files
- [ ] `collectstatic` runs successfully
- [ ] WhiteNoise middleware configured
- [ ] Media volume mounted (Railway Volume: `/data/media`)

### 5. Security
- [ ] DEBUG = False
- [ ] SECRET_KEY is strong (50+ chars)
- [ ] SECURE_SSL_REDIRECT = True
- [ ] SESSION_COOKIE_SECURE = True
- [ ] CSRF_COOKIE_SECURE = True
- [ ] ALLOWED_HOSTS properly set
- [ ] CSRF_TRUSTED_ORIGINS set

### 6. Application Health
- [ ] `/health/` endpoint returns `{"status": "healthy"}`
- [ ] Database connection successful
- [ ] No startup errors
- [ ] Admin panel accessible

---

## 🏃 Local Development Setup

```bash
# 1. Navigate to project
cd moq-main

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy environment file
copy .env.example .env
# Edit .env with your local settings

# 5. Run migrations
python manage.py migrate

# 6. Create superuser
python manage.py createsuperuser

# 7. Run development server
python manage.py runserver
```

Visit: http://localhost:8000

---

## 🚀 Railway Deployment

### Step 1: Push to GitHub
```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git branch -M main
git push -u origin main
```

### Step 2: Create Railway Project
1. Go to [railway.app](https://railway.app)
2. Click "New Project" → "Deploy from GitHub repo"
3. Select your repository
4. Railway will auto-detect Dockerfile

### Step 3: Add PostgreSQL
1. In Railway project, click "+ New"
2. Select "Database → Add PostgreSQL"
3. Wait for database to be created

### Step 4: Configure Environment Variables
In your Railway app → Variables tab:

**Required Variables:**
```
DATABASE_URL=${{Postgres.DATABASE_URL}}
SECRET_KEY=<generate-with-python-secrets>
ALLOWED_HOSTS=your-app.up.railway.app
DEBUG=False
DJANGO_SUPERUSER_USERNAME=admin
DJANGO_SUPERUSER_PASSWORD=<strong-password>
DJANGO_SUPERUSER_EMAIL=admin@yourdomain.com
```

**Optional Variables:**
```
RAILWAY_PUBLIC_DOMAIN=${{RAILWAY_PUBLIC_DOMAIN}}
CUSTOM_DOMAIN=yourdomain.com
CSRF_TRUSTED_ORIGINS=https://your-app.up.railway.app
AUTO_APPLY_MIGRATIONS=true
DATABASE_BACKUP_ON_DEPLOY=true
DATABASE_BACKUP_REQUIRED=false
USE_WEBSOCKETS=False
GUNICORN_WORKERS=2
GUNICORN_THREADS=4
```

### Step 5: Deploy
- Railway will auto-deploy on push
- Monitor logs in "Deployments" tab
- Health check: `https://your-app.up.railway.app/health/`

---

## 🔍 Troubleshooting

### Issue: ALLOWED_HOSTS error
**Solution:** Add Railway domain to ALLOWED_HOSTS variable

### Issue: Static files not loading
**Solution:** Ensure collectstatic runs in entrypoint.sh

### Issue: Database connection failed
**Solution:** Check DATABASE_URL is linked to PostgreSQL service

### Issue: Migrations failed
**Solution:** Run `railway run python manage.py migrate` manually

### Issue: 502 Bad Gateway
**Solution:** Check app is binding to 0.0.0.0:PORT (not localhost)

---

## 📊 Monitoring

### Health Check
```
https://your-app.up.railway.app/health/
```

Expected response:
```json
{
  "status": "healthy",
  "database": {
    "status": "connected",
    "engine": "postgresql",
    "name": "database"
  }
}
```

### Admin Panel
```
https://your-app.up.railway.app/admin/
```

---

## 🔐 Security Notes

- Never commit `.env` file
- Never commit `db.sqlite3`
- Always use strong SECRET_KEY in production
- Change default admin password immediately
- Enable HTTPS in production
- Use Railway's managed PostgreSQL (not SQLite in production)
