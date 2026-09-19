# Railway production deployment

1. Push this repository to GitHub and create a Railway project from it.
2. Add a Railway **PostgreSQL** service. In the web service, set `DATABASE_URL` to the PostgreSQL service's `DATABASE_URL` reference.
3. In Railway, attach a persistent volume to the web service at `/data`. Media is stored in `/data/media` and pre-deploy PostgreSQL backups in `/data/backups`. Volumes are attached in the Railway dashboard, not through `railway.toml`.
4. Set `SECRET_KEY` (a new random value of 50+ characters), `ALLOWED_HOSTS` (your Railway and custom hostnames), and `CSRF_TRUSTED_ORIGINS` (their complete `https://` origins).
5. Keep `DEBUG=False`, `DATA_DELETION_PROTECTION=True`, and `DATABASE_BACKUP_ON_DEPLOY=true`.

Every startup makes a PostgreSQL backup before guarded migrations. On an initialized database, `safe_migrate` refuses migrations that remove models or fields, execute SQL, or run arbitrary data code. Django-level hard deletes are blocked in production.

The PostgreSQL owner can still change records through direct database access. Keep Railway credentials private; for a stricter boundary, use a separate restricted application role and keep the owner credentials only for migrations and backups.
