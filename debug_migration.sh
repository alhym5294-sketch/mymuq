#!/bin/bash
# Debug migration 0248 with maximum verbosity and PostgreSQL monitoring

echo "=========================================================================="
echo "MIGRATION DEBUG - Verbosity Level 3"
echo "=========================================================================="

# Start migration with maximum verbosity
echo "[1] Starting migration with detailed output..."
python manage.py migrate properties 0248 --verbosity 3 --noinput &
MIGRATE_PID=$!

echo "[2] Migration PID: $MIGRATE_PID"
echo "[3] Monitoring PostgreSQL activity..."

# Monitor PostgreSQL while migration runs
while kill -0 $MIGRATE_PID 2>/dev/null; do
    echo ""
    echo "--- PostgreSQL Activity @ $(date +%H:%M:%S) ---"
    
    # Check active queries
    psql $DATABASE_URL -c "
    SELECT
        pid,
        usename,
        state,
        wait_event_type,
        wait_event,
        EXTRACT(EPOCH FROM (now() - query_start)) AS duration_seconds,
        LEFT(query, 200) AS query
    FROM pg_stat_activity
    WHERE datname = current_database()
      AND state != 'idle'
      AND pid != pg_backend_pid()
    ORDER BY query_start;
    " 2>&1
    
    # Check locks
    echo ""
    echo "--- Active Locks ---"
    psql $DATABASE_URL -c "
    SELECT
        pg_class.relname AS table_name,
        pg_locks.mode,
        pg_locks.granted,
        pg_stat_activity.state,
        EXTRACT(EPOCH FROM (now() - pg_stat_activity.query_start)) AS lock_duration
    FROM pg_locks
    JOIN pg_class ON pg_locks.relation = pg_class.oid
    LEFT JOIN pg_stat_activity ON pg_locks.pid = pg_stat_activity.pid
    WHERE pg_class.relname LIKE 'properties_%'
      AND pg_stat_activity.state != 'idle'
    ORDER BY pg_stat_activity.query_start;
    " 2>&1
    
    sleep 5
done

wait $MIGRATE_PID
EXIT_CODE=$?

echo ""
echo "=========================================================================="
echo "Migration finished with exit code: $EXIT_CODE"
echo "=========================================================================="

exit $EXIT_CODE
