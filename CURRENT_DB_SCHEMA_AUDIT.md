# CURRENT DB vs MIGRATION SCHEMA AUDIT REPORT
## مشروع دلال - منصة العقارات العراقية

### 🔍 READ-ONLY Audit Completed
**Date:** 2026-09-24  
**Purpose:** Comprehensive audit of current database schema vs migration state  
**Method:** READ-ONLY only - no modifications made

---

## 1. Current Migration History

### **showmigrations Output:**
```
[X] 0001_initial through [X] 0251_add_chat_message_reaction
[ ] 0253_fix_pushsubscription_table
```

**Total Applied Migrations:** 269 migrations  
**Last Applied Migration:** 0251_add_chat_message_reaction  
**Unapplied Migration:** 0253_fix_pushsubscription_table

### **Migration History Details:**
- **IDs:** 18-286 (269 total records in django_migrations table)
- **App:** properties
- **Status:** All migrations 0001-0251 are applied
- **Unapplied:** 0253_fix_pushsubscription_table

---

## 2. Migration Files Analysis

### **Key Migration Files:**

| Migration | File Exists | Dependencies | Operations | Status |
|-----------|-------------|--------------|------------|---------|
| **0206_travelcompanypost_travelcompanypostimage** | ✅ YES | 0205 | CreateModel (TravelCompanyPost, TravelCompanyPostImage) | APPLIED |
| **0247_travelcompanypost_travelcompanypostimage** | ✅ YES | 0246 | Empty operations (placeholder) | APPLIED |
| **0248_auctionadvertisement_auctionlivestream_and_more** | ✅ YES | 0246 | CreateModel (8 models) | APPLIED |
| **0249_add_missing_auction_fields** | ✅ YES | 0248 | RunSQL (placeholder) | APPLIED |
| **0250_add_chat_message_attachment** | ✅ YES | 0249 | CreateModel (ChatMessageAttachment) | APPLIED |
| **0251_add_chat_message_reaction** | ✅ YES | 0250 | CreateModel (ChatMessageReaction) | APPLIED |
| **0252_fix_buildingrequest_root_cause** | ✅ YES | 0251 | SeparateDatabaseAndState (governorate, district) | UNAPPLIED |
| **0253_fix_pushsubscription_table** | ✅ YES | 0251 | CreateModel (PushSubscription) | UNAPPLIED |

### **⚠️ IMPORTANT OBSERVATION:**
The file `0252_fix_buildingrequest_state.py` was renamed to `0252_fix_buildingrequest_root_cause.py` by the user. This file now uses `SeparateDatabaseAndState` to fix the BuildingRequest field drift issue.

---

## 3. Ghost Migrations

### **Analysis:**
- **Total DB Records:** 269 (ids 18-286)
- **Files Checked:** All migration files present
- **Ghost Migrations:** **NONE FOUND**

### **Result:**
✅ **No ghost migrations detected** - every migration record in django_migrations has a corresponding .py file.

---

## 4. Migration Graph

### **Current Graph Status:**
```
⚠️ CONFLICTING MIGRATIONS DETECTED
```

### **Conflicting Leaf Nodes:**
```
(0247_travelcompanypost_travelcompanypostimage, 0252_fix_buildingrequest_root_cause in properties)
```

### **Dependency Analysis:**

**0247 Dependencies:**
- `('properties', '0246_subscriptionrenewalrequest_priority')`

**0252 Dependencies:**
- `('properties', '0251_add_chat_message_reaction')`

**Problem:** Both 0247 and 0252 are leaf nodes with different dependency chains, creating a migration graph conflict.

### **Suggested Fix:**
Run `python manage.py makemigrations --merge` to create a merge migration that resolves the conflict.

---

## 5. Actual Database Schema

### **Total Tables:** 270 properties_* tables

### **Key Tables Existence:**
- ✅ `properties_buildingrequest` - EXISTS
- ✅ `properties_travelcompanypost` - EXISTS
- ✅ `properties_travelcompanypostimage` - EXISTS
- ❌ `properties_pushsubscription` - **MISSING**
- ✅ `properties_chatmessage` - EXISTS
- ✅ `properties_chatmessageattachment` - EXISTS
- ✅ `properties_chatmessagereaction` - EXISTS
- ✅ `properties_message` - EXISTS (legacy)
- ✅ `properties_messageattachment` - EXISTS (legacy)
- ✅ `properties_messagereaction` - EXISTS (legacy)

---

## 6. BuildingRequest Analysis

### **Model vs Migration State vs Database:**

| Field | Model | Migration State | Database | Status |
|-------|-------|-----------------|----------|---------|
| **governorate** | ✅ EXISTS | ❌ NOT KNOWN (0252 unapplied) | ✅ EXISTS (varchar(100)) | ⚠️ DRIFT |
| **district** | ✅ EXISTS | ❌ NOT KNOWN (0252 unapplied) | ✅ EXISTS (varchar(100)) | ⚠️ DRIFT |

### **Database Columns (properties_buildingrequest):**
```
id, request_type, status, owner_name, owner_phone, owner_district, owner_location,
created_at, updated_at, user_id, broker_id, featured_until, is_featured, is_public,
publisher_type, related_property_id, area, landmark, street, district, additional_images,
cover_image, latitude, longitude, video_url, target_service_provider_id, address,
assigned_broker_id, city, description, email, estimated_area, estimated_budget,
expected_completion_date, expected_start_date, full_name, notes, phone, priority,
project_type, requirements, governorate
```

### **ROOT CAUSE:**
Migration 0035 was originally designed to add governorate and district fields, but all operations were commented out with the note "Skip all buildingrequest operations as table doesn't exist". This caused:
- **Models.py:** Fields were added manually
- **Database:** Fields were added manually via SQL
- **Migration State:** Django doesn't know they exist

### **Solution:**
Migration 0252_fix_buildingrequest_root_cause uses `SeparateDatabaseAndState` to mark these fields as existing in Django's migration state without trying to modify the database.

---

## 7. TravelCompanyPost Analysis

### **Model vs Migration State vs Database:**

| Aspect | Status |
|--------|---------|
| **Model exists** | ✅ YES |
| **Migration creates it** | ✅ YES (0206) |
| **Database table exists** | ✅ YES |
| **Database columns match migration** | ✅ YES |

### **Database Columns (properties_travelcompanypost):**
```
id, title, post_type, description, main_image, external_link, is_active, is_featured,
views_count, departure_country, departure_city, destination_country, destination_city,
departure_date, return_date, duration_days, duration_nights, persons_count, trip_type,
hotel_name, hotel_stars, hotel_room_type, hotel_nights, includes_breakfast,
includes_accommodation, airline, flight_number, flight_class, price, original_price,
currency, price_per, is_negotiable, is_limited_offer, offer_expires_at, booking_method,
booking_phone, booking_whatsapp, booking_link, booking_deadline, seats_available,
created_at, updated_at, company_id
```

### **Result:**
✅ **CONSISTENT** - All three layers are in sync.

---

## 8. TravelCompanyPostImage Analysis

### **Model vs Migration State vs Database:**

| Aspect | Status |
|--------|---------|
| **Model exists** | ✅ YES |
| **Migration creates it** | ✅ YES (0206) |
| **Database table exists** | ✅ YES |
| **Database columns match migration** | ✅ YES |

### **Database Columns (properties_travelcompanypostimage):**
```
id, image, caption, order, post_id
```

### **Result:**
✅ **CONSISTENT** - All three layers are in sync.

---

## 9. PushSubscription Analysis

### **Model vs Migration State vs Database:**

| Aspect | Status |
|--------|---------|
| **Model exists** | ✅ YES |
| **Migration creates it** | ✅ YES (0212) |
| **Database table exists** | ❌ **NO** |
| **Migration applied** | ✅ YES (0212) |

### **⚠️ CRITICAL SCHEMA DRIFT:**
```
Migration 0212_pushsubscription is APPLIED in django_migrations
BUT properties_pushsubscription table is MISSING from the database
```

### **Solution:**
Migration 0253_fix_pushsubscription_table exists to create the missing table, but it's currently unapplied.

---

## 10. Message / ChatMessage Analysis

### **Legacy System (Message):**
| Aspect | Status |
|--------|---------|
| **Model exists** | ✅ YES |
| **Database table exists** | ✅ YES (properties_message) |
| **Attachment table exists** | ✅ YES (properties_messageattachment) |
| **Reaction table exists** | ✅ YES (properties_messagereaction) |

### **New System (ChatMessage):**
| Aspect | Status |
|--------|---------|
| **Model exists** | ✅ YES |
| **Migration creates it** | ✅ YES (0054) |
| **Database table exists** | ✅ YES (properties_chatmessage) |
| **Attachment table exists** | ✅ YES (properties_chatmessageattachment - 0250) |
| **Reaction table exists** | ✅ YES (properties_chatmessagereaction - 0251) |

### **Result:**
✅ **CONSISTENT** - Both legacy and new systems are present and functional.

---

## 11. makemigrations --check

### **Command:**
```bash
python manage.py makemigrations --check --dry-run
```

### **Result:**
```
❌ FAIL - Conflicting migrations detected; multiple leaf nodes in the migration graph: 
(0247_travelcompanypost_travelcompanypostimage, 0252_fix_buildingrequest_root_cause in properties).
```

### **Classification:**
**MIGRATION GRAPH CONFLICT** - Not a schema drift, but a dependency chain conflict.

---

## 12. Django check

### **Command:**
```bash
python manage.py check
```

### **Result:**
```
✅ PASS - System check identified no issues (0 silenced).
```

---

## 13. Confirmed Schema Drift

### **Confirmed Drift Issues:**

1. **BuildingRequest Fields (governorate, district):**
   - **Type:** MODEL/MIGRATION STATE DRIFT
   - **Severity:** MEDIUM
   - **Status:** Has fix (0252_fix_buildingrequest_root_cause)
   - **Status:** Unapplied due to migration graph conflict

2. **PushSubscription Table:**
   - **Type:** MIGRATION STATE/DATABASE DRIFT
   - **Severity:** **HIGH**
   - **Status:** Has fix (0253_fix_pushsubscription_table)
   - **Status:** Unapplied

3. **Migration Graph Conflict:**
   - **Type:** MIGRATION GRAPH CONFLICT
   - **Severity:** **HIGH**
   - **Status:** Blocks all new migrations
   - **Fix Required:** `python manage.py makemigrations --merge`

---

## 14. Historical ZIP Differences

### **User Reported:**
ZIP database contains 3 different migrations with number 0252:
- `0252_buildingrequest_governorate`
- `0252_buildingrequest_fields_fix`
- `0252_fix_buildingrequest_state`

### **Current Repository:**
Only one migration with number 0252:
- `0252_fix_buildingrequest_root_cause`

### **Assessment:**
This is a **historical difference** - the current repository has been cleaned up and consolidated. The ZIP appears to contain an older or divergent version.

---

## 15. Production Risk Assessment

### **Current Environment:**
- **Database:** SQLite (development)
- **DEBUG:** True
- **Migration State:** Inconsistent (graph conflict)
- **Schema Drift:** 2 confirmed issues

### **Production Deployment Risks:**

| Risk | Severity | Impact |
|------|----------|---------|
| **Migration Graph Conflict** | HIGH | Blocks deployment |
| **PushSubscription Missing Table** | HIGH | Push notifications won't work |
| **BuildingRequest Field Drift** | MEDIUM | Future migrations may fail |
| **ZIP vs Repository Mismatch** | UNKNOWN | Unclear production state |

### **Deployment Readiness:**
❌ **NOT READY** - Migration graph conflict must be resolved before deployment.

---

## 16. CURRENT DATABASE VERDICT

### **Final Assessment:**

| Category | Verdict |
|----------|---------|
| **Migration files complete** | ✅ YES |
| **Migration history internally consistent** | ❌ NO (graph conflict) |
| **Ghost migrations** | ✅ NONE |
| **Migration graph** | ❌ INCONSISTENT (multiple leaf nodes) |
| **Model vs Migration State** | ⚠️ DRIFT (BuildingRequest fields) |
| **Migration State vs Database** | ⚠️ DRIFT (PushSubscription table) |
| **BuildingRequest** | ⚠️ DRIFT (governorate, district) |
| **TravelCompanyPost** | ✅ CONSISTENT |
| **TravelCompanyPostImage** | ✅ CONSISTENT |
| **PushSubscription** | ❌ DRIFT (table missing) |
| **Message** | ✅ CONSISTENT |
| **ChatMessage** | ✅ CONSISTENT |
| **makemigrations --check** | ❌ FAIL (graph conflict) |
| **Django check** | ✅ PASS |
| **SAFE TO START FIXES** | ❌ NO (graph conflict blocks fixes) |

---

## 17. FIRST FIX REQUIRED

### **Priority 1: Resolve Migration Graph Conflict**
```bash
python manage.py makemigrations --merge
```

This will create a merge migration to resolve the conflict between 0247 and 0252.

### **Priority 2: Apply 0252_fix_buildingrequest_root_cause**
After resolving the graph conflict, apply migration 0252 to fix BuildingRequest field drift.

### **Priority 3: Apply 0253_fix_pushsubscription_table**
Apply migration 0253 to create the missing PushSubscription table.

---

## 18. Summary

### **Current State:**
- ✅ Most models and tables are consistent
- ✅ No ghost migrations
- ✅ Django system check passes
- ❌ Migration graph has conflicting leaf nodes
- ❌ PushSubscription table is missing from database
- ⚠️ BuildingRequest fields exist in database but not in migration state

### **Immediate Actions Required:**
1. Resolve migration graph conflict (HIGH priority)
2. Apply 0252 migration to fix BuildingRequest drift (MEDIUM priority)
3. Apply 0253 migration to create PushSubscription table (HIGH priority)

### **Historical Context:**
The ZIP database mentioned by the user appears to contain an older migration structure. The current repository has been cleaned up but still has unresolved issues.

---

**Generated by Devin AI Agent**  
**Date:** 2026-09-24  
**Status:** READ-ONLY AUDIT COMPLETED  
**Type:** CURRENT DB vs MIGRATION SCHEMA AUDIT