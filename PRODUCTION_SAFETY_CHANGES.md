# Production Safety Changes

## Critical Changes Applied (P0)

### 1. ✅ Removed `migrate --fake` from entrypoint.sh
**Before:** Script would automatically fake-apply migration 0248 if tables existed
**After:** Removed all `--fake` logic - migrations must match schema exactly

**Rationale:** 
- `migrate --fake` marks migration as applied without verifying schema
- This creates drift between migration state and actual database schema
- Production should fail if migration state ≠ schema state

### 2. ✅ Removed `fix_schema_mismatch` from deployment
**Before:** Script ran `python manage.py fix_schema_mismatch` after migrations
**After:** Removed - schema changes MUST go through Django migrations only

**Rationale:**
- Manual ALTER TABLE commands bypass Django migration system
- Creates two sources of truth: migrations + manual schema fixes
- Leads to schema drift and unpredictable behavior

### 3. ✅ Moved destructive scripts to tools_dev/
**Moved:**
- `add_missing_columns.py` → `tools_dev/`
- `delete_all_properties.py` → `tools_dev/`

**Rationale:**
- These scripts contain DROP TABLE and mass delete operations
- Should not be in production repository root
- Isolated to `tools_dev/` for development emergency use only

### 4. ✅ Changed `DATABASE_BACKUP_REQUIRED` default to `true`
**Before:** `DATABASE_BACKUP_REQUIRED="${DATABASE_BACKUP_REQUIRED:-false}"`
**After:** `DATABASE_BACKUP_REQUIRED="${DATABASE_BACKUP_REQUIRED:-true}"`

**Rationale:**
- Production deployment must stop if backup fails
- Previously would continue despite backup failure
- Protects against data loss during migration errors

### 5. ✅ Removed `ALLOW_MISSING_MIGRATIONS` bypass
**Before:** Could override missing migrations with environment variable
**After:** Deployment fails if models have changes without migrations

**Rationale:**
- Missing migrations = schema/code mismatch
- Production should not allow bypass of this safety check
- Forces proper migration workflow

### 6. ✅ Removed `APPROVED_DESTRUCTIVE_MIGRATION` bypass
**Before:** Could override destructive migration check with environment variable
**After:** Destructive migrations block deployment - must be applied manually

**Rationale:**
- Approval by migration number (0248) is not safe
- Should review destructive migrations manually outside deploy
- Ensures proper review and backup before data loss

## New Production Deployment Flow

```
1. Environment Validation ✅
2. Django System Check ✅
3. Database Connection Test ✅
4. Check for Pending Migrations ✅ (fails if missing)
5. Create Directories ✅
6. PostgreSQL Backup ✅ (fails if backup fails)
7. Apply Database Migrations ✅ (NO --fake, NO manual fixes)
8. Collect Static Files ✅
9. Superuser Setup ✅
10. Pre-Start Health Check ✅
11. Start Gunicorn ✅
```

## What This Prevents

- ❌ Automatic schema drift from `--fake` migrations
- ❌ Manual ALTER TABLE commands bypassing migrations
- ❌ Deployment continuing after backup failure
- ❌ Deployment with missing migrations
- ❌ Automatic application of destructive migrations
- ❌ Accidental execution of DROP TABLE scripts

## What This Enforces

- ✅ Migration state must match schema state
- ✅ All schema changes go through Django migrations
- ✅ Backup must succeed before migration
- ✅ Models must have corresponding migrations
- ✅ Destructive migrations require manual review
- ✅ Destructive scripts isolated from production

## Remaining Work (P1-P2)

### P1 (High Priority)
- [ ] External PostgreSQL backup (beyond Railway volume)
- [ ] Review `ChannelContentShare` deletion in migration 0248
- [ ] Consolidate schema drift (0249, fix_schema_mismatch, etc.)
- [ ] Clean up duplicate project directories

### P2 (Medium Priority)
- [ ] Pin exact dependency versions in requirements.txt
- [ ] Clean up .gitignore (venv, logs, cache, etc.)
- [ ] Reduce Railway log volume
- [ ] Full integration test of subscription/travel-company

## Monitoring Required

After these changes, monitor Railway deployment logs for:
- Migration failures (will now stop deployment)
- Backup failures (will now stop deployment)
- Schema drift errors (will be visible, not silently fixed)

## Rollback Plan

If deployment fails after these changes:
1. Check Railway logs for specific error
2. Restore from pre-deploy backup: `/data/backups/pre-deploy-*.dump`
3. Apply any missing migrations manually if needed
4. Re-deploy after fixing the root cause
