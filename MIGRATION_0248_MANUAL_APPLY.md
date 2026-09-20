# 🚨 Migration 0248 - Manual Application Required

## Status: **SKIPPED** on deployment

Migration 0248 is temporarily skipped in entrypoint.sh to prevent restart loop.

---

## Why?

Migration 0248 contains **172 operations** (34 CreateModel + 85 AlterField + 53 AddIndex) and causes Railway timeout → restart loop.

The application will start **without** these new features:
- ❌ Hotel system
- ❌ Auction system  
- ❌ Resort system
- ❌ Investment calculator

**BUT** all existing features work:
- ✅ Properties
- ✅ Jobs
- ✅ Services
- ✅ Subscriptions
- ✅ All restored fields (80+)

---

## How to Apply Migration 0248 Manually

### Option 1: Via Railway CLI (Recommended) ⭐

```bash
# 1. Install Railway CLI
npm install -g @railway/cli

# 2. Login
railway login

# 3. Link to project
railway link

# 4. Apply migration with --fake (ONLY if tables don't exist)
railway run python manage.py showmigrations properties

# 5. If 0248 is pending and tables DON'T exist:
railway run python manage.py migrate properties 0248 --verbosity 3

# 6. If 0248 is pending but tables DO exist (already created):
railway run python manage.py migrate properties 0248 --fake
```

### Option 2: Via Railway Shell

```bash
# 1. Open Railway Dashboard
# 2. Go to Service → Shell
# 3. Run:
python manage.py migrate properties 0248 --verbosity 3

# Or if tables already exist:
python manage.py migrate properties 0248 --fake
```

### Option 3: Split Migration (If manual application also times out)

```bash
# On local machine:
cd moq-main

# Delete large migration
rm properties/migrations/0248_safe_new_features_final.py

# Create smaller migrations
python manage.py makemigrations properties --empty --name phase1_create_models
python manage.py makemigrations properties --empty --name phase2_alter_fields  
python manage.py makemigrations properties --empty --name phase3_add_indexes

# Edit each migration to contain ~30 operations max
# Commit and push
git add .
git commit -m "Split migration 0248 into smaller phases"
git push
```

---

## Verify Migration Status

```bash
# Check if 0248 is applied
railway run python manage.py showmigrations properties | grep 0248

# Output should be:
# [X] 0248_safe_new_features_final  ← Applied
# [ ] 0248_safe_new_features_final  ← Pending
```

---

## After Manual Application

Once 0248 is applied:

1. **Re-enable automatic migrations** in entrypoint.sh:
   - Remove "TEMPORARY SKIP" section
   - Restore normal `python manage.py migrate --noinput`

2. **Commit and push**:
   ```bash
   git add entrypoint.sh
   git commit -m "Re-enable automatic migrations after 0248 applied"
   git push
   ```

3. **Verify deployment**:
   - Check Railway logs
   - Visit https://muqq.up.railway.app
   - Test new features (Hotel, Auction, Resort)

---

## Current Situation

✅ **Application is running** (without new features)  
✅ **All existing data is safe**  
✅ **80+ restored fields are working**  
⏸️ **Migration 0248 is pending** (apply manually when ready)

---

**Priority:** Get application running first, apply migration later ✅
