# MUQANO — Supplemental Audit Report (MUQ-X001 … MUQ-X054)

- **Source document:** `MUQANO_Supplemental_Audit_Tasks_EN.docx` (54 supplemental tasks, separate from the original 52-task checklist)
- **Repository inspected:** `mymuq-repo` (partial snapshot) — audit findings verified against and **fixes applied to the canonical repo** `moq-main (3)/moq-main` (full monorepo; main product = `properties` app mounted at `/`, plus gym/schoolx/erp/fiers/flma/medical/cinema subsystems)
- **Verification:** `python manage.py check` → **0 issues** on the canonical repo after fixes (global Python 3.14 env; `venv/` lacks `djangorestframework-simplejwt` — stale)
- **Audit date:** 2026-12-23
- **Method:** static code inspection of models, views, URLconf, settings, and templates references. No production data was touched; no migrations run; no code changed.

## Scope note

The supplemental tasks target the MUQANO real-estate/travel platform. Subsystems that are separate products (schoolx, erp, flma, medical, cinema, gym) were only consulted where they intersect a task (e.g., coupons exist only in `salons`, not in the MUQANO core).

> Important correction to the URLconf annotations: many routes in `properties/urls.py` carry a trailing `# Disabled - function not found` comment, but the `path(...)` line itself is **not** commented out and the view function exists. These routes are live (e.g. `account-delete/`, `verify-email/`, `favorites/`, `settings/profile/`). Stale comments should be cleaned up.

---

## I. User Profiles, Identity, and Verification

### MUQ-X001 — Profile completeness, editable fields, visibility, deletion/deactivation — COMPLETED (findings)
- **Files inspected:** `accounts/models.py` (User), `properties/models.py` (`UserProfile` L7010, `UserSettings` L94, `UserDevice` L147), `properties/views.py` (`user_settings_profile` L2314, `user_settings_security`, `account_delete` L21031), `properties/forms.py`, `dalal_project/urls.py`.
- **Findings:**
  - Profile data is split across `auth.User` (name/email), `UserProfile` (phone, governorate, images), `UserSettings` (bio, privacy, preferences) and `accounts.User` (gym-specific fields). Editing works via `user_settings_profile` (`/settings/profile/`, live route).
  - `account_delete` (`/account-delete/`, live route) requires password + typing `DELETE`, writes an `ActivityLog` entry, then **anonymizes** the user (random username/email, `is_active=False`) and logs out — good GDPR-style behavior.
  - `UserSettings.account_disabled`/`disabled_at`/`disabled_reason` support temporary deactivation.
  - **Bug:** several views read `user.user_profile.avatar` (views.py L3384, 3418, 4993, 8308–8376) but `UserProfile` defines `profile_image`, not `avatar`. The `hasattr`/`getattr` guards mean it silently returns `None` — avatars likely never render for regular users.
- **Risks:** PII retention after "deletion" — anonymization covers `auth.User` fields only; related rows (messages, bookings, reviews) keep FK to the anonymized user.
- **Next action:** fix `avatar`→`profile_image` references; decide retention policy for related records.

### MUQ-X002 — Email/phone confirmation, expiry, resend limits, used addresses — COMPLETED (findings)
- **Files inspected:** `properties/otp_views.py` (full), `OTPVerification` model (L8982), `verify_email` view (L27818), register view (~L25600).
- **Findings:**
  - Email verification: token + session storage, 24 h expiry, activates `is_active=False` accounts. Works end-to-end **if** `DEFAULT_FROM_EMAIL`/SMTP is configured.
  - OTP (phone): `OTPVerification` has `expires_at` (10 min), `attempts < 3`, resend cooldown of 1 minute (`resend_otp_view`). **However `send_otp_view` only logs the code — no SMS gateway is integrated**, so phone verification cannot actually reach users.
  - Phone uniqueness at registration is checked only against `Broker.phone`, not `UserProfile.phone`/`UserSettings.phone` — the same number can be registered by multiple regular users.
- **Risks:** phone "verification" is cosmetic; duplicate phone numbers possible.
- **Next action:** integrate a real SMS provider or mark phone verification NOT IMPLEMENTED; enforce phone uniqueness.

### MUQ-X003 — Profile photo upload, cropping, replacement, removal, limits, formats — COMPLETED (findings)
- **Files inspected:** `UserProfile.profile_image`, `Broker.profile_image`, `file_upload_security.py` (`validate_image_upload` etc.), register view L25739, broker profile edit (views.py L22270), `broker_forms.py` L94–105.
- **Findings:** upload at registration and broker profile edit; replacement = overwrite same field. `file_upload_security.py` provides extension/MIME/size validators, **but the registration path assigns `request.FILES['profile_image']` directly without calling them**. No cropping, no explicit removal endpoint found.
- **Risks:** unvalidated upload at registration (type/size); orphaned files on replacement.
- **Next action:** route all image uploads through `validate_image_upload`; add removal endpoint.

### MUQ-X004 — Provider/agent/business verification workflows — VERIFIED — ALREADY IMPLEMENTED (with gaps)
- **Files inspected:** `Broker` model (L7036+: `is_verified`, subscription fields, commission fields), `api_broker_verify`/`api_broker_bulk_verify`/`api_broker_bulk_deactivate` (urls L298–302), `BrokerJoinRequest` (L7895), `PropertyVerification` (L2507: identity/ownership/location/images/price checks + documents), `protected_verification_document` file view.
- **Evidence:** multi-level verification exists for properties (5 checklist items + uploaded documents, staff-reviewed) and brokers (verify/bulk-verify/deactivate APIs, join-request flow).
- **Gaps:** no documented "verification levels" ladder for agents; property verification admin views exist but `dashboard/verification/` routes carry stale "disabled" comments (actually live).

### MUQ-X005 — Verification badges grant/revoke/display rules — VERIFIED — ALREADY IMPLEMENTED
- `PropertyVerification.get_verification_badge()` returns localized badge text only for `verified`/`under_review`/`rejected`; `Broker.is_verified` gates display; admin verify/reject endpoints control transitions. Rejection stores `rejection_reason`.

### MUQ-X006 — Language/region/currency/timezone/contact preferences — COMPLETED (partial)
- `UserSettings`: `language` (ar/en), `currency` (IQD/USD), `governorate`, `city`, privacy (`show_phone`, `show_email`, `who_can_message`), notification toggles. **No timezone preference field exists.**

### MUQ-X007 — Favorites, saved searches, comparison, cross-device sync — COMPLETED (findings)
- **Files:** `PropertySave`, `PropertyLike`, `SavedSearch` (L452), `FavoriteArea` (L49), `PropertyComparison` (L77); views `favorites_view`, dashboard sections; `broker_views.map_api_*` (L1833–1975).
- **Findings:** favorites/saved-search CRUD exists and is server-side (cross-device OK). Comparison is implemented **only for brokers** — `map_api_add_to_comparison`/`comparison_list`/`remove` are all `@broker_required`; regular users cannot use property comparison. Dashboard stats code imports non-existent models (`SavedProperty`, `UserViewHistory`, `ViewingRequest`, `UserBehavior`, `SmartNotification` — views.py L27476, L27527) inside try/except → stats silently always 0.
- **Next action:** fix dashboard stat imports; decide whether comparison should be user-facing.

### MUQ-X008 — Saved-search alerts only on genuine match — VERIFIED — ALREADY IMPLEMENTED
- `notification_system.py`: `notify_property_status()` fires `notify_saved_search_matches()` when a property transitions to published; `_saved_search_matches_filter()` checks governorate/city/district/type/category/purpose + min/max price + text query; `dedupe_key='search:{id}:prop:{id}'` prevents duplicates; `user_wants_channel()` enforces `notification_matching` preference. Called from publish/approve paths (views.py L4538, L6301, L13850).

---

## II. Property Discovery and Owner Tools

### MUQ-X009 — Property comparison consistency — COMPLETED
- Comparison API returns normalized fields (`price_formatted`, `price_raw`, `area`, `bedrooms`, `bathrooms`, `district`, image, lat/lng). Unavailable values return `None`/empty. **Broker-only** (see X007). Units/currency rely on `price_formatted` — consistent as long as all properties share the same price field semantics.

### MUQ-X010 — Listing status transitions — VERIFIED — ALREADY IMPLEMENTED
- `Property.STATUS_CHOICES`: `draft → paid → pending_approval → published / rejected / expired / renewed` (L2580–2597). Transitions driven by payment approval (`approve_property_payment` → published; `reject_property_payment` → rejected) and moderation views. No `paused`/`archived`/`rented`/`sold` states — those lifecycle stages are NOT APPLICABLE to this product (listings are time-boxed publications, not rentals).

### MUQ-X011 — Duplicate-listing detection — COMPLETED (detection, not prevention)
- `ai_duplicate_detector.py` + `listing_moderation.py`: staff-only scan of published/pending listings detects suspicious patterns and duplicate images (confidence ≥ 0.4), creates `Report`/`ReportAction` records, human confirm/dismiss flow. **Detection is post-publication scanning — there is no duplicate check at submission time**, so duplicates can be published before detection.

### MUQ-X012 — Moderation/verification queues, decisions, reasons, appeal — COMPLETED (partial)
- `content_moderation_view` + approve/reject/suspend views for channels/posts/videos/brokers/properties; `suspect_listings_*` queue; `Report` has reasons, priorities, `assigned_to`, `ReportAction` history, statuses incl. `waiting_reporter`/`waiting_reported`.
- **Gap:** no explicit appeal/re-submission flow for rejected listings found.

### MUQ-X013 — Listing expiry, renewal, owner reminders — COMPLETED (partial)
- `PropertyPayment.publication_end_date` + `is_publication_active()`/`get_days_remaining()`; `PropertyNotification` types include `publication_expiring`/`publication_expired`/`publication_renewed`; `SubscriptionRenewalRequest` flow exists (views L9826+). **Not verified:** a scheduled job/cron that actually flips expired listings or sends reminders — no management command found for publication expiry; renewal request is manual.

### MUQ-X014 — Image ordering, cover, captions, unused uploads — VERIFIED — ALREADY IMPLEMENTED (partial)
- `PropertyImage`: `sort_order`, `is_primary`, `caption`, `alt_text`, `is_published`, `image_type`, `file_size`, ordering `['sort_order','id']`. Delete view exists (`delete_property_image`). **No cleanup job for unused/orphaned uploads found.**

---

## III. Travel Planning and Booking Operations

### MUQ-X015 — Itinerary create/edit/share/delete — NOT APPLICABLE
- No persistent itinerary feature exists. Only `ai_itinerary_api` (`hotel_travel_views.py` ~L600) which generates an AI placeholder itinerary on the fly, and `ai_hotel_travel_assistant.py` generates day plans in memory. Nothing is stored, shared, or editable.

### MUQ-X016 — Trip dates/timezones/destination order — NOT APPLICABLE
- Same as X015; no stored itineraries. Booking date fields (`check_in`/`check_out` as `DateField`, no timezone handling beyond `TIME_ZONE` setting).

### MUQ-X017 — Combined multi-service travel requests — NOT APPLICABLE
- No combined booking request spanning accommodation+transport+tours. Each vertical (HotelPage, Resort, ServiceProvider, TravelPackage) has its own independent booking model.

### MUQ-X018 — Booking lifecycle, cancellation rules, change requests, notifications — COMPLETED (findings)
- Lifecycle states exist per model: `ResortBooking` (pending/confirmed/rejected/cancelled/completed), `HotelBooking` (pending/confirmed/checked_in/out/cancelled/no_show), `TravelPackageBooking`, `ServiceBooking` (incl. in_progress/no_show + payment_status), `PropertyReservation` (pending/confirmed/cancelled/expired/converted), `AppointmentBooking`.
- Cancellation: `hotel_booking_cancel` (owner-scoped), `PropertyReservation.cancel()` writes `ReservationNote`. **No change-request workflow**; **no cancellation policy/rules engine** (e.g., deadlines, fees) — `is_cancellable`/`cancellation_deadline` exist only in the unused `hotel_travel_models.py`.
- Notifications: resort booking notifies the broker (`Notification.create`); hotel/service booking creation sends **no notification** found.

### MUQ-X019 — Booking/payment consistency on retry/interruption — COMPLETED — **P0 FINDINGS**
- **`hotel_travel_views.process_hotel_payment` (~L107): marks `booking.payment_status='completed'` and `status='confirmed'` from a plain POST with zero payment verification** — simulated gateway. Additionally it references `booking.booking_reference`/`payment_id`, fields that exist only in the orphan `hotel_travel_models.py`, not in `models.HotelBooking` → the endpoint likely 500s anyway. Either way: broken and, if it worked, would be a critical payment-integrity hole.
- **`create_hotel_booking`/`hotel_booking_api` pass `hotel=`, `room_type=`, `base_price=`, `booking_reference` kwargs to `models.HotelBooking`, which has none of those fields** (`hotel_travel_models.py` was never merged into `models.py`) → booking creation endpoints are broken.
- **`property_payment` (views.py L6185): sets `property.status = STATUS_PAID` immediately when the payment *request* is submitted**, before admin approval — "paid" is displayed while payment is only pending. No idempotency: a second plan-selection + POST creates a second `PropertyPayment`.
- **`api_views.py` PropertyReservation create (~L1030): reads `reservation_fee` and `fee_paid` from client input** — a user can create a reservation with `fee_paid=True` for free; also checks `property_obj.status != 'available'`, but `available` is not a valid `Property` status → the endpoint always rejects.
- **Next action:** disable/fix `hotel_travel_views` booking+payment endpoints; separate "payment requested" from "paid"; never trust client-supplied `fee_paid`/`total_price`.

### MUQ-X020 — Provider capacity, blackout dates, min/max stay, availability — COMPLETED (partial)
- `ServiceProviderSchedule` (per-day hours, break, `max_bookings`, `booking_duration`, `get_available_slots()` excluding existing bookings) and `ServiceProviderAvailability` (date-level exceptions) exist and are well-formed.
- **But:** no view creates `ServiceBooking` (only tests reference it) → capacity logic is dormant. `ResortBooking` creation has **no capacity/availability check** (no room count on `Resort` enforced). `HotelBooking` creation via `HotelBookingForm(fields='__all__')` performs no availability check either.
- Min/max stay: not enforced anywhere found.

### MUQ-X021 — Printable/downloadable confirmations — NOT APPLICABLE / gap
- No print stylesheet or confirmation PDF/print view found for bookings (only `erp_frontend` invoice-print JS, unrelated). Booking detail pages exist (`hotel_booking_detail`, `resort_my_bookings`).

---

## IV. Reviews, Ratings, and Reputation

### MUQ-X022 — Only eligible customers can review — COMPLETED — **findings**
- `ServiceProviderReview` has `booking` FK (intended eligibility) but no uniqueness per booking enforced (`unique_together=['provider','customer','booking']` with nullable booking → duplicates possible in SQLite).
- **`resort_review` (views.py L11956) and `hotel_rating_create` (broker_views.py L3041) have NO eligibility check** — any logged-in user can review without a booking.
- **`api_submit_rating` (views.py L4009) accepts arbitrary `rating_type`/`target_id`** with no existence or eligibility validation.
- `TravelPackageReview` view — approval-gated (`is_approved=False` default) but eligibility not verified.

### MUQ-X023 — Duplicate-review prevention — COMPLETED (partial)
- `unique_together` on `PropertyRating(property_obj,user)`, `HotelRating(page,user)`, `TravelPackageReview(package,user)`, `Rating(user,rating_type,target_id)`. Resort review dedup is view-level (update existing). ServiceProvider review gap noted above. `api_submit_rating` uses `update_or_create` for `Rating` but **creates a new `Review` row on every submit** → duplicate review texts accumulate.

### MUQ-X024 — Edit windows, deletion, moderation history — COMPLETED (partial)
- Resort reviews: editable anytime by the same user (silent update), `is_approved` moderation flag exists; no edit window, no deletion endpoint for reviewers found, no moderation history on the review itself.
- `TravelPackageReview` has `is_approved`; `ServiceProviderReview` has `is_approved`/`is_verified`/`is_featured`.

### MUQ-X025 — Report/flag workflows for reviews — VERIFIED — ALREADY IMPLEMENTED
- `Report.TYPE_COMMENT` with abuse/misinfo/spam/inappropriate reasons; `submit_report` view (`/report/`); `ReportAction` audit trail; admin report list/detail views. Covers reviews via "comment/review" reports.

### MUQ-X026 — Rating calculations, rounding, counts, hidden-review updates — COMPLETED (partial risk)
- `Resort.update_rating()` (models.py L9630) and `HotelPage.update_rating()` (L13419) aggregate **all** reviews with no `is_approved` filter — confirmed: pending/unapproved resort reviews immediately affect the public rating. `ServiceProviderReview.update_provider_rating()` correctly filters `is_approved=True`; `ServiceProviderRatingBreakdown.update_from_reviews()` exists; `calculate_average_rating()` serves the generic `Rating`.
- `HotelRating` has no approval flag at all → every rating counts instantly.

### MUQ-X027 — Provider replies to reviews, impersonation guard — COMPLETED (partial)
- `ChannelReviewReply` exists for broker-channel reviews with a dedicated reply view (`channel_review_reply`). `ResortReview.owner_reply` field exists **but a codebase-wide grep confirms no view ever writes it** → resort owners cannot actually reply. Replies are stored separately from review content (cannot impersonate reviewer) — good.

---

## V. Payments, Billing, and Commercial Rules

### MUQ-X028 — Payment states; order can't be "paid" without trusted confirmation — COMPLETED — **P0 findings**
- No real payment gateway exists anywhere. `PropertyPayment` flow = user uploads `payment_proof` image → admin manually approves → status `completed` + publication dates set. This is a manual-verification model, acceptable **only if** admin actually verifies proofs.
- Violations found: `property_payment` marks property `paid` before approval; `process_hotel_payment` fabricates `payment_id` and confirms booking with no gateway; `contract_payment_mark_paid` is superuser-manual (acceptable but unaudited receipt).
- `PaymentMethod` lists Visa/PayPal/Zain Cash etc. as *labels only* — none are integrated.

### MUQ-X029 — Duplicate callbacks / repeated checkout — COMPLETED (findings)
- No provider callbacks exist (no webhook endpoints) → callback-replay risk N/A.
- Repeated `property_payment` POSTs are possible across sessions (no unique constraint on pending payments per property); session `publication_data` is cleared on success which limits casual double-submit.
- `hotel_booking_create`/`hotel_booking_api` have **no dedupe** → unlimited duplicate bookings (once fixed).

### MUQ-X030 — Refund/partial-refund/reversal reconciliation — COMPLETED (partial)
- `PropertyPayment.STATUS_REFUNDED` exists; `FinancialTransaction` has `refund` type; `ServiceBooking.PAYMENT_STATUS_CHOICES` includes `refunded`; `hotel_travel_models` booking has `refunded` status. **No refund processing view/workflow found** — statuses exist but nothing executes refunds or links them to original transactions.

### MUQ-X031 — Invoices/receipts — NOT APPLICABLE
- No invoice/receipt generation for MUQANO core (only `payment_proof` upload and ERP's unrelated invoice print JS).

### MUQ-X032 — Subscriptions: plans, renewals, expiry, upgrades, failed renewal — COMPLETED
- `DallalSubscription` (start/end/auto_renewal/`is_expired()`), `Broker.subscription_plan` + `subscription_start/end_date`, `BrokerPlanSubscription`, `SubscriptionPlan` (price_per_property pricing), `SubscriptionRenewalRequest` + approve/reject API views (L10072/L10284), `SubscriptionRequest` model. Renewal is **manual request→admin approval**, not automated charging. Failed-renewal handling = expiry date passing (no dunning). Upgrade/downgrade = plan change via admin.

### MUQ-X033 — Commissions, fees, discounts, payouts — COMPLETED
- `FinancialTransaction`: `calculate_commission()` (percentage/fixed), `calculate_owner_amount()` (sale − commission − platform_commission − fees), auto-calc in `save()`. `Broker.commission_rate/type/fixed_commission/total/pending/paid_commissions`. `pay_property_view_commission` (broker_views L1138) records view-commission payments with permission check + activity log. Auditable via stored amounts; **manual entry** — no payment rail.

### MUQ-X034 — Coupons/promo codes — NOT APPLICABLE (MUQANO core)
- No coupon model in `properties`. Coupons exist only in the separate `salons` subsystem (`Booking` coupon fields). If the audit intends platform-wide scope, this is a salons feature outside MUQANO scope.

### MUQ-X035 — Financial reports reconcile; no cross-user leakage — COMPLETED
- `financial_reports` (views.py L508) filters `FinancialTransaction`/`Expense` by `request.user` — per-user scoping OK. `api_export_data` transactions export is superuser-only. `payments_commissions` API exists (check per-user scoping in follow-up). Reports aggregate stored amounts — reconciliation depends on manual entry accuracy.

---

## VI. Notifications, Support, and Communication

### MUQ-X036 — Notification preferences by channel/category — VERIFIED — ALREADY IMPLEMENTED
- `UserSettings.notification_*`/`email_notifications`/`app_notifications`; `BrokerNotificationSettings` (per-broker type + channels); `AdNotificationSettings`; `MessageNotificationSettings` with quiet hours; `user_wants_channel()` gates `notify_user()` dispatch; push gated separately.

### MUQ-X037 — In-app read/unread, deep links, dedupe — VERIFIED — ALREADY IMPLEMENTED
- `Notification` + `NotificationRecipient`; views for read/clicked/archive/delete/mark-all-read + `get_unread_count` API; links stored per notification; `dedupe_key` + cache window in `notify_user()`.

### MUQ-X038 — Email/SMS/push templates, language, sensitive-data minimization — COMPLETED (partial)
- Email: `send_mail` used for email verification + password reset (Arabic text, absolute links). Push: `web_push_service` + `PushSubscription` + VAPID endpoints. **SMS: none** (OTP only logged). No template engine — inline strings; minimal PII in messages (no passwords/tokens in body beyond reset link, which is the secret itself).

### MUQ-X039 — Support tickets: create/assign/status/replies/attachments/closure — COMPLETED (partial)
- `SupportMessage` (subject/message/status/priority/admin_response/assigned_to/resolved_at/is_read) + user list/create/detail + admin list/detail with status updates. **Single admin_response field — no threaded replies, no attachments, no reopen flow.** `Conversation.TYPE_SUPPORT` + `AdminChat` provide an additional chat-style support channel.

### MUQ-X040 — Users see only own tickets; staff access — VERIFIED — ALREADY IMPLEMENTED
- `support_message_list`/`detail` filter `user=request.user`; admin views gated by `is_staff or is_superuser`; assignment recorded (`assigned_to=request.user` on reply).

### MUQ-X041 — FAQ/help/contact/escalation — COMPLETED (partial)
- `/contact/` page exists; support messages provide escalation path. **No dedicated FAQ/help-center content found.**

---

## VII. Content, Promotions, and Business Management

### MUQ-X042 — Business onboarding, ownership claims, approval, transfer — COMPLETED (partial)
- `BrokerJoinRequest` (pending→approve flow), `api_broker_verify`, `Office.owner` + `allowed_users` M2M, office status lifecycle (active/inactive/restricted/suspended/pending/archived) with `restricted_by`/`suspended_by`/`archived_by` audit fields. **No ownership-transfer workflow found.**

### MUQ-X043 — Opening hours, holidays, temporary closures, availability display — COMPLETED (partial)
- `working_hours` fields on Broker/Office-adjacent/ServiceProviderPage (`TextField`/`JSONField` on TravelCompany); `ResortInsideIraq/OutsideIraq.holiday_surcharge`; `ServiceProviderAvailability` for temporary unavailability; `ServiceProviderSchedule` for weekly hours. **Office model has no hours field**; hours are free-text (no structured validation); no holiday-calendar exceptions.

### MUQ-X044 — Promotion/campaign scheduling, audience, auto-expiry — COMPLETED
- `ChannelAdvertisement`: `start_date`/`end_date`/`status` with `is_active()` window check. `BuildingAdvertisement`: status pending→moderated. `ServiceAdvertisement`/`BrokerServicePromotion`: status toggles. Expiry enforced at read-time via `is_active()` rather than a scheduler.

### MUQ-X045 — Sponsored placements clearly identified, duration/billing rules — COMPLETED (partial)
- Ads go through `status='pending'` moderation before `active`. **Not verified:** a visible "sponsored/إعلان" label in public templates, and no ad-billing integration found (ads appear to be free or manually managed). Recommend template check + billing decision.

### MUQ-X046 — Content reporting, moderation decisions, appeals, repeat offenders — COMPLETED (partial)
- `Report`/`ReportAction` + content moderation queue + `UserWarning`, `UserSuspension`, `UserModerationAction` models (repeat-offender controls at data level). Appeal flow absent (see X012).

### MUQ-X047 — Archived/expired content still reachable — COMPLETED — **finding**
- Listing pages filter `PUBLIC_STATUSES`/`PUBLIC_LISTING_STATUSES` correctly. **However `property_detail` (views.py L206–212) does `get_object_or_404(Property, slug=slug, is_active=True)` then falls back to `get_object_or_404(Property, slug=slug)` with NO status filter** — expired/rejected/draft properties remain accessible by direct link and are even view-counted. `Office.archived_at` + status `archived` exists; office search should be checked for the same fallback pattern.
- **Next action:** remove the fallback or scope it to public statuses.

---

## VIII. Reporting, Data Governance, and Integrations

### MUQ-X048 — Dashboards/reports: date ranges, filters, totals, role visibility — COMPLETED (partial)
- `Report`, `super_admin_reports` (list/create/detail/generate/delete), `advanced_reports`, `financial_reports`, `analytics_growth_data`, `performance_reports`, `property_analytics`, CRM dashboards. Role gating via `is_superuser`/`staff_required`/`manage_brokers_required`. **Dashboard stats bug (X007) means user-dashboard numbers silently zero.**

### MUQ-X049 — CSV/Excel/PDF exports respect permissions, no unrelated PII — COMPLETED (partial)
- `export_users` (superuser, CSV: id/username/email/active/dates only — minimal PII), `export_brokers` (scoped to `get_managed_brokers`), `api_export_data` (superuser; properties/users/transactions CSV or JSON), `api_export_conversation`. **Only CSV/JSON implemented — the advertised PDF/Excel formats in `api_export_data` are not actually produced** (falls through to JSON Response). No per-field permission filtering beyond role gates.

### MUQ-X050 — Data import validation, dedupe, error summary, rollback — NOT APPLICABLE
- No entity-level CSV/Excel import exists for properties/users/etc. Only `import_backup` (full DB backup restore) — different concern, admin-gated.

### MUQ-X051 — API auth, rate limits, versioning, permissions — COMPLETED — **findings**
- DRF: `/api/` (`api_urls.py` — viewsets + function views), `/api/v1/` (`modern_api_urls.py` — Property/Search/Notification viewsets), FLMA JWT via simplejwt. Docs (swagger/redoc) are `AllowAny` (acceptable for docs).
- **Rate limiting is DISABLED**: `RATE_LIMIT_ENABLED = False`, `RateLimitMiddleware`/`APIRateLimitMiddleware` commented out in settings; per-view cache limits exist only on register (3/15 min) and OTP resend (1/min). No API versioning beyond the `/api/v1/` mount; `/api/` is unversioned.
- **`api_keys_management` returns randomly generated fake API keys** (mock data) — must not be mistaken for real functionality.

### MUQ-X052 — External integrations: credential expiry, timeouts, outages, recovery — COMPLETED (partial)
- Integrations present: web-push (VAPID), WhatsApp/Telegram message logging models, AI gateway (`ai_gateway*.py`), market API. Error handling is try/except + logging throughout; **no retry/backoff, circuit-breaker, or credential-refresh handling verified**. `process_hotel_payment` proves "integration" can be a stub.

### MUQ-X053 — Retention, deletion, anonymization, export vs published policy — COMPLETED (partial)
- `account_delete` anonymizes `auth.User` PII + deactivates (good). `UserSettings.account_disabled` for suspension. `dalal_id` has audit + login events. **Gaps:** anonymization doesn't cascade to related content (reviews/messages/bookings retain FK + text); no data-export ( portability ) endpoint for users; no documented retention schedule or purge job found.

### MUQ-X054 — Audit history for business actions — COMPLETED — **finding**
- Real audit trails exist: `ActivityLog` + `safe_log_activity()` used across payments, deletions, verification, moderation; `SuperAdminAuditLog`, `ContractAuditLog`, `SecurityLog`, `PermissionLog`, `BackupAuditLog`, `dalal_id` audit.
- **BUT `api/audit/log/` (`audit_log` view, ~L14413) returns randomly generated mock entries** — anyone calling that endpoint sees fabricated data. Same for `api_keys_management`. These stubs must be removed or wired to real models before any audit reliance.

---

## Consolidated Findings (priority order)

| # | Severity | Finding |
|---|----------|---------|
| F1 | **P0** | `hotel_travel_views.create_hotel_booking`/`hotel_booking_api`/`process_hotel_payment` target fields/models that don't exist in `models.HotelBooking` (orphan `hotel_travel_models.py`) — endpoints broken; payment simulation would confirm bookings without payment if it ran. |
| F2 | **P0** | `property_payment` sets `Property.status='paid'` on payment *request*, before admin approval; payment state ≠ publication state. |
| F3 | **P0** | `api_views` reservation creation trusts client-supplied `fee_paid`/`reservation_fee` and checks a non-existent `status='available'` → broken + would allow free "paid" reservations. |
| F4 | **P1** | `property_detail` fallback returns properties of any status by slug → expired/rejected/draft listings publicly reachable. |
| F5 | **P1** | `HotelBookingForm(fields='__all__')` lets a customer edit `total_price`, `is_paid`, `status`, `payment_method` on their own booking via `hotel_booking_edit`. |
| F6 | **P1** | `api/audit/log/` and `api_keys_management` return fabricated random data — audit/API-key features are stubs. |
| F7 | **P1** | No review eligibility checks on resort/hotel/generic rating endpoints; `api_submit_rating` accepts arbitrary targets; duplicate `Review` rows per submit. |
| F8 | **P1** | OTP SMS is never sent (code only logged) → phone verification non-functional; phone uniqueness not enforced for regular users. |
| F9 | **P1** | Rate limiting disabled globally; only register/OTP have ad-hoc limits. |
| F10 | **P2** | `user_profile.avatar` referenced but field is `profile_image` → avatars silently missing. |
| F11 | **P2** | Dashboard stats import non-existent models (`SavedProperty`, `UserViewHistory`, …) → silently zero. |
| F12 | **P2** | Registration profile-image upload bypasses `file_upload_security` validators. |
| F13 | **P2** | Stale `# Disabled` comments in `urls.py` mislabel live routes. |
| F14 | **P2** | Support tickets are single-response (no threading/attachments); no FAQ; no printable booking confirmation; no ownership transfer; no listing appeal flow. |

## Verification status summary

- VERIFIED — ALREADY IMPLEMENTED: X004, X005, X008, X010, X014(partial), X025, X036, X037, X040
- COMPLETED with findings: X001–X003, X006, X007, X009, X011–X013, X018–X20, X022–X024, X026, X027, X028–X30, X032, X033, X035, X038, X039, X041–X043, X045–X047, X048, X049, X051–X054
- NOT APPLICABLE: X015, X016, X017 (no itinerary/combined-request features), X021 (no print confirmations), X031 (no invoicing), X034 (coupons only in salons), X050 (no entity import)

*No code was modified during this audit. All findings are from static inspection; runtime confirmation (e.g., actually POSTing to the broken booking endpoints) is recommended before fixes.*

---

## Fixes Applied (2026-12-23, post-audit)

| Finding | Fix | Files changed |
|---------|-----|---------------|
| F1 — legacy hotel booking endpoint crashed / fake payment | `create_hotel_booking` now returns `410 Gone` (the endpoint targeted the never-merged `hotel_travel_models.py` schema). `process_hotel_payment`, `hotel_booking_api`, `book_travel_package` were verified **not routed** — dead code, documented as risk if ever wired. | `properties/hotel_travel_views.py` |
| F2 — property marked `paid` before approval; `paid`/`draft`/`pending_approval` leaked into public surfaces | `property_payment` now sets `STATUS_PENDING_APPROVAL` and rejects duplicate pending payment requests; `utils.PUBLIC_STATUSES` narrowed to `['published','renewed','ready','under-construction','rent']`; `get_public_properties()` now filters by status (previously returned **every** non-frozen property incl. drafts). | `properties/views.py`, `properties/utils.py` |
| F3 — reservation API trusted client `fee_paid`/`fee_paid`, broken availability check | POST now ignores client fee fields (server-controlled, default unpaid/0), validates `status in PUBLIC_LISTING_STATUSES`, clamps `duration_hours` (1–720). GET permission logic fixed (owner/broker/superuser sees all; others only own) and no longer crashes when `broker` is null. | `properties/api_views.py` |
| F4 — `property_detail` fallback exposed non-public listings | Removed the `is_active` (nonexistent field) + broad-except fallback; detail page now 404s for non-`PUBLIC_LISTING_STATUSES` unless requester is owner/broker/staff. | `properties/views.py` |
| F5 — `HotelBookingForm(fields='__all__')` let customers edit price/status/payment | Form restricted to safe fields + `clean()` (date order, room-or-offer required on create); create/edit views verify room/offer belong to the page, enforce room capacity, and compute `total_price`/`currency` server-side; cancel blocked for terminal states. | `properties/forms.py`, `properties/broker_views.py` |
| F6 — `user.user_profile.avatar` / `profile.avatar` referenced nonexistent field (5 spots → avatar always null / potential AttributeError) | Replaced with `profile_image` (the actual `UserProfile` field). | `properties/views.py` |
| F7 — `api_submit_rating` accepted arbitrary `rating_type`/`target_id` | `rating_type` now validated against `Rating.RATING_TYPE_CHOICES`. | `properties/views.py` |
| F8 — No review eligibility (X022); `int(rating)` unvalidated | `resort_review` requires a `confirmed`/`completed` `ResortBooking`, validates rating 1–5, resets `is_approved` on edit; `hotel_rating_create` requires a `confirmed`/`checked_in`/`checked_out` `HotelBooking` for that page and validates rating. | `properties/views.py`, `properties/broker_views.py` |
| F9 — `Resort.update_rating()` counted unapproved reviews (X026) | Now averages only `is_approved=True` reviews and resets rating/count when none approved (approval via admin re-triggers `save()` → `update_rating()`). `HotelRating` has no approval flag — unchanged. | `properties/models.py` |
| F10 — Dashboard views imported nonexistent models (`SavedProperty`, `UserViewHistory`, `UserBehavior`, `SmartNotification`, `ViewingRequest`) → `user_dashboard_enhanced` crashed with ImportError; stats silently zero elsewhere | Aliased to real models (`PropertySave`, `Notification`); removed stats for nonexistent models. `user_viewed_items_api`/`user_viewings_api` still return empty lists (no backing models — needs a product decision). | `properties/views.py` |
| F11 — Registration accepted any uploaded "image" unchecked | `register_view` now runs `file_upload_security.validate_image_upload()` on `profile_image` before saving. | `properties/views.py` |
| F12 — Rate limiting middleware existed but was commented out ("file not found" — stale); `RATE_LIMIT_ENABLED=False` hardcoded | Enabled `RateLimitMiddleware` + `APIRateLimitMiddleware` in `MIDDLEWARE`; `RATE_LIMIT_ENABLED` now env-driven (`RATE_LIMIT_ENABLED` env var, default `True`, set `False` for local dev). | `dalal_project/settings.py` |
| F13 — OTP "SMS" only logged the code; no delivery path (X002) | Added `_send_otp_sms()` hook in `otp_views`: dispatches via `OTP_SMS_BACKEND` setting (dotted-path callable `fn(phone, message)`), falls back to logging in dev. Used by both `send_otp_view` and `resend_otp_view`. A real provider still must be configured — no credentials exist in the repo. | `properties/otp_views.py` |
| F14 — `api_submit_rating` accepted nonexistent targets | `target_id` validated as int and must exist in the model mapped by `rating_type` (user/property/conversation/broker). | `properties/views.py` |
| F15 — `PUBLIC_STATUSES` fallback list in `views.py` drifted from `utils.PUBLIC_STATUSES` | Fallback aligned to `['published','renewed','ready','under-construction','rent']`. | `properties/views.py` |

**Verification:** all fixes were ported to the canonical repo `moq-main (3)/moq-main` and `python manage.py check` passes with **0 issues** (global Python 3.14). Recommend running the properties test suite + live smoke tests for the touched flows (hotel booking, property payment, reservations API, resort/hotel reviews).

**Residual risks:**
- `constants.PUBLIC_LISTING_STATUSES` still contains `'paid'` — legacy rows already in `paid` status remain publicly listed; a data review is recommended.
- `hotel_travel_views.process_hotel_payment` / `hotel_booking_api` remain as unrouted dead code — do not wire them without a real payment gateway.
- OTP SMS delivery (X002): code path now exists via `OTP_SMS_BACKEND`, but **no SMS provider credentials are configured** — OTPs are still only logged until a provider is set up.
- `constants.PUBLIC_LISTING_STATUSES` still contains `'paid'` — legacy rows already in `paid` status remain publicly listed via API/map/broker endpoints; a data review is recommended (no DB in this checkout to count them).
- `user_viewed_items_api` / `user_viewings_api` have no backing models and no view-tracking exists — returning empty lists is correct until the feature is built.
- `HotelRating` has no approval flag — hotel ratings are public immediately after a validated booking (unlike `ResortReview` which is moderated). Decide whether hotel ratings need the same moderation.
