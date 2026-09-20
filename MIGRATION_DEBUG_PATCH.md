# 🔍 Patch للتشخيص الدقيق - Migration 0248

## المشكلة المحددة

Migration 0248 يتوقف أثناء التنفيذ → Railway timeout → Restart loop

## التشخيص المطلوب

نحتاج معرفة:
1. **أين بالضبط** يتوقف Migration (CREATE TABLE? ALTER TABLE? CREATE INDEX?)
2. **هل هناك PostgreSQL locks?**
3. **كم من الوقت** يأخذ كل عملية؟

---

## ✅ Patch مؤقت لـ entrypoint.sh

### الخطوة 1: تعديل Step 7

في `entrypoint.sh` سطر ~277، **استبدل**:

```bash
# Apply migrations using safe_migrate command
if timeout 600 python manage.py safe_migrate 2>&1 | tee /tmp/migrate_output.log; then
    log_info "✓ Migrations completed successfully"
else
    MIGRATE_EXIT_CODE=$?
    log_error "✗ Migrations failed with exit code $MIGRATE_EXIT_CODE"
```

**بـ:**

```bash
# ===== DIAGNOSTIC MODE: Migration with PostgreSQL monitoring =====
log_info "🔍 DIAGNOSTIC MODE: Running migration with detailed monitoring"

# Run migration in background
python manage.py migrate properties 0248 --verbosity 3 --noinput > /tmp/migrate_output.log 2>&1 &
MIGRATE_PID=$!

log_info "Migration PID: $MIGRATE_PID"
log_info "Monitoring PostgreSQL every 10 seconds..."

# Monitor PostgreSQL while migration runs
MONITOR_COUNT=0
MAX_MONITORS=60  # 10 minutes max (60 × 10 seconds)

while kill -0 $MIGRATE_PID 2>/dev/null && [ $MONITOR_COUNT -lt $MAX_MONITORS ]; do
    MONITOR_COUNT=$((MONITOR_COUNT + 1))
    
    echo ""
    echo "========== Monitor #$MONITOR_COUNT @ $(date +%H:%M:%S) =========="
    
    # Show active PostgreSQL queries
    echo "--- Active Queries ---"
    python manage.py dbshell <<EOF 2>&1 || true
SELECT
    pid,
    usename,
    state,
    wait_event_type,
    wait_event,
    ROUND(EXTRACT(EPOCH FROM (now() - query_start))::numeric, 2) AS duration_sec,
    LEFT(query, 300) AS query
FROM pg_stat_activity
WHERE datname = current_database()
  AND state != 'idle'
  AND pid != pg_backend_pid()
ORDER BY query_start;
EOF
    
    # Show locks
    echo "--- Locks on properties_ tables ---"
    python manage.py dbshell <<EOF 2>&1 || true
SELECT
    pg_class.relname AS table_name,
    pg_locks.mode,
    pg_locks.granted,
    pg_stat_activity.state,
    ROUND(EXTRACT(EPOCH FROM (now() - pg_stat_activity.query_start))::numeric, 2) AS lock_sec
FROM pg_locks
JOIN pg_class ON pg_locks.relation = pg_class.oid
LEFT JOIN pg_stat_activity ON pg_locks.pid = pg_stat_activity.pid
WHERE pg_class.relname LIKE 'properties_%'
  AND pg_stat_activity.state IS NOT NULL
ORDER BY pg_stat_activity.query_start;
EOF
    
    # Show last 5 lines of migration output
    echo "--- Last Migration Output ---"
    tail -5 /tmp/migrate_output.log 2>/dev/null || echo "No output yet"
    
    sleep 10
done

# Wait for migration to finish
wait $MIGRATE_PID
MIGRATE_EXIT_CODE=$?

echo ""
echo "=========================================================================="
echo "Migration finished with exit code: $MIGRATE_EXIT_CODE"
echo "=========================================================================="
echo ""
echo "Full migration output:"
cat /tmp/migrate_output.log

if [ $MIGRATE_EXIT_CODE -eq 0 ]; then
    log_info "✓ Migrations completed successfully"
else
    log_error "✗ Migrations failed with exit code $MIGRATE_EXIT_CODE"
    exit 1
fi
# ===== END DIAGNOSTIC MODE =====
```

---

## 🚀 كيفية التطبيق

### Option 1: تعديل مباشر (موصى به)

```bash
# 1. افتح entrypoint.sh
# 2. ابحث عن "Apply migrations using safe_migrate"
# 3. استبدل الـ block بالكود أعلاه
# 4. Commit & Push
git add entrypoint.sh
git commit -m "🔍 Add diagnostic monitoring for migration 0248"
git push
```

### Option 2: Environment Variable للتشخيص

أضف في Railway:
```
MIGRATION_DEBUG_MODE=true
```

ثم في entrypoint.sh، أضف شرط:
```bash
if [ "${MIGRATION_DEBUG_MODE:-false}" = "true" ]; then
    # Diagnostic code here
else
    # Normal migration
fi
```

---

## 📊 ما ستحصل عليه

### في الـ Logs سترى كل 10 ثوانٍ:

```
========== Monitor #1 @ 13:47:05 ==========
--- Active Queries ---
pid  | state  | wait_event | duration | query
-----+--------+------------+----------+-------------------
1234 | active | Lock       | 45.3     | CREATE INDEX ...

--- Locks on properties_ tables ---
table_name              | mode          | granted | lock_sec
------------------------+---------------+---------+----------
properties_serviceprovider | AccessExclusiveLock | t | 45.3

--- Last Migration Output ---
Creating model Hotel...
Creating model HotelPage...
Creating model HotelBooking...
Adding index properties_hotel_governorate...
```

### سيكشف:

1. **العملية المعلقة**: `CREATE INDEX ...` أو `ALTER TABLE ...`
2. **الـ Lock**: `AccessExclusiveLock` على أي table
3. **المدة**: كم ثانية أخذت العملية
4. **wait_event**: `Lock`, `IO`, `Network`, etc.

---

## 🎯 بعد التشخيص

### إذا ظهر: **CREATE INDEX على جدول كبير**
```
Solution: تقسيم Migration - إنشاء Indexes في migration منفصل
```

### إذا ظهر: **ALTER TABLE على ServiceProvider**
```
Solution: تشغيل ALTER TABLE مع CONCURRENTLY إذا ممكن
```

### إذا ظهر: **Lock على جدول**
```
Solution: إيقاف العملية المعلقة أولاً
```

### إذا ظهر: **timeout بدون سبب واضح**
```
Solution: زيادة Railway timeout أو تقسيم Migration
```

---

## ⚠️ ملاحظة مهمة

هذا Patch **مؤقت للتشخيص فقط**.

بعد معرفة السبب:
1. أزل الـ diagnostic code
2. طبّق الحل المناسب
3. أعد entrypoint.sh للوضع الطبيعي

---

**الهدف:** معرفة السبب الحقيقي قبل أي إجراء تصحيحي 🎯
