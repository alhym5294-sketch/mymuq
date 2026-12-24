# MUQANO Audit — Task List Execution Report (MUQ-001 … MUQ-052)

- **Date**: 2026-12-23
- **Working copy audited**: `moq-main (3)/moq-main` (canonical local copy per `AGENTS.md`)
- **Interpreter used**: `C:\Python314\python.exe` (Python 3.14, Django 5.2.17)
- **Environment**: local SQLite `db.sqlite3`, `DEBUG` per `.env`
- **Scope**: code-level verification + local smoke tests. Production (Railway) logs, load tests, and full browser regression were NOT performed (require authorization/test env).

---

## A. General Audit and Architecture

| Task | Status | Evidence |
|---|---|---|
| MUQ-001 Inventory | VERIFIED — ALREADY IMPLEMENTED | `dalal_project` project; apps: `properties`, `salons`, `products`, gym stack (`accounts`,`users`,`coaches`,`admin_panel`,`inventory`), `university_activities`, `school`, `medical`, 14 `schoolx.*` apps, `erp`, `cinema`, `flma_movies`, `flma_api`, `dalal_id`. Routes in `dalal_project/urls.py`. |
| MUQ-002 Django checks | VERIFIED | `manage.py check` → `System check identified no issues (0 silenced)`. With `DEBUG=True` locally: 4 expected security warnings (W008/W012/W016/W018). |
| MUQ-003 Secrets review | VERIFIED (1 note) | `.gitignore` excludes `.env`, `.env.production`, `db.sqlite3*`; `.env.example` is a template; `SECRET_KEY` raises `ImproperlyConfigured` in prod. **Note**: `docker-compose.yml` contains hardcoded dev credentials (`django-insecure-...`, `POSTGRES_PASSWORD=dalal`, `admin/admin123`) — local-only but should be externalized. |
| MUQ-004 DB/migrations | VERIFIED | `manage.py migrate --check` → `MIGRATIONS_OK` (all ~427 migrations applied on local SQLite). DB config: SQLite locally, `dj-database-url`/Postgres path for production (`DATABASE_URL` required when not DEBUG). |
| MUQ-005 Railway logs | BLOCKED (partial) | Cannot access Railway logs from here. Code-side: `entrypoint.sh` does env validation, `manage.py check`, migrations, collectstatic, pg backups, superuser bootstrap, then gunicorn/daphne. **Defect found**: Celery is NOT initialized — `schoolx/comms/tasks.py` uses `@shared_task` but there is no `celery.py`/`app.config`, and `celery`/`redis` are absent from `requirements.txt` (AGENTS.md incorrectly lists them). |
| MUQ-006 Static/media | VERIFIED | Whitenoise + `STATIC_ROOT=staticfiles` + `collectstatic` in entrypoint; `STATICFILES_DIRS=['static']`. `/media/` served by `serve_media_with_fallback` (`dalal_project/urls.py:141-152`) in ALL environments. |
| MUQ-007 Dependencies | VERIFIED (notes) | `requirements.txt` pinned ranges are reasonable. Notes: `celery`/`redis` missing (see MUQ-005); `drf-yasg` exposes `/swagger/`, `/redoc/`, `/swagger.json|yaml` publicly (`urls.py:114-117`); `social-auth-*` packages installed but `social_django` commented out of `INSTALLED_APPS`. |
| MUQ-008 Subsystem map | VERIFIED | Documented in `AGENTS.md` and confirmed against `urls.py`/apps. |

## B. Interface and UX (code-level only; browser regression pending)

| Task | Status | Evidence / Notes |
|---|---|---|
| MUQ-009 Home responsive | IN PROGRESS | Home (`/`) returns 200; first hit ~17.8s cold, ~1.4–2s warm locally. Visual breakpoints need browser check. |
| MUQ-010 Nav/links | IN PROGRESS | Chrome partials `_navbar.html`/`_footer.html`/`_chrome_js.html` unified per `AGENTS.md`; link correctness needs crawl. |
| MUQ-011 Buttons/forms | DEFECTS FOUND | See MUQ-023/031/039 — several forms bypass validation or hit wrong named URLs (see "URL name collisions" below). |
| MUQ-012 Search/filters/pagination | IN PROGRESS | `PropertySearchForm`, `filter_properties`, `sort_properties` exist (`properties/forms.py`, `utils.py`); `?q=` on `/` returns 200. Empty-state/pagination need UI test. |
| MUQ-013 RTL/LTR | IN PROGRESS | Templates are Arabic RTL; theme tokens added recently (`theme-tokens.css` in ~55 templates per commit a6acdf0). Needs visual pass. |
| MUQ-014 Themes | IN PROGRESS | Dark/light theme support referenced in icon-system work; needs visual verification. |
| MUQ-015 Accessibility | IN PROGRESS | Not audited in depth; `aria`/labels spot-check needed. |
| MUQ-016 Feedback/validation | DEFECT | `resort_booking` (`views.py:11894`) and `resort_review` use bare `int()` on POST data → `ValueError`/HTTP 500 on non-numeric input. `HotelBookingForm` is `fields='__all__'` with no `clean()` for dates/overlap. |

## C. Brand Identity and Icons

| Task | Status | Evidence |
|---|---|---|
| MUQ-017 Icon system loads | PARTIAL | `static/css/muqano-icon-system.css` exists (+ `icon-system.css`, `lucide-icons.css`, `unicode-icons.css`, `icons-fallback.css`) but only ~14 templates reference it; ~20 templates use `muqano-icon` classes. |
| MUQ-018 Emoji inventory | VERIFIED (measured) | Automated scan: **525 template files contain ~6,933 emoji occurrences**. Top: `properties/dashboard.html` (370), `property_detail.html` (156), `admin_contact.html` (150), `user_profile.html` (150), `cinema/index.html` (143). The old "~50% standardized" estimate is optimistic — actual standardization is much lower. |
| MUQ-019 Replace emojis | NOT DONE | Replacement not performed. |
| MUQ-020 Icon semantics | NOT DONE | Requires the replacement pass first. |
| MUQ-021 Icon states RTL/LTR/themes | NOT DONE | Blocked on MUQ-019/020. |
| MUQ-022 SVG library + docs | PARTIAL | CSS icon system exists but no documented reusable SVG library with usage guide found. |

## D. Real Estate, Agents, Brokers, Messaging

| Task | Status | Evidence |
|---|---|---|
| MUQ-023 Property CRUD + permissions | DEFECTS | `properties/permissions.py` has `can_add_property`/`can_edit_property`/`can_delete_property`/`get_accessible_properties`. **But**: `delete_property` (`views.py:23131`) is `@csrf_exempt` with no `@login_required` (permission helper still gates it, but CSRF is disabled on a destructive POST); `edit_property` (`23375`) and `add_property` (`21276`) are `@staff_required` (staff-only) which conflicts with broker-level `can_edit_property`; `api_delete_property` (`4562`) accepts `is_staff` only. `SubscriptionService` (`services.py:202-231`) is fully stubbed — every method returns `True` ("open access, no restrictions"), so all subscription/limit checks in `dynamic_add_property` are no-ops. |
| MUQ-024 Property details | PARTIAL | `/property/prop-1-1/` → 200 (2.3s). Models for images/videos/documents/360 tours exist. Needs content-level test. |
| MUQ-025 Search Iraq/international | PARTIAL | `properties_outside_iraq_view` + governorate/country/city filters exist; `/` search 200. Needs functional test with data. |
| MUQ-026 Agent/broker profiles | PARTIAL | `Broker`, `UserProfile`, broker pages exist; local DB has 5 properties / 16 users — thin data for testing. |
| MUQ-027 Messaging send/receive | PARTIAL | `MessageService.send_message`, `Conversation`, `ConversationParticipant`, guest chat (`guest_chat.py`) exist; dedicated tests exist (`tests_messaging_*.py`, `tests_guest_chat.py`). Live dup/loss test pending. |
| MUQ-028 Conversation isolation | VERIFIED (code) | Participant checks are pervasive: `Conversation.objects.filter(participants=request.user)`, `conversation.participants.filter(id=request.user.id)`, `get_object_or_404(..., participants=user)` across message/conversation/forward/export paths. |

## E. Hotels, Tourism, Resorts

| Task | Status | Evidence |
|---|---|---|
| MUQ-029 Hotel/resort pages | PARTIAL | `Hotel` (models.py:5857), `HotelPage`, `Resort` (9469), inside/outside-Iraq templates exist; local DB has **0 hotels/resorts** — cannot be exercised locally without seed data. |
| MUQ-030 Business details | PARTIAL | Model fields for images/location/contact/services exist; needs data to verify rendering. |
| MUQ-031 Booking/inquiry flow | DEFECT (partial) | Resort booking (`views.py:11894`) creates `ResortBooking(status='pending')` + notifies owner — flow exists BUT no past-date/capacity validation and `int()` unguarded; notification link `/resorts/{slug}/bookings/` does not match a defined route. Hotel bookings (`broker_views.py:3289-3358`) have create/edit/cancel scoped to `user=request.user` — ownership OK. |
| MUQ-032 Booking conflicts/capacity | DEFECT | No overlap/conflict/capacity checks anywhere: `ResortBooking.objects.create` unconditional; `HotelBookingForm` has no `clean()`; no room-inventory constraint. Conflicting reservations are accepted. |

## F. Other Modules

| Task | Status | Evidence |
|---|---|---|
| MUQ-033 Jobs | PARTIAL | `Job`, `JobApplication`, `JobCategory` models; `can_post_job`/`can_apply_for_job` permissions; `/jobs/<slug>/` routes. Local DB: 0 jobs. |
| MUQ-034 School | PARTIAL | `school` (24 routes) + `schoolx` (14 apps, DRF login with `LoginThrottle` + tests in `schoolx/accounts/tests.py`). |
| MUQ-035 Cinema | PARTIAL | `cinema` app (9 routes) + templates. |
| MUQ-036 Medical/gym/salon/store/activities | PARTIAL | `medical` (12 routes, `MedicalAuditLog` for PHI access — good), gym stack, `salons` (16 routes), `products` (17 routes), `university_activities`. All return 200/302 locally except data-dependent pages. |
| MUQ-037 Ads/services/CMS | PARTIAL | Advertisement models + `AdvertisementListView` + service-provider pages (`service-providers/<slug>/` routes) exist. |
| MUQ-038 Maps | VERIFIED (code) | Leaflet/OSM in 33 templates (`properties_map`, `interactive_map`, `_location_picker`, property/resort/hotel forms). Private-data protection tied to MUQ-043 defect. |

## G. Accounts, Administration, Security

| Task | Status | Evidence |
|---|---|---|
| MUQ-039 Register/login/logout/recovery | DEFECTS | **(a)** `dalal_login_view` (`views.py:24466`, the real `/login/`) has NO rate limiting — the legacy `login_view` (`/login-legacy/`, `@csrf_exempt`) has IP throttling but is the wrong/legacy route. **(b)** `password_reset_request` (`25119`), `password_reset_confirm` (`25035`), `verify_email` (`27818`), `register_view` (`25719`) all store tokens in `request.session` — emailed links only work in the SAME browser session that requested them; effectively broken for normal users. **(c)** Registration password policy = 8 chars + upper/lower/digit, weaker than `AUTH_PASSWORD_VALIDATORS` min_length=12. **(d) URL name collisions** (see below). `account_delete` (`21030`) is good: password + `DELETE` confirmation + anonymization. |
| MUQ-040 Permissions/admin/privilege escalation | PARTIAL | `can_access_admin_panel`, `is_platform_admin`, `staff_required`, broker hierarchy helpers exist; `tests_super_admin.py` asserts 403 for non-admins. Live escalation test pending. Super-admin middleware entries are commented out in settings. |
| MUQ-041 CSRF/XSS/SQLi/uploads | DEFECTS + controls | Controls exist: `file_upload_security.py` validators (python-magic), `xss_protection.py`, `sql_security.py`, `bleach`, `SafeSQLExecutor`. **Defects**: `@csrf_exempt` on `delete_property` (destructive POST, session auth) and legacy `login_view`; `SESSION_COOKIE_SAMESITE='Strict'` may break some cross-site flows (verify intended). **csrf_exempt census**: `university_activities/views.py` ×22, `erp/api.py` ×27, `admin_panel/views.py` ×3 (`trainer_account_request`, `api_qr_scan`, `api_face_recognition`), `users/views_gate.py`/`views_arduino.py` (IoT), `schoolx/accounts/views.py` ×2 (see positive note). Most are API/IoT endpoints — need per-endpoint auth review, not blanket removal. **Positive example**: `schoolx/accounts/views.py:68-78` implements `LoginCSRFSessionAuth` which re-imposes CSRF on DRF login endpoints — the pattern the main `/login/` lacks. |
| MUQ-042 Sessions/cookies/HTTPS | VERIFIED | `settings.py:426-452`: `SECURE_SSL_REDIRECT`, `SESSION/CSRF_COOKIE_SECURE` (env-driven, default `not DEBUG`), `HTTPONLY=True`, `SAMESITE='Strict'`, `SECURE_HSTS_*`, `SECURE_PROXY_SSL_HEADER`, `SESSION_COOKIE_AGE=7d`. Production env sets them True via `railway.toml`. |
| MUQ-043 Private files/media | DEFECT (critical) | `/media/` is public in ALL environments (`urls.py:141-152`, `django.views.static.serve`). Sensitive uploads share `MEDIA_ROOT`: `verification_documents/` (ID + ownership), `property_documents/` (title deeds), `broker_ids/`, `broker_requests/` (ID cards), `payment_proofs/`, `building_deeds/`, `building_blueprints/`, `chat_attachments/`, `message_files/`. Filenames keep originals (no randomization in `upload_to`) → guessable URLs expose personal/financial documents. |
| MUQ-044 Audit logs | VERIFIED (code) | `ActivityLog.log` + `safe_log_activity` used for login/delete/property events; inspected call sites do not log passwords/tokens. |

### ⚠️ Cross-cutting defect: URL name collisions

`reverse()` results (verified via `django.setup()`):

| Name | Resolves to | Should be |
|---|---|---|
| `login` | `/university-activities/auth/login` | `/login/` |
| `register` | `/university-activities/auth/register` | `/register/` |
| `home` | `/university-activities/` | `/` |
| `dashboard` | `/dashboard/` | OK |
| `password_reset` | `/password-reset/` | OK |

Impact (quantified):
- **103** Python `redirect('home'/'login'/'register')` call sites in `properties/*.py` resolve to wrong destinations.
- Templates using `{% url 'home' %}`: **20** (incl. `partials/navbar.html`, `home.html`, `login.html`, `register.html`, `user_menu.html`, dashboard sidebars); `{% url 'login' %}`: **17**; `{% url 'register' %}`: **2**; `{% url 'dashboard' %}`: 70 (resolves OK); `{% url 'logout' %}`: 8 (OK).
- **Mitigating factor**: the shared chrome `dalal/_navbar.html` (used by `properties/base.html` and 54 templates) uses literal `/` — so the main navbar logo/home link is correct. The collision still breaks: all `login_required` redirects (extra hop + lost `next`), `redirect('home'/'register')` after actions, and `{% url 'home'/'login'/'register' %}` inside ~20 legacy/standalone templates (`partials/navbar.html` is currently unreferenced but present).
- The university `login` is a lambda `redirect('/login/')` that **drops the `next` param**.
- This is a P0/P1 functional defect for MUQ-009/011/039. Fix: give each app's URLconf an `app_name`/namespace or rename colliding patterns (e.g. `ua_login`, `ua_home`), and update `LOGIN_URL`/`LOGIN_REDIRECT_URL` to explicit paths.

## H. Performance, Reliability, Deployment

| Task | Status | Evidence |
|---|---|---|
| MUQ-045 Load times | PARTIAL | Warm local timings: home ~1.4–2s, property detail ~2.3s, login ~0.55s, health ~0.5s (first request after boot very slow due to heavy app loading). Production measurement pending. |
| MUQ-046 N+1 queries | PARTIAL | `select_related`/`prefetch_related` used in messaging/property queries; no systematic audit. `properties/views.py` is a ~28k-line monolith — high regression risk. |
| MUQ-047 Background jobs/email | DEFECT | Celery missing entirely (MUQ-005). Email via env SMTP; without `EMAIL_HOST_USER`/`EMAIL_HOST_PASSWORD`, reset/verify emails cannot send (compounds the session-token defect). `schoolx/comms/tasks.py` tasks are dead code without a worker. |
| MUQ-048 Backups/restore | PARTIAL | `backup_db`, `schedule_backup`, `verify_backup`, `list_backups` commands + `properties/backup_utils.py` (pg_dump/pg_restore custom format → `/data/backups`, optional S3). **Restore test NOT performed** — required before marking complete. |
| MUQ-049 Health/rollback | PARTIAL | `/health/` (SELECT 1 → JSON, 503 on DB failure), `healthcheck.sh`, Dockerfile HEALTHCHECK, `railway.toml` healthcheckPath — all present. Rollback procedure not documented/found. |
| MUQ-050 Regression tests | PARTIAL | Extensive test files exist (`properties/tests_*.py` — super_admin, messaging, guest_chat, referrals, office_inbox, etc.; `schoolx/accounts/tests.py`). `manage.py test` is very slow (~hours per AGENTS.md — 427 migrations on SQLite); orphaned migrate processes cause `database is locked`. |
| MUQ-051 SEO | VERIFIED (basic) | `sitemap.xml` (`PropertySitemap` + `StaticViewSitemap`), `robots.txt` template (disallows /admin/, /dashboard/, /api/), per-page titles exist in templates (spot-checked). Canonical/OG tags not fully audited. |
| MUQ-052 Final report | THIS DOCUMENT | — |

---

## Fixes Applied in This Session (2026-12-23, working copy `moq-main (3)/moq-main`)

| Fix | Files | Verification |
|---|---|---|
| URL name collisions resolved | `university_activities/urls.py` — `home`/`login`/`register` renamed to `ua_home`/`ua_login`/`ua_register` | `reverse()`: login→`/login/`, home→`/`, register→`/register/`, dashboard→`/dashboard/`; `ua_*` still resolve correctly |
| `@csrf_exempt` removed from `delete_property` | `properties/views.py` (~23237) | Only real caller (`my_posts.html` fetch) sends `X-CSRFToken`; `sub_broker_properties.html` delete link is a GET→405 anyway (pre-existing broken UI, noted) |
| Celery initialized | `dalal_project/celery.py` (new), `dalal_project/__init__.py`, `dalal_project/settings.py` (CELERY_BROKER_URL/RESULT_BACKEND/TASK_ALWAYS_EAGER/TIMEZONE), `requirements.txt` (+celery, +redis) | `django.setup()` + `from schoolx.comms import tasks` OK; broker=`memory://` locally (no REDIS_URL), eager=True under DEBUG; prod uses REDIS_URL |
| DB-backed single-use email tokens | `properties/models.py` (+`EmailActionToken`), migration `0333_emailactiontoken`, `properties/views.py` (`password_reset_request`, `password_reset_confirm`, `register_view`, `verify_email`) | Model test: issue/find/consume/reissue-invalidation all pass; **end-to-end**: POST `/password-reset/` → token row created; GET confirm → 200 from fresh session; POST → password changed, token consumed, replay rejected |
| Login rate limiting on `/login/` | `properties/views.py` `dalal_login_view` — IP-based cache throttle (5 attempts → 15min block), same policy as legacy `login_view` | **Verified live**: attempts 1–5 → normal error; attempts 6–7 → block message (حظر) |
| Private media gated behind auth | `dalal_project/urls.py` — `PRIVATE_MEDIA_PREFIXES` (verification_documents, property_documents, broker_ids, broker_requests, payment_proofs, building_deeds, building_blueprints, chat_attachments, message_files, message_attachments, admin_chats, voice_messages, chat_files, contracts, private) → 404 unless authenticated+active | **Verified live**: `/media/test_img.txt` → 200 anon; `/media/verification_documents/_audit_test.txt` → 404 anon, 200 authenticated. **Remaining**: per-object authorization (any logged-in user can still fetch any private file by URL) + filename randomization — TODO documented in code |

**Remaining P0**: per-object authorization + filename randomization for private media (MUQ-043 second layer — login-gating done); `login_view` (`/login-legacy/`) still `@csrf_exempt`; `SubscriptionService` still stubbed; booking integrity (MUQ-031/032). All session fixes were committed by the parallel Devin session (commits `2784389`, `2624510`, `8a2bc0f`, `94b6754`).

**Note**: local test user `muqtada123` password was changed to `NewPass123!` during end-to-end verification (local dev DB only).

## Remediation Already In Progress (uncommitted changes in working copy, observed 2026-12-23)

`git status` shows uncommitted fixes in `properties/` (in addition to this report):

- `property_detail`: non-`PUBLIC_LISTING_STATUSES` properties now 404 for non-owners/non-staff (was: any slug with `is_active` served).
- `property_payment`: duplicate pending-payment guard added; status now stays `pending_approval` instead of jumping to `paid`.
- `utils.PUBLIC_STATUSES`: draft/paid/pending_approval removed from public listing (was leaking unpublished properties).
- `api_views.property_reservations_api`: reservation list now owner/broker/superuser-scoped (was: any authenticated user could enumerate a property's reservations); `reservation_fee`/`fee_paid` removed from client input (was: client could set fee flags — real vuln, now fixed); `duration_hours` clamped 1–720.
- `hotel_travel_views.create_hotel_booking`: legacy endpoint disabled → `HttpResponseGone` (legacy `HotelBooking` model not merged; prevents crash/abuse).
- `delete_property`: `@login_required` added (still `@csrf_exempt` — remaining defect).

**Action needed**: commit these changes and re-run `manage.py check` + targeted tests; verify no template still expects `paid` status listings (`constants.PUBLIC_LISTING_STATUSES` still contains `'paid'` — legacy rows may remain publicly listed via API/map paths).

## Confirmed Defects — Priority Order

### P0 — fix first

1. **MUQ-043 — Public media exposes sensitive documents.** `/media/` serves `verification_documents/`, `property_documents/`, `broker_ids/`, `payment_proofs/`, `chat_attachments/` etc. unauthenticated with guessable filenames. → Move private uploads to a protected location (separate `PRIVATE_MEDIA_ROOT` + authorized view, or S3 with presigned URLs); randomize stored filenames.
2. **MUQ-039 — Email tokens stored in session.** Password-reset and email-verification links only work in the requesting browser session → effectively broken; plus no rate limit on the real `/login/` (`dalal_login_view`). → Move tokens to DB model (pattern exists: `schoolx/accounts/password_reset.py`), add login throttling.
3. **MUQ-023 — `@csrf_exempt` on `delete_property`** (`views.py:23131`) and legacy `login_view`; staff-vs-broker permission conflicts on edit/add/delete paths; `SubscriptionService` is a stub returning `True` everywhere.
4. **URL name collisions** — `login`/`register`/`home` resolve to `university-activities` routes; `next` param dropped; users redirected to wrong pages after login/register/logout.
5. **MUQ-005/047 — Celery absent** from `requirements.txt` and project config; `schoolx/comms` tasks cannot run.

### P1

6. **MUQ-031/032 — No booking integrity.** No date validation (past dates accepted), no capacity/overlap checks for resort or hotel bookings; `int()` crashes on bad input; resort notification link points to a non-existent route.
7. **MUQ-016 — Unguarded `int()`/`float()` on POST data** in booking/review views → HTTP 500s.
8. **MUQ-017–022 — Icon standardization ~<20%**, not ~50%: 6,933 emojis across 525 templates; icon CSS linked by only ~14 templates.
9. **MUQ-045 — Cold-start performance**: first request after boot takes ~18s (heavy app registry); warm ~1.4–2s for home. Needs production measurement.

### Verified working (do not rebuild)

- Django system check clean; all migrations applied; health endpoint; cookie/security headers config; messaging participant isolation; audit logging without secrets; sitemap/robots; Leaflet maps; medical PHI audit logging; schoolx login throttling + password-reset token design (DB-backed, single-use — the model to copy for MUQ-039).

### Blocked / needs environment

- MUQ-005 Railway logs; MUQ-045/046 production timings; MUQ-048 restore test; MUQ-050 full regression run; browser-level MUQ-009–016 pass (local smoke only so far).

---

## Live Smoke-Test Results (2026-12-23, local runserver + production GETs)

Local (`http://127.0.0.1:8000`, `C:\Python314\python.exe manage.py runserver`):

| Check | Result |
|---|---|
| `GET /health/` | 200 (~0.5s) |
| `GET /` (home) | 200 — first hit ~17.8s cold, ~1.4–2s warm |
| `GET /login/` `/register/` `/sitemap.xml` `/robots.txt` | 200 |
| `GET /property/prop-1-1/` | 200 (~2.3s) |
| `GET /salons/` `/products/` `/medical/` `/cinema/` `/flma/` `/fiers/` | 200 |
| `GET /schoolx/` | 302 (redirect to frontend/login) |
| `GET /properties/` | 404 — expected: no such route; properties live under `/` and `/property/<slug>/` |
| `GET /dashboard/` unauthenticated | 302 → `/university-activities/auth/login?next=/dashboard/` (**URL collision defect, live**) |
| `POST /login/` bad credentials | 200 + Arabic error "اسم المستخدم أو كلمة المرور غير صحيحة"; CSRF enforced (403 without token) |
| `POST /login/` × 7 failed attempts | All 200 with error — **no lockout/rate limit confirmed live** |
| `GET /password-reset-confirm/` no args | 302 → `/university-activities/auth/login` (**collision defect, live**) |
| `GET /verify-email/` no args | 302 → `/university-activities/auth/login` (**collision defect, live**) |
| `GET /media/` | 404 (no directory listing — good) |

Production (`https://mymuq-production.up.railway.app`, GET only):

| Check | Result |
|---|---|
| `GET /health/` | 200 (~6s) |
| `GET /` | 200 (~2s) |
| `GET /login/` | 200 (~2s) |

Local DB contents: 5 properties (all `published`), 0 hotels, 0 resorts, 0 jobs, 16 users — data-dependent modules (E/F) cannot be fully exercised locally.

---

## Recommended next batches

1. **Batch 1 (P0 security)**: private media isolation + filename randomization; DB-backed reset/verify tokens; remove `@csrf_exempt`; fix URL name collisions (namespaces or unique names).
2. **Batch 2 (P0 functional)**: broker add/edit/delete path clarification; booking date/capacity/overlap validation; Celery setup or removal of dead tasks.
3. **Batch 3 (P1 UX)**: browser regression of home/search/property detail/login/register; icon replacement wave by template.
4. **Batch 4**: production log review, backup restore drill, load measurement.
