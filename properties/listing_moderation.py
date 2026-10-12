"""
الإشراف على الإعلانات المشبوهة.

طبقة جلب من قاعدة البيانات تعيد استخدام خوارزميات `ai_duplicate_detector`
كما هي، وتخزّن قرارات المشرف في `Report`/`ReportAction` الموجودين.
لا يُحذف أي إعلان ولا تُغيّر حالته اعتماداً على نتيجة الكشف الآلي.
"""

import logging
import secrets
from functools import wraps
from urllib.parse import urlencode

from django.contrib import messages
from django.core.cache import cache
from django.core.exceptions import SuspiciousFileOperation
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .ai_duplicate_detector import duplicate_detector
from .models import Property, PropertyImage, Report, ReportAction
from .views import staff_required

logger = logging.getLogger(__name__)

# الحالات التي يُفحص إعلانها: ما هو منشور أو بانتظار الموافقة فقط
SCANNABLE_STATUSES = (Property.STATUS_PUBLISHED, Property.STATUS_PENDING_APPROVAL)

DEFAULT_SCAN_DAYS = 30
MIN_SCAN_DAYS = 1
MAX_SCAN_DAYS = 365
DEFAULT_SCAN_LIMIT = 100
MAX_SCAN_LIMIT = 200

MIN_IMAGE_COUNT = 2
MAX_IMAGE_COUNT = 100
MAX_IMAGE_BYTES = 4 * 1024 * 1024

SCAN_CACHE_TTL = 15 * 60
SCAN_CACHE_PREFIX = 'listing_scan_'
RESULTS_PER_PAGE = 25

# الخوارزمية تُعيد نتيجة لكل إعلان يجد سبباً واحداً على الأقل، حتى لو كان
# مجرد وصف قصير (ثقة 0.2). هذا يُغرق طابور المراجعة البشرية بضوضاء، فلا يُعرض
# إلا ما بلغ مستوى Medium فأعلى. العتبة سياسة عرض هنا فقط، وليست تعديلاً في منطق
# الكشف نفسه.
MIN_FINDING_CONFIDENCE = 0.4

# أسباب Report المقبولة لمصدر آلي
ALLOWED_SCAN_REASONS = {
    Report.REASON_LISTING_SUSPICIOUS_PATTERN,
    Report.REASON_LISTING_DUPLICATE_IMAGES,
}


def _positive_int(raw, default, minimum, maximum):
    """تحقق آمن من وسيط رقمي قادم من المستخدم."""
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return default
    return max(minimum, min(value, maximum))


def _priority_from_confidence(confidence):
    if confidence >= 0.8:
        return Report.PRIORITY_URGENT
    if confidence >= 0.6:
        return Report.PRIORITY_HIGH
    if confidence >= 0.4:
        return Report.PRIORITY_MEDIUM
    return Report.PRIORITY_LOW


def _scan_queryset(days, limit):
    """استعلام واحد بلا N+1؛ الحقول التي تقرأها الخوارزمية فقط."""
    since = timezone.now() - timezone.timedelta(days=days)
    return (
        Property.objects.filter(
            status__in=SCANNABLE_STATUSES,
            created_at__gte=since,
        )
        .order_by('-created_at')
        .values('id', 'title', 'price', 'currency', 'location', 'phone', 'description')[:limit]
    )


def to_detector_payload(rows):
    """
    تحويل صفوف العقارات إلى الصيغة التي تتوقعها `detect_suspicious_patterns`.
    لا تُعاد كتابة أي منطق كشف هنا.
    """
    payload = []
    for row in rows:
        payload.append({
            'id': row['id'],
            'title': row['title'] or '',
            'price': row['price'],
            'currency': row['currency'] or 'IQD',
            'location': row['location'] or '',
            'contact': row['phone'] or '',
            'description': row['description'] or '',
        })
    return payload


def collect_property_images(property_ids, max_images=MAX_IMAGE_COUNT):
    """
    يجمع (property_id, bytes) للصور المقروءة فقط.
    الصور التالفة أو الكبيرة أو المفقودة تُتجاهل وتسجَّل، لأنها ليست دليلاً على مخالفة.
    القراءة تتم عبر storage الحقل نفسه لا بمسار يدوي، حتى يعمل الكود مع أي تخزين.
    """
    storage = PropertyImage._meta.get_field('image').storage
    collected = []
    skipped = 0
    rows = (
        PropertyImage.objects
        .filter(property_id__in=property_ids, image__isnull=False)
        .exclude(image='')
        .order_by('property_id', 'sort_order')
        .values_list('property_id', 'image')[:max_images]
    )
    for property_id, name in rows:
        try:
            with storage.open(name, 'rb') as handle:
                data = handle.read(MAX_IMAGE_BYTES + 1)
            if not data or len(data) > MAX_IMAGE_BYTES:
                skipped += 1
                continue
            collected.append((property_id, data))
        except (OSError, ValueError, SuspiciousFileOperation):
            skipped += 1
    return collected, skipped


def is_listing_moderator(user):
    """نفس معيار staff_required المستخدم في لوحة الإشراف على المحتوى."""
    return bool(user and user.is_authenticated and user.is_active and (user.is_staff or user.is_superuser))


def staff_json_required(view_func):
    """
    بوابة إشراف لنقاط API تعيد 403 بدل إعادة التوجيه.
    ضرورية لأن `admin_required` القائم يسمح للمستخدم من نوع broker.
    """
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not is_listing_moderator(request.user):
            return JsonResponse({'success': False, 'error': 'صلاحية الإشراف مطلوبة'}, status=403)
        return view_func(request, *args, **kwargs)
    return _wrapped


def run_listing_scan(days, limit, include_images):
    """
    يعيد نتائج الكشف من بيانات قاعدة البيانات الفعلية.
    يعيد قائمة قوامها {'property_id', 'kind', 'data'} جاهزة للعرض والتأكيد.
    """
    rows = list(_scan_queryset(days, limit))
    findings = []
    below_threshold = 0

    if not rows:
        return findings, {
            'scanned': 0, 'flagged': 0, 'images_scanned': 0,
            'images_skipped': 0, 'below_threshold': 0,
        }

    for listing in duplicate_detector.detect_suspicious_patterns(to_detector_payload(rows)):
        if listing.confidence < MIN_FINDING_CONFIDENCE:
            below_threshold += 1
            continue
        findings.append({
            'property_id': listing.property_id,
            'kind': 'suspicious_pattern',
            'reason': Report.REASON_LISTING_SUSPICIOUS_PATTERN,
            'data': listing.to_dict(),
        })

    images_scanned = 0
    images_skipped = 0
    if include_images:
        pairs, images_skipped = collect_property_images([row['id'] for row in rows])
        images_scanned = len(pairs)
        if images_scanned >= MIN_IMAGE_COUNT:
            for finding in duplicate_detector.detect_duplicate_images(pairs):
                findings.append({
                    'property_id': finding.property_id,
                    'kind': 'duplicate_images',
                    'reason': Report.REASON_LISTING_DUPLICATE_IMAGES,
                    'data': finding.to_dict(),
                })

    return findings, {
        'scanned': len(rows),
        'flagged': len(findings),
        'images_scanned': images_scanned,
        'images_skipped': images_skipped,
        'below_threshold': below_threshold,
    }


def _decorate_findings(findings):
    """إضافة بيانات العرض (عنوان العقار وحالته) + توحيد الحقول التي تعرضها الواجهة."""
    ids = {f['property_id'] for f in findings}
    meta = {
        row['id']: row
        for row in Property.objects.filter(id__in=ids).values(
            'id', 'title', 'status', 'price', 'currency', 'location'
        )
    }
    for finding in findings:
        data = finding['data']
        finding['property'] = meta.get(finding['property_id'])
        finding['reasons_text'] = ' · '.join(
            data.get('reasons') or data.get('evidence') or []
        ) or dict(Report.LISTING_REASON_CHOICES).get(finding['reason'], finding['reason'])
        finding['score'] = data.get('confidence')
        if finding['score'] is None:
            finding['score'] = data.get('similarity_score') or 0
        finding['level'] = data.get('suspicion_level') or data.get('duplicate_type') or ''
        finding['related_property_id'] = data.get('duplicate_property_id')
    return findings


def _paginate(items, page):
    paginator = Paginator(items, RESULTS_PER_PAGE)
    try:
        return paginator.page(page)
    except PageNotAnInteger:
        return paginator.page(1)
    except EmptyPage:
        return paginator.page(paginator.num_pages)


@staff_required
def suspect_listings_view(request):
    """طابور مراجعة الإعلانات المشبوهة + نتائج آخر فحص."""
    findings = None
    scan_summary = None
    stale_scan = False

    token = request.GET.get('scan')
    if token:
        cached = cache.get(f'{SCAN_CACHE_PREFIX}{token}')
        if cached is None:
            stale_scan = True
        else:
            findings, scan_summary = cached
            findings = _decorate_findings(findings)
            open_keys = {
                (row['reported_property_id'], row['reason'])
                for row in Report.objects.filter(
                    report_type=Report.TYPE_PROPERTY,
                    status__in=[Report.STATUS_NEW, Report.STATUS_REVIEWING],
                ).values('reported_property_id', 'reason')
            }
            for finding in findings:
                finding['already_open'] = (finding['property_id'], finding['reason']) in open_keys

    open_reports = (
        Report.objects
        .filter(
            report_type=Report.TYPE_PROPERTY,
            status__in=[Report.STATUS_NEW, Report.STATUS_REVIEWING],
        )
        .select_related('reported_property', 'reporter', 'assigned_to')
        .order_by('-created_at')
    )

    status_filter = request.GET.get('queue_status', 'open')
    if status_filter == 'closed':
        open_reports = (
            Report.objects
            .filter(report_type=Report.TYPE_PROPERTY)
            .exclude(status__in=[Report.STATUS_NEW, Report.STATUS_REVIEWING])
            .select_related('reported_property', 'reporter')
            .order_by('-updated_at')
        )

    reason_filter = request.GET.get('reason')
    if reason_filter in ALLOWED_SCAN_REASONS:
        open_reports = open_reports.filter(reason=reason_filter)

    context = {
        'findings': _paginate(findings, request.GET.get('fpage')) if findings is not None else None,
        'scan_summary': scan_summary,
        'stale_scan': stale_scan,
        'reports_page': _paginate(list(open_reports), request.GET.get('rpage')),
        'scan_days': _positive_int(request.GET.get('days'), DEFAULT_SCAN_DAYS, MIN_SCAN_DAYS, MAX_SCAN_DAYS),
        'scan_limit': _positive_int(request.GET.get('limit'), DEFAULT_SCAN_LIMIT, 1, MAX_SCAN_LIMIT),
        'include_images': request.GET.get('include_images') == '1',
        'queue_status': status_filter,
        'reason_filter': reason_filter if reason_filter in ALLOWED_SCAN_REASONS else '',
        'scan_token': request.GET.get('scan', ''),
        'REASON_LISTING_CHOICES': Report.LISTING_REASON_CHOICES,
    }
    return render(request, 'properties/suspect_listings.html', context)


@staff_required
@require_POST
def run_suspect_scan(request):
    """يشغّل الكشف على بيانات حقيقية ثم يعرض النتائج في طابور المراجعة."""
    days = _positive_int(request.POST.get('days'), DEFAULT_SCAN_DAYS, MIN_SCAN_DAYS, MAX_SCAN_DAYS)
    limit = _positive_int(request.POST.get('limit'), DEFAULT_SCAN_LIMIT, 1, MAX_SCAN_LIMIT)
    include_images = request.POST.get('include_images') == '1'

    try:
        findings, summary = run_listing_scan(days, limit, include_images)
    except Exception:
        logger.exception('فشل فحص الإعلانات المشبوهة')
        messages.error(request, 'تعذّر إتمام الفحص بسبب خطأ داخلي. راجع السجلات.')
        return redirect('suspect_listings')

    token = secrets.token_urlsafe(16)
    cache.set(f'{SCAN_CACHE_PREFIX}{token}', (findings, summary), SCAN_CACHE_TTL)
    messages.success(request, f'اكتمل الفحص: {summary["scanned"]} إعلاناً، {summary["flagged"]} نتيجة.')

    query = urlencode({
        'scan': token,
        'days': days,
        'limit': limit,
        'include_images': '1' if include_images else '0',
    })
    return redirect(f'{reverse("suspect_listings")}?{query}')


@staff_required
@require_POST
@transaction.atomic
def confirm_suspicious_listing(request):
    """
    يحوّل نتيجة كشف إلى بلاغ مراجعة واحد لكل إعلان وسبب.
    لا يغيّر حالة الإعلان ولا يحذفه.
    """
    property_id = request.POST.get('property_id')
    reason = request.POST.get('reason')
    try:
        confidence = float(request.POST.get('confidence') or 0)
    except ValueError:
        confidence = 0.0
    confidence = max(0.0, min(confidence, 1.0))
    reasons_text = (request.POST.get('reasons') or '').strip()

    if reason not in ALLOWED_SCAN_REASONS:
        messages.error(request, 'سبب البلاغ غير مقبول.')
        return redirect('suspect_listings')

    property_obj = get_object_or_404(Property, pk=property_id)

    open_report = Report.objects.filter(
        report_type=Report.TYPE_PROPERTY,
        reported_property=property_obj,
        reason=reason,
        status__in=[Report.STATUS_NEW, Report.STATUS_REVIEWING],
    ).first()

    if open_report is not None:
        messages.info(request, 'يوجد بلاغ مفتوح بالفعل لهذا الإعلان بنفس السبب.')
        return redirect('suspect_listings')

    priority = _priority_from_confidence(confidence)
    report = Report.objects.create(
        reporter=request.user,
        report_type=Report.TYPE_PROPERTY,
        reason=reason,
        description=reasons_text or dict(Report.LISTING_REASON_CHOICES).get(reason, reason),
        reported_property=property_obj,
        status=Report.STATUS_NEW,
        priority=priority,
        assigned_to=request.user,
        attachments=[{
            'source': 'duplicate_detector',
            'confidence': confidence,
            'detected_at': timezone.now().isoformat(),
        }],
    )
    ReportAction.objects.create(
        report=report,
        action=Report.ACTION_MARK_SUSPICIOUS,
        notes=f'تأكيد اشتباه آلي بنسبة ثقة {confidence:.2f}. لم يُتخذ أي إجراء على الإعلان.',
        performed_by=request.user,
    )

    messages.success(request, f'تم فتح بلاغ مراجعة #{report.id} للإعلان، دون تعديل حالته.')
    return redirect('suspect_listings')


@staff_required
@require_POST
@transaction.atomic
def dismiss_suspicious_listing(request, report_id):
    """يرفض بلاغ الاشتباه ويغلقه مع تسجيل الإجراء."""
    report = get_object_or_404(
        Report,
        pk=report_id,
        report_type=Report.TYPE_PROPERTY,
        status__in=[Report.STATUS_NEW, Report.STATUS_REVIEWING],
    )
    note = (request.POST.get('note') or '').strip()
    if len(note) > 2000:
        messages.error(request, 'ملاحظة الرفض طويلة جداً.')
        return redirect('suspect_listings')

    report.status = Report.STATUS_REJECTED
    report.resolved_at = timezone.now()
    report.admin_notes = (report.admin_notes + '\n' if report.admin_notes else '') + (
        f'رفض آلي/بشري بواسطة {request.user.get_username()}: {note or "بدون ملاحظة"}'
    )
    report.save(update_fields=['status', 'resolved_at', 'admin_notes', 'updated_at'])

    ReportAction.objects.create(
        report=report,
        action=Report.ACTION_REJECT_REPORT,
        notes=note or 'رُفض الاشتباه بعد المراجعة البشرية',
        performed_by=request.user,
    )
    messages.success(request, f'تم رفض بلاغ الاشتباه #{report.id}.')
    return redirect('suspect_listings')
