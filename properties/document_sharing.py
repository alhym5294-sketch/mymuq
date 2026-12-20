"""مستندات العقارات: نسخ مؤرخة + مشاركة كبطاقة داخل الماسنجر.

- ``DocumentVersion`` يسجل كل رفع جديد كنسخة قابلة للتصفح مع الحفاظ على الأثر.
- المشاركة تصنع ChatMessage من نوع ``document`` مرتبطة بالمستند (نمط بطاقة
  العرض/العقار نفسه)، والفحص هنا: مشاركة في المحادثة + حق الاطلاع على المستند.
"""

import hashlib
import logging

from django.conf import settings
from django.http import JsonResponse
from django.utils.dateformat import format as date_format
from django.views.decorators.http import require_GET, require_http_methods

from .models import Conversation, DocumentVersion, PropertyDocument

logger = logging.getLogger('properties')

ALLOWED_EXTENSIONS = ('pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx', 'xls', 'xlsx')
MAX_UPLOAD_BYTES = getattr(settings, 'DOCUMENT_MAX_UPLOAD_MB', 20) * 1024 * 1024


def _error(message, status=400, code='document_error'):
    return JsonResponse({'success': False, 'error': message, 'error_code': code},
                        status=status)


def _file_ok(upload):
    name = (upload.name or '').lower()
    ext = name.rsplit('.', 1)[-1] if '.' in name else ''
    if ext not in ALLOWED_EXTENSIONS:
        return f'الامتداد غير مسموح ({ext or "بدون"})'
    if upload.size > MAX_UPLOAD_BYTES:
        return f'حجم الملف يتجاوز {MAX_UPLOAD_BYTES // (1024 * 1024)}MB'
    return None


def _sha256(upload):
    digest = hashlib.sha256()
    for chunk in upload.chunks():
        digest.update(chunk)
    upload.seek(0)
    return digest.hexdigest()


def _document_managers(document):
    """المالك التقني: رافع المستند أو جهة العقار أو الموظفين."""
    ids = set()
    if document.uploaded_by_id:
        ids.add(document.uploaded_by_id)
    prop = document.property
    if prop is not None:
        broker_user_id = getattr(getattr(prop, 'broker', None), 'user_id', None)
        ids.add(broker_user_id)
        ids.add(getattr(prop, 'owner_id', None) or getattr(prop, 'user_id', None))
    ids.discard(None)
    return ids


def can_view_document(user, document):
    if not user.is_authenticated:
        return False
    if user.is_staff or user.is_superuser:
        return True
    if document.visibility == 'public':
        return True
    if document.visibility == 'authenticated':
        return True
    return user.id in _document_managers(document)


def can_manage_document(user, document):
    if not user.is_authenticated:
        return False
    if user.is_staff or user.is_superuser:
        return True
    if user.id in _document_managers(document):
        return True
    # مساهلو المحادثة التي يشارك فيها المستند يستطيعون إضافة نسخة (تعاون مكتب)
    return Conversation.objects.filter(
        participants=user, chat_messages__document=document).exists()


def document_card_payload(document, for_user=None):
    prop = document.property
    latest = document.versions.order_by('-version_number').first()
    return {
        'id': document.pk,
        'title': document.title,
        'document_type': document.document_type,
        'description': document.description,
        'file_url': document.file.url if document.file else None,
        'file_size_display': document.get_file_size_display(),
        'is_verified': document.is_verified,
        'version_number': latest.version_number if latest else 1,
        'version_count': document.versions.count() + 1,
        'property': {
            'id': prop.pk,
            'title': getattr(prop, 'display_title', None) or prop.title,
            'url': f'/property/{prop.slug}/',
        } if prop else None,
        'uploaded_by': (document.uploaded_by.get_full_name()
                        or document.uploaded_by.username)
        if document.uploaded_by else '',
        'created_at': document.created_at.isoformat(),
        'expiry_date': str(document.expiry_date) if document.expiry_date else None,
        'can_view': bool(for_user and can_view_document(for_user, document)),
        'can_manage': bool(for_user and can_manage_document(for_user, document)),
    }


@require_http_methods(['POST'])
def messenger_document_share_api(request):
    """مشاركة بطاقة مستند في محادثة: POST {conversation_id, document_id}."""
    import json

    from .message_service import MessageService

    if not request.user.is_authenticated:
        return _error('يجب تسجيل الدخول', status=401)
    try:
        body = json.loads(request.body or '{}')
    except json.JSONDecodeError:
        return _error('body يجب أن يكون JSON صالحاً')

    conversation_id = body.get('conversation_id')
    document_id = body.get('document_id')
    if not conversation_id or not document_id:
        return _error('conversation_id و document_id مطلوبان')

    conversation = Conversation.objects.filter(
        conversation_id=conversation_id, is_active=True).first()
    if conversation is None:
        return _error('المحادثة غير موجودة', status=404)
    if not conversation.participants.filter(id=request.user.id).exists():
        return _error('لست مشاركاً في هذه المحادثة', status=403)

    document = PropertyDocument.objects.select_related('property').filter(
        pk=document_id).first()
    if document is None:
        return _error('المستند غير موجود', status=404)
    if not can_view_document(request.user, document):
        return _error('لا تملك حق الاطلاع على هذا المستند', status=403)

    message = MessageService.send_message(
        sender=request.user,
        conversation=conversation,
        message_type='document',
        content=f'مستند: {document.title}',
        document=document,
    )
    return JsonResponse({'success': True, 'message_id': str(message.message_id)})


@require_GET
def document_versions_api(request, document_id):
    """سجل نسخ المستند (تاريخ رفعاته)."""
    if not request.user.is_authenticated:
        return _error('يجب تسجيل الدخول', status=401)
    document = PropertyDocument.objects.filter(pk=document_id).first()
    if document is None:
        return _error('المستند غير موجود', status=404)
    if not can_view_document(request.user, document):
        return _error('لا تملك حق الاطلاع على هذا المستند', status=403)

    versions = [
        {
            'version_number': v.version_number,
            'note': v.note,
            'file_url': v.file.url if v.file else None,
            'file_size': v.file_size,
            'file_hash': v.file_hash,
            'uploaded_by': v.uploaded_by.username if v.uploaded_by else '',
            'created_at': date_format(v.created_at, 'Y-m-d H:i'),
        }
        for v in document.versions.select_related('uploaded_by')
    ]
    return JsonResponse({'success': True, 'document_id': document.pk,
                         'title': document.title, 'versions': versions})


@require_http_methods(['POST'])
def document_version_create_api(request, document_id):
    """رفع نسخة جديدة (multipart: file + note اختياري) وتحديث المستند الحالي."""
    if not request.user.is_authenticated:
        return _error('يجب تسجيل الدخول', status=401)
    document = PropertyDocument.objects.select_related('property').filter(
        pk=document_id).first()
    if document is None:
        return _error('المستند غير موجود', status=404)
    if not can_manage_document(request.user, document):
        return _error('لا تملك حق إدارة هذا المستند', status=403)

    upload = request.FILES.get('file')
    if upload is None:
        return _error('الملف مطلوب (multipart field: file)')
    problem = _file_ok(upload)
    if problem:
        return _error(problem)

    next_number = (document.versions.order_by('-version_number')
                   .values_list('version_number', flat=True).first() or 0) + 1
    if next_number == 1 and document.file:
        # النسخة الأصلية تصبح رقم 1 تلقائياً قبل إضافة الجديدة
        DocumentVersion.objects.create(
            document=document, version_number=1, file=document.file,
            file_size=document.file_size or (document.file.size or 0),
            file_hash=document.file_hash,
            uploaded_by=document.uploaded_by,
            note='النسخة الأصلية')
        next_number = 2

    version = DocumentVersion.objects.create(
        document=document,
        version_number=next_number,
        file=upload,
        note=(request.POST.get('note') or '')[:300],
        file_size=upload.size,
        file_hash=_sha256(upload),
        uploaded_by=request.user,
    )
    document.file = version.file
    document.file_size = version.file_size
    document.file_hash = version.file_hash
    document.save(update_fields=['file', 'file_size', 'file_hash', 'updated_at'])
    return JsonResponse({'success': True, 'version_number': version.version_number})
