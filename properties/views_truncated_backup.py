import logging
import json
import random
import django
import sys
from datetime import datetime, timedelta, date
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models.functions import Greatest
from django.db.models import Q, Count, Sum, Avg, F, Min
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST, require_GET

# ===== Staff/Admin decorator (used across many views) =====
def staff_required(view_func):
    """Decorator: requires user to be staff or platform admin."""
    from functools import wraps
    from django.contrib.auth.decorators import login_required

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            from django.contrib.auth.views import redirect_to_login
            return redirect_to_login(request.get_full_path())
        if request.user.is_staff or request.user.is_superuser:
            return view_func(request, *args, **kwargs)
        from django.contrib import messages as _msg
        _msg.error(request, 'ليس لديك صلاحية للوصول لهذه الصفحة')
        return redirect('home')
    return _wrapped


def broker_required(view_func):
    """Decorator: requires user to have an active Broker account."""
    from functools import wraps

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            from django.contrib.auth.views import redirect_to_login
            return redirect_to_login(request.get_full_path())
        try:
            from .models import Broker as _Broker
            _Broker.objects.get(user=request.user)
        except Exception:
            from django.contrib import messages as _msg
            _msg.error(request, 'هذه الصفحة مخصصة للدلالين فقط')
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return _wrapped


logger = logging.getLogger(__name__)

from .utils import match_advertisement_with_targets
from .decorators import rate_limit
from .channel_views import ChannelListView, ChannelDetailView
from .models import (
    Property, PropertyVerification, Job, Backup, Hotel, Resort,
    ServiceProvider, ServiceAdvertisement, Auction, UserProfile,
    Conversation, RealEstateContract, Customer, Agent,
    BuildingAdvertisement, AdResponse, AdMatch, AdNotificationSettings,
    Broker, BrokerConversation, BrokerMessage, CRMContact, Task, Subtask,
    TaskComment, ContractPayment, ContractTemplate,
    PaperContractDocument, ContractRenewal, ContractHistory
)


def safe_log_activity(*args, **kwargs):
    """Safely log activity, handling missing tables gracefully."""
    try:
        from .models import ActivityLog
        return ActivityLog.log(*args, **kwargs)
    except Exception as e:
        logger.warning(f"ActivityLog not available: {e}")
        return None
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response

# Advertising system forms
from .forms import (
    BuildingAdvertisementForm, BuildingAdvertisementUpdateForm,
    AdResponseForm, AdSearchForm, AdNotificationSettingsForm,
    BrokerMessageForm, BrokerConversationForm, RealEstateContractForm,
    ContractPaymentForm, ContractDocumentForm, ContractReminderForm,
    CustomerForm, AgentForm
)


# ==================== Core Page Views ====================

def home(request):
    """الصفحة الرئيسية — بحث وتصفية العقارات"""
    from .models import Property as _Prop, SiteSettings
    from django.core.paginator import Paginator
    from django.db.models import Q
    from .constants import IRAQ_GOVERNORATES

    # queryset أساسي: العقارات المنشورة فقط
    properties = _Prop.objects.filter(status='published')

    # --- قراءة معاملات البحث ---
    q           = request.GET.get('q', '').strip()
    purpose     = request.GET.get('status', '').strip()      # بيع/إيجار/استثمار → purpose
    category    = request.GET.get('category', '').strip()
    city        = request.GET.get('city', '').strip()
    governorate = request.GET.get('governorate', '').strip() # توافق مع الروابط القديمة
    district    = request.GET.get('district', '').strip()
    ptype       = request.GET.get('type', '').strip()
    price_min   = request.GET.get('price_min', '').strip()
    price_max   = request.GET.get('price_max', '').strip()

    if q:
        properties = properties.filter(
            Q(title__icontains=q) |
            Q(description__icontains=q) |
            Q(city__icontains=q) |
            Q(district__icontains=q) |
            Q(location__icontains=q)
        )
    if purpose:
        properties = properties.filter(purpose=purpose)
    if category:
        properties = properties.filter(category=category)

    location_q = (city or governorate).strip()
    if location_q:
        # إذا طابق اسم محافظة عربية حوّله لكودها المخزن في الحقل
        gov_code = None
        for code, name in IRAQ_GOVERNORATES:
            if location_q == name or location_q in name:
                gov_code = code
                break
        loc_filter = (
            Q(city__icontains=location_q) |
            Q(region__icontains=location_q) |
            Q(district__icontains=location_q)
        )
        if gov_code:
            loc_filter |= Q(governorate__iexact=gov_code)
        properties = properties.filter(loc_filter)

    if district:
        properties = properties.filter(
            Q(district__icontains=district) |
            Q(neighborhood__icontains=district) |
            Q(subdistrict__icontains=district)
        )
    if ptype:
        properties = properties.filter(type=ptype)
    if price_min:
        try:
            properties = properties.filter(price__gte=int(price_min))
        except (ValueError, TypeError):
            pass
    if price_max:
        try:
            properties = properties.filter(price__lte=int(price_max))
        except (ValueError, TypeError):
            pass

    paginator = Paginator(properties, 12)
    page_obj = paginator.get_page(request.GET.get('page'))
    page_properties = page_obj.object_list

    # أقسام الصفحة
    base_qs = _Prop.objects.filter(status='published')
    featured_properties = base_qs.filter(is_featured=True)[:6]
    promoted_properties  = base_qs.filter(is_promoted=True)[:6]
    dallal_properties    = base_qs.order_by('-views_count')[:6]
    outside_properties   = base_qs.filter(country__isnull=False)[:6]

    stats = {
        'total_properties': base_qs.count(),
        'featured_count':   base_qs.filter(is_featured=True).count(),
    }
    try:
        site_settings = SiteSettings.objects.first()
    except Exception:
        site_settings = None

    # query_string لروابط الترقيم مع الحفاظ على الفلاتر
    query_string = request.GET.copy()
    query_string.pop('page', None)
    query_string = query_string.urlencode()

    return render(request, 'properties/home.html', {
        'properties':          page_properties,
        'page_obj':            page_obj,
        'query_string':        query_string,
        'featured_properties': featured_properties,
        'promoted_properties': promoted_properties,
        'dallal_properties':   dallal_properties,
        'outside_properties':  outside_properties,
        'stats':               stats,
        'site_settings':       site_settings,
        'search_query':        q,
    })


def about_page(request):
    """صفحة من نحن"""
    try:
        from .models import SiteSettings
        site_settings = SiteSettings.objects.first()
    except Exception:
        site_settings = None
    return render(request, 'properties/about.html', {'site_settings': site_settings})


def contact_page(request):
    """صفحة تواصل معنا"""
    from django import forms

    class ContactForm(forms.Form):
        name = forms.CharField(max_length=100, label='الاسم', required=True)
        email = forms.EmailField(label='البريد الإلكتروني', required=True)
        phone = forms.CharField(max_length=20, label='رقم الهاتف', required=False)
        message = forms.CharField(widget=forms.Textarea, label='الرسالة', required=True)

    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            from .models import SupportMessage
            # إنشاء رسالة دعم
            SupportMessage.objects.create(
                user=request.user if request.user.is_authenticated else None,
                message_type='inquiry',
                subject=f"رسالة من {form.cleaned_data['name']}",
                content=f"""
الاسم: {form.cleaned_data['name']}
البريد: {form.cleaned_data['email']}
الهاتف: {form.cleaned_data.get('phone', 'غير متوفر')}

الرسالة:
{form.cleaned_data['message']}
                """.strip(),
                status='pending',
                priority='medium'
            )
            from django.contrib import messages
            messages.success(request, 'تم إرسال رسالتك بنجاح! سنتواصل معك قريباً.')
            return redirect('contact')
    else:
        form = ContactForm()

    try:
        from .models import SiteSettings
        site_settings = SiteSettings.objects.first()
    except Exception:
        site_settings = None

    return render(request, 'properties/contact.html', {
        'site_settings': site_settings,
        'form': form
    })


def settings_page(request):
    """صفحة الإعدادات"""
    return render(request, 'properties/settings.html')


def explore_view(request):
    """صفحة استكشاف العقارات"""
    try:
        from .models import Property as _Prop
        properties = _Prop.objects.filter(is_active=True).order_by('-created_at')
        return render(request, 'properties/explore.html', {'properties': properties})
    except Exception:
        return render(request, 'properties/explore.html', {'properties': []})


def interactive_map_view(request):
    """صفحة الخريطة التفاعلية"""
    return render(request, 'properties/interactive_map.html', {})


def property_detail(request, slug):
    """صفحة تفاصيل العقار (بالـ slug)"""
    from .models import Property as _Prop, SiteSettings
    try:
        prop = get_object_or_404(_Prop, slug=slug, is_active=True)
    except Exception:
        prop = get_object_or_404(_Prop, slug=slug)

    # زيادة عداد المشاهدات بشكل آمن
    try:
        _Prop.objects.filter(pk=prop.pk).update(view_count=prop.view_count + 1 if hasattr(prop, 'view_count') else 1)
    except Exception:
        pass

    try:
        site_settings = SiteSettings.objects.first()
    except Exception:
        site_settings = None

    similar = []
    try:
        similar = _Prop.objects.filter(
            is_active=True,
            property_type=prop.property_type
        ).exclude(pk=prop.pk).order_by('-created_at')[:4]
    except Exception:
        pass

    from .guest_chat import _can_manage_property, resolve_property_broker
    guest_broker = resolve_property_broker(prop)

    return render(request, 'properties/property_detail.html', {
        'property':          prop,
        'similar_properties': similar,
        'site_settings':     site_settings,
        'guest_chat_available': guest_broker is not None,
        'can_manage_property': (request.user.is_authenticated and not request.user.is_anonymous
                                and _can_manage_property(request.user, prop)),
    })


def property_detail_legacy(request, property_id):
    """صفحة تفاصيل العقار (بالـ ID القديم)"""
    from .models import Property as _Prop
    prop = get_object_or_404(_Prop, pk=property_id)
    # إعادة توجيه للـ slug إن وجد
    if hasattr(prop, 'slug') and prop.slug:
        return redirect('property_detail', slug=prop.slug)
    return property_detail(request, slug=str(property_id))


# ==================== Targeted Advertising Views ====================

from django.views import View
from django.db.models import Max, Min
from PIL import Image

try:
    import psutil
except ImportError:
    psutil = None

# Restored by tools_dev/restore_missing_imports.py (see git log)
from .enhanced_forms import EnhancedOutsidePropertyForm, EnhancedPropertyForm
from .forms import AuctionAdvertisementForm, AuctionForm, AuctionLiveStreamForm, AuctionRatingForm, AutoBidForm, BlockUserForm, DynamicPropertyForm, ExpenseForm, FinancialTransactionForm, HotelSearchForm, JobForm, MessageForm, ProfitForm, PropertyForm, PropertyHotelForm, PropertyInsideIraqForm, PropertyNoteForm, PropertyOutsideIraqForm, PropertyPaymentForm, PropertyPublicationForm, PropertyResortForm, PropertySearchForm, ReportForm, ResortSearchForm, ServiceAdvertisementForm, ServiceProviderForm, SiteSettingsForm, SupportMessageForm, UserBasicInfoForm, UserNotificationForm, UserPreferencesForm, UserPrivacyForm, UserProfileForm, UserSecurityForm, VirtualTour360Form, VirtualTourPointForm, VirtualTourConnectionForm
from .models import ActivityLog, AdvancedSubscriptionPlan, AquariumRequest, AuctionInvitation, AuctionLiveStream, AuctionNotification, AuctionRating, AuctionStats, AutoBid, Bid, BlockedUser, BrokerChannel, BrokerPlanSubscription, ChannelFollow, ChannelPost, ChannelSave, ChannelVideo, DallalSubscription, Expense, FinancialTransaction, JobApplication, JobCategory, Message, Notification, OfficeWallet, PaymentMethod, Profit, PropertyComment, PropertyImage, PropertyLike, PropertyNote, PropertyNotification, PropertyPayment, PropertySave, Report, ReportAction, SavedSearch, SiteSettings, SubscriptionPlan, SubscriptionRenewalRequest, SupportMessage, UserSettings, VirtualTour360, VirtualTourPoint, VirtualTourConnection, PropertyMediaStats, WalletTransaction
from .permissions import can_add_property, can_apply_for_job, can_delete_property, can_edit_property, can_manage_brokers, can_manage_site_settings, can_post_job, get_accessible_messages, get_accessible_properties, get_broker, get_broker_stats, get_managed_brokers, is_platform_admin
from .utils import PUBLIC_STATUSES, filter_properties, get_public_properties, save_gallery_images, save_gallery_videos, sort_properties
from .constants import IRAQ_GOVERNORATES
from .forms import TravelPackageForm, PaymentForm
from .models import AIPropertyAgent, AIPriceWatch, SmartAlert
from .message_service import MessageService, MessageServiceError
from .models import Appointment
from .models import AuctionParticipant
from .models import BuildingRequest
from .models import BackupAuditLog
from .models import BrokerAppointment
from .models import BudgetSearch
from .models import ChatMessage
from .models import ChatMessageAttachment
from .models import ContractDocument
from .models import ContractReminder
from .models import ConversationParticipant
from .models import InvestmentCalculator
from .models import MessageAttachment
from .models import MessageReadStatus
from .models import MessageReport
from .models import MutedUser
from .models import NotificationRecipient
from .models import PropertyDocument
from .models import PropertyVideo
from .models import PropertyViewStats
from .models import RegionComparison
from .models import ResortAmenity
from .models import ResortBooking
from .models import ResortInsideIraq
from .models import ResortLike
from .models import ResortReview
from .models import ResortService
from .models import SmartPropertyScore
from .models import TravelPackage
from .models import UserDevice
from .models import UserModerationAction
from .models import UserSuspension
from .permissions import can_access_admin_panel
from .services import NotificationService
from .utils import create_notification
from collections import defaultdict
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import connection
from django.db import models
from django.db import transaction
from django.db.models.aggregates import Sum as AggregateSum
from django.utils.html import strip_tags
from django.utils.text import slugify
from io import StringIO
import hashlib
import io
import os
import secrets
import shutil
import string
import time
import traceback
import uuid

class AdvertisementListView(View):
    """قائمة إعلانات البناء"""
    
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)
    
    def get(self, request):
        search_form = AdSearchForm(request.GET)
        advertisements = BuildingAdvertisement.objects.filter(is_public=True)
        
        # Apply filters
        if search_form.is_valid():
            q = search_form.cleaned_data.get('q')
            governorate = search_form.cleaned_data.get('governorate')
            property_type = search_form.cleaned_data.get('property_type')
            ad_type = search_form.cleaned_data.get('ad_type')
            min_budget = search_form.cleaned_data.get('min_budget')
            max_budget = search_form.cleaned_data.get('max_budget')
            is_featured = search_form.cleaned_data.get('is_featured')
            sort = search_form.cleaned_data.get('sort', 'newest')
            
            if q:
                advertisements = advertisements.filter(
                    Q(title__icontains=q) | Q(description__icontains=q)
                )
            
            if governorate:
                advertisements = advertisements.filter(governorate=governorate)
            
            if property_type:
                advertisements = advertisements.filter(property_type=property_type)
            
            if ad_type:
                advertisements = advertisements.filter(ad_type=ad_type)
            
            if min_budget:
                advertisements = advertisements.filter(min_budget__gte=min_budget)
            
            if max_budget:
                advertisements = advertisements.filter(max_budget__lte=max_budget)
            
            if is_featured:
                advertisements = advertisements.filter(is_featured=True)
            
            # Apply sorting
            if sort == 'newest':
                advertisements = advertisements.order_by('-created_at')
            elif sort == 'budget_asc':
                advertisements = advertisements.order_by('min_budget')
            elif sort == 'budget_desc':
                advertisements = advertisements.order_by('-min_budget')
            elif sort == 'popular':
                advertisements = advertisements.order_by('-views_count')
        
        # Only show active ads
        advertisements = advertisements.filter(status='active')
        
        # Check expiration
        advertisements = advertisements.filter(
            Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
        )
        
        # Pagination
        page = request.GET.get('page', 1)
        paginator = Paginator(advertisements, 12)
        page_obj = paginator.get_page(page)
        
        context = {
            'advertisements': page_obj,
            'search_form': search_form,
            'is_ajax': request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        }
        
        if context['is_ajax']:
            return JsonResponse({
                'ads': [
                    {
                        'id': ad.id,
                        'title': ad.title,
                        'description': ad.description[:200],
                        'project_type': ad.project_type,
                        'property_type': ad.get_property_type_display(),
                        'governorate': ad.get_governorate_display(),
                        'min_budget': ad.min_budget,
                        'max_budget': ad.max_budget,
                        'estimated_area': ad.estimated_area,
                        'timeline_months': ad.timeline_months,
                        'is_featured': ad.is_featured,
                        'views_count': ad.views_count,
                        'responses_count': ad.responses_count,
                        'created_at': ad.created_at.strftime('%Y-%m-%d'),
                        'url': ad.get_absolute_url()
                    }
                    for ad in page_obj
                ],
                'pagination': {
                    'page': page,
                    'total_pages': paginator.num_pages,
                    'has_next': page_obj.has_next(),
                    'has_previous': page_obj.has_previous()
                }
            })
        
        return render(request, 'properties/advertisement_list.html', context)


class AdvertisementDetailView(View):
    """تفاصيل إعلان البناء"""
    
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)
    
    def get(self, request, ad_id):
        advertisement = get_object_or_404(BuildingAdvertisement, id=ad_id)
        
        # Increment view counter
        if not request.user.is_authenticated or request.user != advertisement.user:
            advertisement.increment_views()
        
        # Get related ads
        related_ads = BuildingAdvertisement.objects.filter(
            is_public=True,
            status='active',
            governorate=advertisement.governorate,
            property_type=advertisement.property_type
        ).exclude(id=advertisement.id)[:4]
        
        # Get responses if user is the ad owner
        user_responses = []
        if request.user.is_authenticated and request.user == advertisement.user:
            user_responses = advertisement.responses.all()
        
        context = {
            'advertisement': advertisement,
            'related_ads': related_ads,
            'user_responses': user_responses,
            'is_owner': request.user.is_authenticated and request.user == advertisement.user,
            'can_respond': request.user.is_authenticated and request.user != advertisement.user
        }
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'id': advertisement.id,
                'title': advertisement.title,
                'description': advertisement.description,
                'project_type': advertisement.project_type,
                'property_type': advertisement.get_property_type_display(),
                'governorate': advertisement.get_governorate_display(),
                'city': advertisement.city,
                'district': advertisement.district,
                'area': advertisement.area,
                'min_budget': advertisement.min_budget,
                'max_budget': advertisement.max_budget,
                'estimated_area': advertisement.estimated_area,
                'timeline_months': advertisement.timeline_months,
                'ad_type': advertisement.get_ad_type_display(),
                'status': advertisement.get_status_display(),
                'phone': advertisement.phone,
                'email': advertisement.email,
                'preferred_contact_method': advertisement.get_preferred_contact_method_display(),
                'is_featured': advertisement.is_featured,
                'views_count': advertisement.views_count,
                'responses_count': advertisement.responses_count,
                'matched_count': advertisement.matched_count,
                'created_at': advertisement.created_at.strftime('%Y-%m-%d'),
                'user': advertisement.user.username,
                'is_owner': context['is_owner'],
                'can_respond': context['can_respond']
            })
        
        return render(request, 'properties/advertisement_detail.html', context)


@login_required
def financial_reports(request):
    """View financial reports"""
    
    report_type = request.GET.get('type', 'monthly')
    
    # Get date range
    today = timezone.now().date()
    
    if report_type == 'daily':
        start_date = today
        end_date = today
    elif report_type == 'weekly':
        start_date = today - timedelta(days=7)
        end_date = today
    elif report_type == 'yearly':
        start_date = today.replace(month=1, day=1)
        end_date = today
    else:  # monthly
        start_date = today.replace(day=1)
        end_date = today
    
    # Get transactions in range
    transactions = FinancialTransaction.objects.filter(
        user=request.user,
        created_at__date__gte=start_date,
        created_at__date__lte=end_date
    )
    
    expenses = Expense.objects.filter(
        user=request.user,
        date__gte=start_date,
        date__lte=end_date
    )
    
    # Calculate totals
    total_sales = transactions.filter(transaction_type='sale', status='completed').aggregate(
        total=Sum('sale_price')
    )['total'] or 0
    
    total_commissions = transactions.filter(status='completed').aggregate(
        total=Sum('commission_amount')
    )['total'] or 0
    
    total_expenses = expenses.aggregate(total=Sum('amount'))['total'] or 0
    
    net_profit = total_commissions - total_expenses
    
    # Get transaction count
    transaction_count = transactions.count()
    expense_count = expenses.count()
    
    context = {
        'report_type': report_type,
        'start_date': start_date,
        'end_date': end_date,
        'total_sales': total_sales,
        'total_commissions': total_commissions,
        'total_expenses': total_expenses,
        'net_profit': net_profit,
        'transaction_count': transaction_count,
        'expense_count': expense_count,
        'transactions': transactions.order_by('-created_at')[:20],
        'expenses': expenses.order_by('-date')[:20],
    }
    
    return render(request, 'properties/financial_reports.html', context)


@login_required
def submit_report(request):
    """Submit a new report."""
    if request.method == 'POST':
        form = ReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            report.reporter = request.user
            report.save()
            messages.success(request, 'تم إرسال البلاغ بنجاح')
            return redirect('home')
    else:
        form = ReportForm()
    
    return render(request, 'properties/submit_report.html', {'form': form})


@login_required
@staff_required
def report_list(request):
    """List all reports for admin."""
    if not is_platform_admin(request.user):
        messages.error(request, 'ليس لديك صلاحية')
        return redirect('dashboard')
    
    reports = Report.objects.all().select_related('reporter', 'assigned_to')
    
    # Filter by status
    status_filter = request.GET.get('status')
    if status_filter:
        reports = reports.filter(status=status_filter)
    
    # Filter by type
    type_filter = request.GET.get('type')
    if type_filter:
        reports = reports.filter(report_type=type_filter)
    
    # Filter by priority
    priority_filter = request.GET.get('priority')
    if priority_filter:
        reports = reports.filter(priority=priority_filter)
    
    paginator = Paginator(reports, 20)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'properties/report_list.html', {
        'reports': page_obj,
        'page_obj': page_obj,
    })


@login_required
@staff_required
def report_detail(request, report_id):
    """View report details."""
    if not is_platform_admin(request.user):
        messages.error(request, 'ليس لديك صلاحية')
        return redirect('dashboard')
    
    report = get_object_or_404(Report, pk=report_id)
    actions = report.actions.all().select_related('performed_by')
    
    if request.method == 'POST':
        action_type = request.POST.get('action')
        notes = request.POST.get('notes', '')
        
        if action_type:
            # Create action record
            ReportAction.objects.create(
                report=report,
                action=action_type,
                notes=notes,
                performed_by=request.user
            )
            
            # Update report status based on action
            if action_type == Report.ACTION_CLOSE_REPORT:
                report.status = Report.STATUS_CLOSED
                report.resolved_at = timezone.now()
            elif action_type == Report.ACTION_REJECT_REPORT:
                report.status = Report.STATUS_REJECTED
            elif action_type in [Report.ACTION_DELETE_AD, Report.ACTION_HIDE_AD, Report.ACTION_SUSPEND_ACCOUNT]:
                report.status = Report.STATUS_REVIEWING
            
            report.save()
            messages.success(request, 'تم تنفيذ الإجراء')
            return redirect('report_detail', report_id=report_id)
    
    return render(request, 'properties/report_detail.html', {
        'report': report,
        'actions': actions,
    })


@login_required
def user_messages(request):
    """عرض رسائل المستخدم مع الدلالين."""
    from .models import MessageReadStatus
    
    # Get conversations where user is a participant
    conversations = Conversation.objects.filter(
        participants=request.user
    ).prefetch_related('participants').order_by('-updated_at')
    
    # Build messages list from conversations
    messages_data = []
    for conv in conversations:
        # Get the other participant
        other_user = conv.participants.exclude(id=request.user.id).first()
        if other_user:
            # Get last message from this conversation
            last_message = conv.chat_messages.last() if hasattr(conv, 'chat_messages') else None
            
            # Count unread messages
            unread_count = MessageReadStatus.objects.filter(
                message__conversation=conv,
                user=request.user,
                read_at__isnull=True
            ).count()
            
            if last_message:
                messages_data.append({
                    'conversation_id': conv.conversation_id,
                    'other_user': other_user,
                    'last_message': last_message,
                    'unread_count': unread_count,
                    'updated_at': conv.updated_at
                })
    
    # Sort by most recent activity
    messages_data.sort(key=lambda x: x['updated_at'], reverse=True)
    
    # Calculate total unread count
    total_unread = sum(item['unread_count'] for item in messages_data)
    
    return render(request, 'properties/user_messages.html', {
        'conversations': messages_data,
        'unread_count': total_unread,
    })


@login_required
def user_message_detail(request, message_id):
    """عرض تفاصيل رسالة المستخدم."""
    message = get_object_or_404(Message, pk=message_id)
    
    # Check if user has access to this message
    if message.sender != request.user and message.recipient != request.user:
        messages.error(request, 'ليس لديك صلاحية للوصول إلى هذه الرسالة')
        return redirect('user_messages')
    
    # Check if message is deleted for this user
    if (message.sender == request.user and message.is_deleted_by_sender) or \
       (message.recipient == request.user and message.is_deleted_by_recipient):
        messages.error(request, 'هذه الرسالة محذوفة')
        return redirect('user_messages')
    
    # Mark as read if user is recipient
    if message.recipient == request.user and not message.is_read:
        message.mark_as_read()
    
    return render(request, 'properties/user_message_detail.html', {
        'message': message,
    })


@login_required
def send_user_message(request, broker_id=None):
    """إرسال رسالة من مستخدم إلى دلال."""
    # Check if recipient broker exists
    recipient_broker = None
    if broker_id:
        recipient_broker = get_object_or_404(Broker, pk=broker_id)
    
    if request.method == 'POST':
        recipient_id = request.POST.get('recipient_id')
        message_text = request.POST.get('message')
        property_id = request.POST.get('property_id')
        
        if recipient_id and message_text:
            recipient = get_object_or_404(User, pk=recipient_id)
            recipient_broker_profile = get_broker(recipient)
            
            if not recipient_broker_profile:
                messages.error(request, 'المستلم ليس دلال')
            else:
                # Create or get conversation
                conversation, created = Conversation.objects.get_or_create(
                    conversation_type=Conversation.TYPE_DIRECT,
                    participants__in=[request.user, recipient],
                    defaults={
                        'conversation_id': uuid.uuid4(),
                        'created_by': request.user
                    }
                )
                
                if created:
                    # Add participants to new conversation
                    ConversationParticipant.objects.create(
                        conversation=conversation,
                        user=request.user,
                        joined_at=timezone.now()
                    )
                    ConversationParticipant.objects.create(
                        conversation=conversation,
                        user=recipient,
                        joined_at=timezone.now()
                    )
                
                # Determine message type based on property
                message_type = ChatMessage.TYPE_TEXT
                if property_id:
                    try:
                        prop = Property.objects.get(pk=property_id)
                        message_type = ChatMessage.TYPE_PROPERTY
                    except Property.DoesNotExist:
                        pass
                
                # Send message using MessageService
                try:
                    message = MessageService.send_message(
                        sender=request.user,
                        conversation=conversation,
                        content=message_text,
                        message_type=message_type,
                        property=Property.objects.get(pk=property_id) if property_id else None
                    )

                    # Recipient notification is dispatched inside MessageService.send_message

                    messages.success(request, 'تم إرسال الرسالة بنجاح')
                    return redirect('user_messages')
                except Exception as e:
                    messages.error(request, f'حدث خطأ في إرسال الرسالة: {str(e)}')
        else:
            messages.error(request, 'يرجى ملء جميع الحقول المطلوبة')
    
    # Get list of brokers to send message to
    brokers = Broker.objects.filter(is_active=True).exclude(user=request.user).select_related('user')
    
    return render(request, 'properties/send_user_message.html', {
        'brokers': brokers,
        'recipient_broker': recipient_broker,
    })


@login_required
@require_POST
def delete_user_message(request, message_id):
    """حذف رسالة المستخدم (حذف ناعم)."""
    message = get_object_or_404(ChatMessage, message_id=message_id)
    
    # Check if user has access to this message
    if message.sender != request.user:
        messages.error(request, 'ليس لديك صلاحية لحذف هذه الرسالة')
        return redirect('user_messages')
    
    # Soft delete the message
    message.is_deleted = True
    message.deleted_at = timezone.now()
    message.save()
    
    messages.success(request, 'تم حذف الرسالة')
    return redirect('user_messages')


@login_required
def send_message_view(request):
    """إرسال رسالة - دالة منفصلة لإدارة CSRF بشكل صحيح"""
    if request.method == 'POST':
        conversation_id = request.POST.get('conversation_id')
        message_content = request.POST.get('message_content')
        message_file = request.FILES.get('message_file')
        
        if conversation_id and (message_content or message_file):
            try:
                # Get conversation
                conversation = Conversation.objects.get(
                    conversation_id=conversation_id,
                    participants=request.user
                )
                
                # Get other participant
                other_user = conversation.participants.exclude(id=request.user.id).first()
                
                if not other_user:
                    messages.error(request, 'المستخدم غير موجود في المحادثة')
                    return redirect(f'/dashboard/messages/?conversation_id={conversation_id}')
                
                # Determine message type
                message_type = ChatMessage.TYPE_TEXT
                if message_file:
                    file_extension = message_file.name.split('.')[-1].lower()
                    if file_extension in ['jpg', 'jpeg', 'png', 'gif', 'webp']:
                        message_type = ChatMessage.TYPE_IMAGE
                    elif file_extension in ['mp3', 'wav', 'ogg', 'm4a']:
                        message_type = ChatMessage.TYPE_AUDIO
                    elif file_extension in ['mp4', 'webm', 'mov']:
                        message_type = ChatMessage.TYPE_VIDEO
                    else:
                        message_type = ChatMessage.TYPE_FILE
                
                # Create message using MessageService
                from .message_service import MessageService
                message = MessageService.send_message(
                    sender=request.user,
                    conversation=conversation,
                    content=message_content or '',
                    message_type=message_type
                )
                
                # Handle file attachment
                if message_file:
                    ChatMessageAttachment.objects.create(
                        message=message,
                        attachment_type=message_type,
                        file=message_file,
                        file_name=message_file.name,
                        file_size=message_file.size if hasattr(message_file, 'size') else 0
                    )
                
                # Update conversation timestamp
                conversation.updated_at = timezone.now()
                conversation.save()
                
                # Recipient notification is dispatched inside MessageService.send_message
                
                messages.success(request, 'تم إرسال الرسالة')
                return redirect(f'/dashboard/messages/?conversation_id={conversation_id}')
                
            except Conversation.DoesNotExist:
                messages.error(request, 'المحادثة غير موجودة')
            except Exception as e:
                logger.error("Error sending message: %s", e, exc_info=True)
                messages.error(request, 'تعذر إرسال الرسالة')
    
    return redirect('/dashboard/messages/')


@login_required
def create_conversation_view(request):
    """إنشاء محادثة جديدة - دالة منفصلة لحماية CSRF"""
    if request.method == 'POST':
        recipient_id = request.POST.get('recipient_id')
        if recipient_id:
            try:
                recipient = User.objects.get(id=recipient_id)
                
                # Check if conversation already exists
                existing_conversation = Conversation.objects.filter(
                    participants=request.user
                ).filter(participants=recipient).first()
                
                if existing_conversation:
                    # Navigate to existing conversation
                    return redirect(f'/dashboard/messages/?conversation_id={existing_conversation.conversation_id}')
                
                # Create new conversation
                conversation = Conversation.objects.create(
                    conversation_type=Conversation.TYPE_DIRECT
                )
                conversation.participants.add(request.user, recipient)
                
                # Navigate to new conversation
                return redirect(f'/dashboard/messages/?conversation_id={conversation.conversation_id}')
                
            except User.DoesNotExist:
                messages.error(request, 'المستخدم غير موجود')
            except Exception as e:
                logger.error("Error creating conversation: %s", e, exc_info=True)
                messages.error(request, 'تعذر إنشاء المحادثة')
    
    return redirect('/dashboard/messages/')


@login_required
def broker_messages_list(request):
    """قائمة رسائل الدلال بتصميم الماسنجر"""
    from .models import Broker, UserProfile, Conversation, Message
    
    message_type = request.GET.get('type', 'inbox')
    conversation_id = request.GET.get('conversation_id')
    
    # Get conversations for the user
    try:
        conversations = Conversation.objects.filter(
            participants=request.user
        ).prefetch_related('participants').order_by('-updated_at')
        
        # Add extra data to conversations
        conversations_data = []
        for conv in conversations:
            # Get the other participant
            other_user = conv.participants.exclude(id=request.user.id).first()
            # محادثة الضيف ليس لها طرف ثانٍ: الزائر بلا حساب، والدلال هو المشارك الوحيد
            guest_session = (conv.guest_sessions.first()
                             if conv.conversation_type == Conversation.TYPE_GUEST
                             else None)
            if other_user or guest_session:
                # Get last message from ChatMessage system
                last_message = None
                if hasattr(conv, 'chat_messages') and conv.chat_messages.exists():
                    last_message = conv.chat_messages.last()
                
                # Count unread messages using MessageReadStatus
                unread_count = 0
                if hasattr(conv, 'chat_messages'):
                    unread_count = MessageReadStatus.objects.filter(
                        message__conversation=conv,
                        user=request.user,
                        read_at__isnull=True
                    ).count()
                
                conversations_data.append({
                    'id': conv.conversation_id,  # Use conversation_id (UUID) instead of id
                    'other_user': other_user,
                    'display_name': (f'زائر: {guest_session.guest_name}' if guest_session
                                     else other_user.get_full_name() or other_user.username),
                    'is_guest': guest_session is not None,
                    'guest_phone': guest_session.guest_phone if guest_session else '',
                    'property_slug': (guest_session.property.slug
                                      if guest_session and guest_session.property else ''),
                    'last_message': last_message.content if last_message else '',
                    'last_message_time': last_message.created_at if last_message else conv.updated_at,
                    'last_message_is_from_me': last_message.sender == request.user if last_message else False,
                    'unread_count': unread_count,
                    'is_online': getattr(other_user, 'is_online', False)
                })
    except Exception as e:
        logger.error("Error loading conversations: %s", e, exc_info=True)
        conversations_data = []
    
    # Get active conversation
    active_conversation = None
    messages = []
    if conversation_id:
        try:
            active_conversation = Conversation.objects.get(
                conversation_id=conversation_id,  # Use conversation_id instead of id
                participants=request.user
            )
            other_user = active_conversation.participants.exclude(id=request.user.id).first()
            messages = active_conversation.chat_messages.all().order_by('created_at') if hasattr(active_conversation, 'chat_messages') else []
            
            # Mark messages as read using MessageReadStatus
            if hasattr(active_conversation, 'chat_messages'):
                # exclude(sender=..) يستثني رسائل الضيف لأن sender_id = NULL لا تطابق NOT IN
                not_from_me = Q(sender__isnull=True) | ~Q(sender=request.user)
                for msg in active_conversation.chat_messages.filter(not_from_me):
                    MessageReadStatus.objects.get_or_create(
                        message=msg,
                        user=request.user,
                        defaults={'read_at': timezone.now()}
                    )
            
            active_conversation = {
                'id': active_conversation.conversation_id,  # Use conversation_id
                'other_user': other_user,
                'is_guest': active_conversation.conversation_type == Conversation.TYPE_GUEST,
                'display_name': (f'زائر: {active_conversation.guest_sessions.first().guest_name}'
                                 if active_conversation.conversation_type == Conversation.TYPE_GUEST
                                 and active_conversation.guest_sessions.exists() else
                                 (other_user.get_full_name() or other_user.username
                                  if other_user else 'محادثة')),
                'guest_phone': (active_conversation.guest_sessions.first().guest_phone
                                if active_conversation.conversation_type == Conversation.TYPE_GUEST
                                and active_conversation.guest_sessions.exists() else ''),
                'is_online': getattr(other_user, 'is_online', False)
            }
        except Exception as e:
            logger.error("Error loading active conversation: %s", e, exc_info=True)
            pass
    
    # Count statistics
    try:
        
        # Get all conversations for user
        user_conversations = Conversation.objects.filter(participants=request.user)
        
        # Count total messages
        total_messages = ChatMessage.objects.filter(
            conversation__in=user_conversations
        ).count()
        
        # Count unread messages using MessageReadStatus
        unread_count = MessageReadStatus.objects.filter(
            message__conversation__in=user_conversations,
            user=request.user,
            read_at__isnull=True
        ).count()
        
        # Count sent messages
        sent_count = ChatMessage.objects.filter(
            conversation__in=user_conversations,
            sender=request.user
        ).count()
        
        # Count starred messages (using is_pinned field in ChatMessage)
        starred_count = ChatMessage.objects.filter(
            conversation__in=user_conversations,
            is_pinned=True
        ).count()
        
        # Count archived messages
        archived_count = Conversation.objects.filter(
            participants=request.user,
            is_archived=True
        ).count() if hasattr(Conversation, 'is_archived') else 0
        
        # Count spam messages (ChatMessage doesn't have spam field, set to 0)
        spam_count = 0
        
    except:
        total_messages = 0
        unread_count = 0
        sent_count = 0
        starred_count = 0
        archived_count = 0
        spam_count = 0
    
    context = {
        'conversations': conversations_data,
        'active_conversation': active_conversation,
        'messages': messages,
        'active_conversation_id': conversation_id,
        'message_type': message_type,
        'total_messages': total_messages,
        'unread_count': unread_count,
        'sent_count': sent_count,
        'starred_count': starred_count,
        'archived_count': archived_count,
        'spam_count': spam_count,
    }
    
    return render(request, 'properties/broker_messages_list.html', context)


@login_required
def send_broker_message(request, broker_id=None):
    """Send a message to another user (broker or regular user)."""
    from .models import ChatMessageAttachment
    from channels.layers import get_channel_layer
    from asgiref.sync import async_to_sync
    
    broker = get_broker(request.user)
    
    recipient_broker = None
    if broker_id:
        recipient_broker = get_object_or_404(Broker, pk=broker_id)
    
    if request.method == 'POST':
        recipient_id = request.POST.get('recipient')
        message_text = request.POST.get('message')
        attachments = request.FILES.getlist('attachment')
        
        if recipient_id and message_text:
            recipient = get_object_or_404(User, pk=recipient_id)
            recipient_broker_profile = get_broker(recipient)
            
            # Allow messaging to both brokers and regular users
            # Send message using MessageService
            conversation = Conversation.objects.filter(
                participants=request.user
            ).filter(participants=recipient, conversation_type=Conversation.TYPE_DIRECT).first()
            if not conversation:
                conversation = Conversation.objects.create(
                    conversation_type=Conversation.TYPE_DIRECT,
                    created_by=request.user,
                )
                conversation.participants.add(request.user, recipient)

            message = MessageService.send_message(
                sender=request.user,
                conversation=conversation,
                content=message_text,
                message_type=ChatMessage.TYPE_TEXT
            )
            
            # Handle attachments
            for attachment in attachments:
                mime = attachment.content_type or ''
                if mime.startswith('image/'):
                    attachment_type = ChatMessageAttachment.ATTACHMENT_IMAGE
                elif mime.startswith('video/'):
                    attachment_type = ChatMessageAttachment.ATTACHMENT_VIDEO
                elif mime.startswith('audio/'):
                    attachment_type = ChatMessageAttachment.ATTACHMENT_AUDIO
                else:
                    attachment_type = ChatMessageAttachment.ATTACHMENT_FILE
                ChatMessageAttachment.objects.create(
                    message=message,
                    attachment_type=attachment_type,
                    file=attachment,
                    file_name=attachment.name,
                    file_size=attachment.size,
                    file_type=mime,
                )
            
            # Send real-time notification via WebSocket
            channel_layer = get_channel_layer()
            async_to_sync(channel_layer.group_send)(
                f"notifications_{recipient.id}",
                {
                    'type': 'notification',
                    'notification': {
                        'type': 'new_message',
                        'title': 'رسالة جديدة',
                        'message': f'رسالة جديدة من {request.user.get_full_name() or request.user.username}',
                        'sender_id': request.user.id,
                        'sender_name': request.user.get_full_name() or request.user.username,
                        'message_id': message.id,
                        'message_preview': message_text[:100]
                    },
                    'timestamp': str(message.created_at)
                }
            )
            
            messages.success(request, 'تم إرسال الرسالة بنجاح')
            return redirect('broker_messaging')
        else:
            messages.error(request, 'يرجى ملء جميع الحقول')
    
    # Get list of brokers to send message to
    brokers = Broker.objects.filter(is_active=True).exclude(user=request.user).select_related('user')
    
    return render(request, 'properties/send_broker_message.html', {
        'brokers': brokers,
        'recipient_broker': recipient_broker,
    })


@login_required
@require_POST
def archive_message(request, message_id):
    """Archive a message/conversation."""
    
    message = get_object_or_404(Message, pk=message_id)
    
    # Check if user has access to this message
    if message.sender != request.user and message.recipient != request.user:
        return JsonResponse({'success': False, 'error': 'ليس لديك صلاحية'})
    
    # Archive the message
    message.archive()
    
    return JsonResponse({'success': True})


@login_required
def create_group_chat(request):
    """Create a new group chat."""
    from .models import Conversation, ConversationParticipant
    
    broker = get_broker(request.user)
    
    if request.method == 'POST':
        group_name = request.POST.get('group_name')
        group_description = request.POST.get('group_description')
        participants_ids = request.POST.getlist('participants')
        
        if not group_name:
            messages.error(request, 'اسم المجموعة مطلوب')
            return redirect('broker_messaging')
        
        if not participants_ids:
            messages.error(request, 'يجب اختيار مشارك واحد على الأقل')
            return redirect('broker_messaging')
        
        # Create conversation
        conversation = Conversation.objects.create(
            conversation_type=Conversation.TYPE_GROUP,
            name=group_name,
            description=group_description,
            created_by=request.user
        )
        
        # Add creator as admin participant
        ConversationParticipant.objects.create(
            conversation=conversation,
            user=request.user,
            role=ConversationParticipant.ROLE_ADMIN
        )
        
        # Add other participants
        for participant_id in participants_ids:
            try:
                participant = User.objects.get(pk=participant_id)
                ConversationParticipant.objects.create(
                    conversation=conversation,
                    user=participant,
                    role=ConversationParticipant.ROLE_MEMBER
                )
            except User.DoesNotExist:
                continue
        
        messages.success(request, 'تم إنشاء المجموعة بنجاح')
        return redirect('broker_messaging')
    
    return redirect('broker_messaging')


@login_required
@require_POST
def add_message_reaction(request, message_id):
    """Add or remove a reaction to a message."""
    from django.core.exceptions import PermissionDenied, ValidationError
    from .message_service import reactions_payload

    reaction_type = request.POST.get('reaction_type')

    if not reaction_type:
        return JsonResponse({'success': False, 'error': 'نوع الرد مطلوب'})

    try:
        message = _get_chat_message(message_id, request.user)
    except ChatMessage.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'الرسالة غير موجودة'}, status=404)
    except PermissionDenied:
        return JsonResponse({'success': False, 'error': 'ليس لديك صلاحية'}, status=403)

    try:
        action = MessageService.add_reaction(request.user, message, reaction_type)
    except (MessageServiceError, ValidationError):
        return JsonResponse({'success': False, 'error': 'نوع الرد غير صالح'})

    return JsonResponse({
        'success': True,
        'action': action,
        'message_id': str(message.message_id),
        'reactions': reactions_payload(message),
    })


@login_required
@require_POST
def edit_message(request, message_id):
    """Edit a message."""
    from django.core.exceptions import PermissionDenied

    new_content = (request.POST.get('content') or '').strip()

    if not new_content:
        return JsonResponse({'success': False, 'error': 'محتوى الرسالة مطلوب'})

    try:
        message = _get_chat_message(message_id, request.user)
    except ChatMessage.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'الرسالة غير موجودة'}, status=404)
    except PermissionDenied:
        return JsonResponse({'success': False, 'error': 'ليس لديك صلاحية'}, status=403)

    try:
        # Through the service so the edit is broadcast to everyone in the room.
        message = MessageService.edit_message(request.user, message, new_content)
    except MessageServiceError:
        return JsonResponse({'success': False, 'error': 'ليس لديك صلاحية'}, status=403)

    from .message_service import serialize_chat_message
    return JsonResponse({'success': True, 'message': serialize_chat_message(message, for_user=request.user)})


@login_required
@require_POST
def delete_message(request, message_id):
    """Delete a message (soft delete)."""
    from django.core.exceptions import PermissionDenied

    try:
        message = _get_chat_message(message_id, request.user)
    except ChatMessage.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'الرسالة غير موجودة'}, status=404)
    except PermissionDenied:
        return JsonResponse({'success': False, 'error': 'ليس لديك صلاحية'}, status=403)

    delete_for_everyone = request.POST.get('delete_for_everyone') in ('1', 'true', 'True')

    try:
        MessageService.delete_message(request.user, message, delete_for_everyone)
    except MessageServiceError:
        return JsonResponse({'success': False, 'error': 'ليس لديك صلاحية'}, status=403)

    return JsonResponse({'success': True, 'message_id': str(message.message_id)})


@login_required
@require_POST
def mark_message_read(request, message_id):
    """Mark a message as read."""
    from django.core.exceptions import PermissionDenied

    try:
        message = _get_chat_message(message_id, request.user)
    except ChatMessage.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'الرسالة غير موجودة'}, status=404)
    except PermissionDenied:
        return JsonResponse({'success': False, 'error': 'ليس لديك صلاحية'}, status=403)

    if message.sender_id == request.user.id:
        return JsonResponse({'success': False, 'error': 'لا يمكن وضع علامة قراءة على رسالتك'})

    try:
        MessageService.mark_as_read(request.user, message)
    except MessageServiceError:
        return JsonResponse({'success': False, 'error': 'ليس لديك صلاحية'}, status=403)

    return JsonResponse({'success': True, 'message_id': str(message.message_id)})


@login_required
def forward_message(request, message_id):
    """Forward a message to another conversation."""
    from .models import ChatMessage, Conversation
    
    original_message = get_object_or_404(ChatMessage, pk=message_id)
    
    # Check if user has access to the original message
    if not original_message.conversation.participants.filter(id=request.user.id).exists():
        messages.error(request, 'ليس لديك صلاحية')
        return redirect('broker_messaging')
    
    if request.method == 'POST':
        target_conversation_id = request.POST.get('target_conversation')
        
        if not target_conversation_id:
            messages.error(request, 'يجب اختيار المحادثة المستهدفة')
            return redirect('broker_messaging')
        
        target_conversation = get_object_or_404(Conversation, pk=target_conversation_id)
        
        # Check if user is a participant in the target conversation
        if not target_conversation.participants.filter(id=request.user.id).exists():
            messages.error(request, 'ليس لديك صلاحية')
            return redirect('broker_messaging')
        
        # Create forwarded message
        forwarded = ChatMessage.objects.create(
            conversation=target_conversation,
            sender=request.user,
            message_type=ChatMessage.TYPE_TEXT,
            content=original_message.content,
            reply_to=original_message
        )
        try:
            from .messaging_notifications import dispatch_new_message
            dispatch_new_message(forwarded)
            from . import realtime
            realtime.broadcast_message_created(forwarded)
        except Exception:
            pass
        
        messages.success(request, 'تم إعادة توجيه الرسالة بنجاح')
        return redirect('broker_messaging')
    
    # Get user's conversations for forwarding
    user_conversations = Conversation.objects.filter(
        participants=request.user,
        is_active=True
    ).exclude(pk=original_message.conversation.pk)
    
    return render(request, 'properties/forward_message.html', {
        'original_message': original_message,
        'conversations': user_conversations,
    })


@login_required
@require_POST
def mute_user(request, user_id):
    """Mute a user."""
    from .models import MutedUser
    
    user_to_mute = get_object_or_404(User, pk=user_id)
    
    if user_to_mute == request.user:
        return JsonResponse({'success': False, 'error': 'لا يمكن كتم نفسك'})
    
    MutedUser.objects.get_or_create(
        muter=request.user,
        muted=user_to_mute
    )
    
    return JsonResponse({'success': True, 'message': 'تم كتم المستخدم'})


@login_required
@require_POST
def unmute_user(request, user_id):
    """Unmute a user."""
    
    user_to_unmute = get_object_or_404(User, pk=user_id)
    
    MutedUser.objects.filter(
        muter=request.user,
        muted=user_to_unmute
    ).delete()
    
    return JsonResponse({'success': True, 'message': 'تم إلغاء كتم المستخدم'})


@login_required
@require_POST
def block_user_dashboard(request, user_id):
    """Block a user from dashboard."""
    from .models import BlockedUser

    user_to_block = get_object_or_404(User, pk=user_id)

    if user_to_block == request.user:
        return JsonResponse({'success': False, 'error': 'لا يمكن حظر نفسك'})

    BlockedUser.objects.get_or_create(
        blocker=request.user,
        blocked=user_to_block,
    )

    return JsonResponse({'success': True, 'message': 'تم حظر المستخدم'})


@login_required
@require_POST
def unblock_user_dashboard(request, user_id):
    """Unblock a user from dashboard."""

    user_to_unblock = get_object_or_404(User, pk=user_id)

    BlockedUser.objects.filter(
        blocker=request.user,
        blocked=user_to_unblock,
    ).delete()

    return JsonResponse({'success': True, 'message': 'تم إلغاء حظر المستخدم'})


@login_required
def message_notification_settings(request):
    """Manage message notification settings."""
    from .models import MessageNotificationSettings
    
    settings_obj, created = MessageNotificationSettings.objects.get_or_create(
        user=request.user
    )
    
    if request.method == 'POST':
        # Update notification type preferences
        settings_obj.new_message_notifications = request.POST.get('new_message_notifications') == 'on'
        settings_obj.mention_notifications = request.POST.get('mention_notifications') == 'on'
        settings_obj.reaction_notifications = request.POST.get('reaction_notifications') == 'on'
        settings_obj.reply_notifications = request.POST.get('reply_notifications') == 'on'
        settings_obj.group_mention_notifications = request.POST.get('group_mention_notifications') == 'on'
        
        # Update platform preferences
        settings_obj.in_app_notifications = request.POST.get('in_app_notifications') == 'on'
        settings_obj.browser_notifications = request.POST.get('browser_notifications') == 'on'
        settings_obj.email_notifications = request.POST.get('email_notifications') == 'on'
        settings_obj.sound_enabled = request.POST.get('sound_enabled') == 'on'
        
        # Update quiet hours
        settings_obj.quiet_hours_enabled = request.POST.get('quiet_hours_enabled') == 'on'
        settings_obj.quiet_hours_start = request.POST.get('quiet_hours_start') or None
        settings_obj.quiet_hours_end = request.POST.get('quiet_hours_end') or None
        
        settings_obj.save()
        messages.success(request, 'تم تحديث إعدادات الإشعارات بنجاح')
        return redirect('message_notification_settings')
    
    return render(request, 'properties/message_notification_settings.html', {
        'settings': settings_obj,
    })


@login_required
def security_settings(request):
    """Manage security settings."""
    from django.contrib.auth import update_session_auth_hash
    
    if request.method == 'POST':
        current_password = request.POST.get('current_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        # Change password
        if current_password and new_password:
            if request.user.check_password(current_password):
                if new_password == confirm_password:
                    request.user.set_password(new_password)
                    request.user.save()
                    update_session_auth_hash(request, request.user)
                    messages.success(request, 'تم تغيير كلمة المرور بنجاح')
                else:
                    messages.error(request, 'كلمة المرور الجديدة غير متطابقة')
            else:
                messages.error(request, 'كلمة المرور الحالية غير صحيحة')
        
        return redirect('security_settings')
    
    return render(request, 'properties/security_settings.html')


@login_required
def privacy_settings(request):
    """Manage privacy settings."""
    from .models import UserSettings
    
    settings_obj, created = UserSettings.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        # Update privacy settings
        settings_obj.profile_visibility = request.POST.get('profile_visibility', 'public')
        settings_obj.show_email = request.POST.get('show_email') == 'on'
        settings_obj.show_phone = request.POST.get('show_phone') == 'on'
        settings_obj.allow_messages = request.POST.get('allow_messages') == 'on'
        settings_obj.show_activity = request.POST.get('show_activity') == 'on'
        
        settings_obj.save()
        messages.success(request, 'تم تحديث إعدادات الخصوصية بنجاح')
        return redirect('privacy_settings')
    
    return render(request, 'properties/privacy_settings.html', {
        'settings': settings_obj,
    })


@login_required
def preferences_settings(request):
    """Manage user preferences."""
    
    settings_obj, created = UserSettings.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        # Update preferences
        settings_obj.language = request.POST.get('language', 'ar')
        settings_obj.theme = request.POST.get('theme', 'light')
        settings_obj.timezone = request.POST.get('timezone', 'Asia/Riyadh')
        settings_obj.currency = request.POST.get('currency', 'SAR')
        
        settings_obj.save()
        messages.success(request, 'تم تحديث التفضيلات بنجاح')
        return redirect('preferences_settings')
    
    return render(request, 'properties/preferences_settings.html', {
        'settings': settings_obj,
    })


@login_required
def account_management(request):
    """Manage account information."""
    if request.method == 'POST':
        # Update account information
        request.user.first_name = request.POST.get('first_name', '')
        request.user.last_name = request.POST.get('last_name', '')
        request.user.email = request.POST.get('email', '')
        
        if request.POST.get('phone'):
            request.user.phone = request.POST.get('phone')
        
        request.user.save()
        messages.success(request, 'تم تحديث معلومات الحساب بنجاح')
        return redirect('account_management')
    
    return render(request, 'properties/account_management.html', {
        'user': request.user,
    })


@login_required
def settings_hub(request):
    """Main settings hub page."""
    return render(request, 'properties/settings_hub.html')


@login_required
def activity_page(request):
    """Display user activity."""
    from .models import PropertySave, ChatMessage, PropertyViewStats
    
    # Get user's recent activities
    saved_properties = PropertySave.objects.filter(user=request.user).select_related('property').order_by('-created_at')[:10]
    sent_messages = ChatMessage.objects.filter(sender=request.user).order_by('-created_at')[:10]
    
    return render(request, 'properties/activity_page.html', {
        'saved_properties': saved_properties,
        'sent_messages': sent_messages,
    })


@login_required
@staff_required
def bulk_message_create(request):
    """Create and send bulk messages to users or brokers."""
    from .models import BulkMessage, Broker
    
    if request.method == 'POST':
        target_type = request.POST.get('target_type', 'all_users')
        title = request.POST.get('title', '')
        message = request.POST.get('message', '')
        scheduled_at = request.POST.get('scheduled_at')
        
        if not title or not message:
            messages.error(request, 'العنوان والرسالة مطلوبان')
            return redirect('bulk_message_create')
        
        # Create bulk message
        bulk_msg = BulkMessage.objects.create(
            sender=request.user,
            target_type=target_type,
            title=title,
            message=message,
            status='pending'
        )
        
        if scheduled_at:
            from datetime import datetime
            bulk_msg.scheduled_at = datetime.fromisoformat(scheduled_at)
        
        # Get recipients based on target type
        recipients = []
        if target_type == 'all_users':
            recipients = User.objects.filter(is_active=True)
        elif target_type == 'all_brokers':
            recipients = User.objects.filter(broker__isnull=False, is_active=True)
        elif target_type == 'active_users':
            thirty_days_ago = timezone.now() - timezone.timedelta(days=30)
            recipients = User.objects.filter(is_active=True, last_login__gte=thirty_days_ago)
        elif target_type == 'active_brokers':
            thirty_days_ago = timezone.now() - timezone.timedelta(days=30)
            recipients = User.objects.filter(broker__isnull=False, is_active=True, last_login__gte=thirty_days_ago)
        elif target_type == 'specific_users':
            user_ids = request.POST.getlist('user_ids')
            recipients = User.objects.filter(id__in=user_ids, is_active=True)
        elif target_type == 'specific_brokers':
            broker_ids = request.POST.getlist('broker_ids')
            recipients = User.objects.filter(broker__id__in=broker_ids, is_active=True)
        
        bulk_msg.total_recipients = recipients.count()
        bulk_msg.save()
        
        # Send messages
        sent_count = 0
        failed_count = 0
        
        from .models import ChatMessage, Conversation, ConversationParticipant
        
        for recipient in recipients:
            try:
                # Create or get conversation
                conversation, created = Conversation.objects.get_or_create(
                    conversation_type='direct',
                    defaults={'name': f'{request.user.username} - {recipient.username}'}
                )
                
                if created:
                    # Add participants
                    ConversationParticipant.objects.create(
                        conversation=conversation,
                        user=request.user,
                        role='admin'
                    )
                    ConversationParticipant.objects.create(
                        conversation=conversation,
                        user=recipient,
                        role='member'
                    )
                
                # Create message
                created_msg = ChatMessage.objects.create(
                    conversation=conversation,
                    sender=request.user,
                    content=message,
                    message_type='text'
                )
                try:
                    from .messaging_notifications import dispatch_new_message
                    dispatch_new_message(created_msg)
                    from . import realtime
                    realtime.broadcast_message_created(created_msg)
                except Exception:
                    pass
                
                sent_count += 1
            except Exception as e:
                failed_count += 1
        
        bulk_msg.sent_count = sent_count
        bulk_msg.failed_count = failed_count
        bulk_msg.status = 'sent'
        bulk_msg.sent_at = timezone.now()
        bulk_msg.save()
        
        messages.success(request, f'تم إرسال الرسالة إلى {sent_count} مستخدم. فشل الإرسال لـ {failed_count} مستخدم.')
        return redirect('bulk_message_list')
    
    # Get users and brokers for selection
    all_users = User.objects.filter(is_active=True).order_by('username')
    all_brokers = User.objects.filter(broker__isnull=False, is_active=True).select_related('broker').order_by('username')
    
    return render(request, 'properties/bulk_message_create.html', {
        'all_users': all_users,
        'all_brokers': all_brokers,
    })


@login_required
@staff_required
def bulk_message_list(request):
    """List all bulk messages."""
    from .models import BulkMessage
    
    bulk_messages = BulkMessage.objects.all().order_by('-created_at')
    
    return render(request, 'properties/bulk_message_list.html', {
        'bulk_messages': bulk_messages,
    })


@login_required
def messaging_dashboard(request):
    """Professional messaging dashboard with dark theme."""
    from .models import Conversation, ConversationParticipant, ChatMessage
    
    user = request.user
    folder = request.GET.get('folder', 'all')
    search = request.GET.get('search', '')
    
    # Get user's conversations
    conversations = Conversation.objects.filter(
        participants=user,
        is_active=True
    ).select_related('created_by').prefetch_related('participants_info')
    
    # Filter by folder
    if folder == 'inbox':
        conversations = conversations.filter(participants_info__user=user, participants_info__folder='inbox')
    elif folder == 'sent':
        conversations = conversations.filter(participants_info__user=user, participants_info__folder='sent')
    elif folder == 'starred':
        conversations = conversations.filter(participants_info__user=user, participants_info__is_starred=True)
    elif folder == 'archived':
        conversations = conversations.filter(participants_info__user=user, participants_info__is_archived=True)
    
    # Search filter
    if search:
        conversations = conversations.filter(
            Q(name__icontains=search) |
            Q(description__icontains=search)
        )
    
    conversations = conversations.order_by('-last_message_at', '-created_at')
    
    # Calculate counts
    all_count = Conversation.objects.filter(participants=user, is_active=True).count()
    inbox_count = ConversationParticipant.objects.filter(user=user, folder='inbox').count()
    
    return render(request, 'properties/messaging_dashboard.html', {
        'conversations': conversations,
        'folder': folder,
        'search': search,
        'all_count': all_count,
        'inbox_count': inbox_count,
    })


@login_required
def api_conversations_list(request):
    """API endpoint to list conversations."""
    
    user = request.user
    folder = request.GET.get('folder', 'all')
    search = request.GET.get('search', '')
    
    conversations = Conversation.objects.filter(
        participants=user,
        is_active=True
    ).select_related('created_by').prefetch_related('participants_info', 'chat_messages')
    
    # Filter by folder
    if folder == 'inbox':
        conversations = conversations.filter(participants_info__user=user, participants_info__folder='inbox')
    elif folder == 'sent':
        conversations = conversations.filter(participants_info__user=user, participants_info__folder='sent')
    elif folder == 'starred':
        conversations = conversations.filter(participants_info__user=user, participants_info__is_starred=True)
    elif folder == 'archived':
        conversations = conversations.filter(participants_info__user=user, participants_info__is_archived=True)
    
    # Search filter
    if search:
        conversations = conversations.filter(
            Q(name__icontains=search) |
            Q(description__icontains=search)
        )
    
    conversations = conversations.order_by('-last_message_at', '-created_at')
    
    # Serialize conversations
    conversations_data = []
    for conv in conversations:
        participant_info = conv.participants_info.filter(user=user).first()
        other_participant = conv.get_other_participant(user)
        last_message = conv.chat_messages.filter(is_deleted=False).first()
        
        conversations_data.append({
            'id': str(conv.conversation_id),
            'name': other_participant.get_full_name() if other_participant else conv.name,
            'avatar': ((other_participant.get_full_name() if other_participant else conv.name)[0].upper() if (other_participant.get_full_name() if other_participant else conv.name) else '?'),
            'preview': last_message.content[:50] if last_message else 'لا توجد رسائل',
            'time': conv.last_message_at.strftime('%H:%M') if conv.last_message_at else '',
            'unread': not participant_info.last_read_at or (conv.last_message_at and conv.last_message_at > participant_info.last_read_at),
            'starred': participant_info.is_starred if participant_info else False,
            'type': {'direct': 'مباشر', 'group': 'مجموعة', 'support': 'دعم',
                     'guest': 'ضيف'}.get(conv.conversation_type, 'مباشر'),
            'is_guest': conv.conversation_type == 'guest',
            'conversation_id': str(conv.conversation_id),
        })
    
    # Calculate counts
    all_count = Conversation.objects.filter(participants=user, is_active=True).count()
    inbox_count = ConversationParticipant.objects.filter(user=user, folder='inbox').count()
    
    return JsonResponse({
        'conversations': conversations_data,
        'counts': {
            'all': all_count,
            'inbox': inbox_count,
        }
    })


def _get_user_conversation(conversation_id, user):
    """Resolve a conversation from either its UUID or its int PK, requiring participation.

    Chat clients and the URL routes do not agree on which identifier to send; querying
    the UUID field with a numeric string raises ValidationError (HTTP 500) instead of 404.
    Raises Conversation.DoesNotExist when nothing matches.
    """
    value = str(conversation_id or '').strip()
    if not value:
        raise Conversation.DoesNotExist

    if value.isdigit():
        return Conversation.objects.get(id=int(value), participants=user)

    import uuid as _uuid
    try:
        _uuid.UUID(value)
    except ValueError:
        raise Conversation.DoesNotExist
    return Conversation.objects.get(conversation_id=value, participants=user)


def _get_chat_message(message_ref, user):
    """Resolve a ChatMessage from its UUID ``message_id`` or int PK, checking access.

    The chat UI and the WebSocket only ever carry the UUID, while these routes used
    ``<int:message_id>`` + ``pk=``, so reacting/editing/deleting from the interface 404'd.
    Raises ChatMessage.DoesNotExist or PermissionDenied.
    """
    from .models import ChatMessage
    from django.core.exceptions import PermissionDenied

    value = str(message_ref or '').strip()
    if not value:
        raise ChatMessage.DoesNotExist

    if value.isdigit():
        message = ChatMessage.objects.filter(id=int(value)).first()
    else:
        message = ChatMessage.objects.filter(message_id=value).first()

    if message is None:
        raise ChatMessage.DoesNotExist

    conversation = message.conversation
    if conversation is None or not conversation.participants.filter(id=user.id).exists():
        raise PermissionDenied
    return message


@login_required
def api_conversation_detail(request, conversation_id):
    """API endpoint to get conversation details with messages."""
    from .models import Conversation, ChatMessage, MessageReadStatus, UserOnlineStatus

    try:
        conversation = _get_user_conversation(conversation_id, request.user)
    except Conversation.DoesNotExist:
        return JsonResponse({'error': 'Conversation not found'}, status=404)

    other_participant = conversation.get_other_participant(request.user)
    
    # Get messages
    messages = ChatMessage.objects.filter(
        conversation=conversation,
        is_deleted=False
    ).select_related('sender', 'guest_session', 'property', 'hotel', 'resort').prefetch_related('attachments').order_by('created_at')
    
    # Serialize messages
    from .message_service import serialize_chat_message
    messages_data = [serialize_chat_message(msg, for_user=request.user) for msg in messages]

    display_name = (other_participant.get_full_name() or other_participant.username) if other_participant else (conversation.name or 'محادثة')
    online = False
    if other_participant:
        online = UserOnlineStatus.objects.filter(
            user=other_participant,
            status=UserOnlineStatus.STATUS_ONLINE,
        ).exists()

    return JsonResponse({
        'id': str(conversation.conversation_id),
        'conversation_id': str(conversation.conversation_id),
        'name': display_name,
        'avatar': display_name[0].upper(),
        'online': online,
        'messages': messages_data,
    })


@login_required
def api_conversation_star(request, conversation_id):
    """API endpoint to toggle star on conversation."""
    
    try:
        conversation = Conversation.objects.get(conversation_id=conversation_id)
        participant = ConversationParticipant.objects.get(
            conversation=conversation,
            user=request.user
        )
        participant.is_starred = not participant.is_starred
        participant.save()
        
        return JsonResponse({'success': True, 'starred': participant.is_starred})
    except (Conversation.DoesNotExist, ConversationParticipant.DoesNotExist):
        return JsonResponse({'success': False, 'error': 'Not found'}, status=404)


@login_required
def api_conversation_archive(request, conversation_id):
    """API endpoint to archive conversation."""
    
    try:
        conversation = Conversation.objects.get(conversation_id=conversation_id)
        participant = ConversationParticipant.objects.get(
            conversation=conversation,
            user=request.user
        )
        participant.is_archived = not participant.is_archived
        participant.save()
        
        return JsonResponse({'success': True, 'archived': participant.is_archived})
    except (Conversation.DoesNotExist, ConversationParticipant.DoesNotExist):
        return JsonResponse({'success': False, 'error': 'Not found'}, status=404)


CHAT_ALLOWED_MIME_TYPES = {
    'image/jpeg', 'image/png', 'image/gif', 'image/webp',
    'video/mp4', 'video/webm', 'video/quicktime',
    'audio/mpeg', 'audio/wav', 'audio/ogg',
    'application/pdf',
    'application/msword',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/vnd.ms-excel',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'application/zip', 'application/x-zip-compressed',
    'application/x-rar-compressed',
}
CHAT_MAX_FILE_SIZE = 10 * 1024 * 1024


def _chat_file_guard(file):
    """Return (attachment_type, error_message) for an upload.

    ``content_type`` comes from the client, so the sniffed MIME type is what decides
    whether the file is allowed and how it renders.
    """
    if file.size > CHAT_MAX_FILE_SIZE:
        return None, 'حجم الملف يتجاوز 10MB'

    sniffed = None
    if Magic is not None:
        try:
            file.seek(0)
            sniffed = Magic.from_buffer(file.read(2048), mime=True)
            file.seek(0)
        except Exception:
            logger.exception('MIME sniffing failed for %s', getattr(file, 'name', '?'))

    mime = sniffed or (file.content_type or '')
    if mime not in CHAT_ALLOWED_MIME_TYPES:
        return None, f'نوع الملف غير مسموح ({mime or "غير معروف"})'

    if mime.startswith('image/'):
        return 'image', None
    if mime.startswith('video/'):
        return 'video', None
    if mime.startswith('audio/'):
        return 'audio', None
    return 'file', None


@login_required
def api_upload_attachment(request):
    """API endpoint to upload file attachments with security validation."""
    import magic
    
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'}, status=405)
    
    if 'file' not in request.FILES:
        return JsonResponse({'success': False, 'error': 'No file provided'}, status=400)
    
    file = request.FILES['file']
    
    # File size validation (max 10MB)
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    if file.size > MAX_FILE_SIZE:
        return JsonResponse({'success': False, 'error': 'File size exceeds 10MB limit'}, status=400)
    
    # File type validation using magic numbers
    ALLOWED_MIME_TYPES = {
        'image/jpeg', 'image/png', 'image/gif', 'image/webp',
        'video/mp4', 'video/webm', 'video/quicktime',
        'audio/mpeg', 'audio/wav', 'audio/ogg',
        'application/pdf',
        'application/msword',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'application/vnd.ms-excel',
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'application/zip', 'application/x-zip-compressed',
        'application/x-rar-compressed',
    }
    
    # Read file to detect MIME type
    file.seek(0)
    file_content = file.read()
    file_mime = magic.from_buffer(file_content, mime=True)
    file.seek(0)
    
    if file_mime not in ALLOWED_MIME_TYPES:
        return JsonResponse({'success': False, 'error': f'File type {file_mime} not allowed'}, status=400)
    
    # Additional validation for image dimensions
    if file_mime.startswith('image/'):
        try:
            from PIL import Image
            img = Image.open(file)
            width, height = img.size
            MAX_DIMENSION = 4096
            if width > MAX_DIMENSION or height > MAX_DIMENSION:
                return JsonResponse({'success': False, 'error': f'Image dimensions exceed {MAX_DIMENSION}px limit'}, status=400)
        except Exception as e:
            return JsonResponse({'success': False, 'error': 'Invalid image file'}, status=400)
    
    # Determine attachment type
    attachment_type = 'file'
    if file_mime.startswith('image/'):
        attachment_type = 'image'
    elif file_mime.startswith('video/'):
        attachment_type = 'video'
    elif file_mime.startswith('audio/'):
        attachment_type = 'audio'
    
    # Save file into the conversation as a chat attachment
    conversation_id = request.POST.get('conversation_id')
    if not conversation_id:
        return JsonResponse({'success': False, 'error': 'conversation_id is required'}, status=400)

    try:
        conversation = _get_user_conversation(conversation_id, request.user)
    except Conversation.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Not found'}, status=404)

    try:
        message = MessageService.send_attachment(
            sender=request.user,
            conversation=conversation,
            attachment_type=attachment_type,
            file=file,
            file_name=file.name,
            file_size=file.size,
            mime_type=file_mime,
        )
        attachment = message.attachments.first()

        return JsonResponse({
            'success': True,
            'attachment_id': attachment.id,
            'message_id': str(message.message_id),
            'conversation_id': str(conversation.conversation_id),
            'file_url': attachment.file.url,
            'file_name': attachment.file_name,
            'file_size': attachment.file_size,
            'mime_type': attachment.file_type,
        })
    except Exception:
        logger.exception('Attachment upload failed in conversation %s', conversation_id)
        return JsonResponse({'success': False, 'error': 'تعذّر رفع الملف'}, status=500)


@login_required
def api_attach_property(request):
    """API endpoint to attach a property/hotel/resort to a message."""
    from .models import Property, Hotel, Resort
    
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'}, status=405)
    
    data = json.loads(request.body)
    property_type = data.get('type')  # 'property', 'hotel', 'resort'
    property_id = data.get('id')
    
    if not property_type or not property_id:
        return JsonResponse({'success': False, 'error': 'Type and ID are required'}, status=400)
    
    try:
        if property_type == 'property':
            property = Property.objects.get(id=property_id)
            return JsonResponse({
                'success': True,
                'type': 'property',
                'name': property.title,
                'image': property.main_image.url if property.main_image else '',
                'price': f'{property.price:,} د.ع',
                'location': property.city or property.governorate,
                'url': f'/property/{property.slug}/',
            })
        elif property_type == 'hotel':
            hotel = Hotel.objects.get(id=property_id)
            return JsonResponse({
                'success': True,
                'type': 'hotel',
                'name': hotel.name,
                'image': hotel.main_image.url if hotel.main_image else '',
                'price': hotel.price_range,
                'location': hotel.city or hotel.governorate,
                'url': f'/hotel/{hotel.slug}/',
            })
        elif property_type == 'resort':
            resort = Resort.objects.get(id=property_id)
            return JsonResponse({
                'success': True,
                'type': 'resort',
                'name': resort.name,
                'image': resort.main_image.url if resort.main_image else '',
                'price': resort.price_range,
                'location': resort.city or resort.governorate,
                'url': f'/resort/{resort.slug}/',
            })
        else:
            return JsonResponse({'success': False, 'error': 'Invalid property type'}, status=400)
    except (Property.DoesNotExist, Hotel.DoesNotExist, Resort.DoesNotExist):
        return JsonResponse({'success': False, 'error': 'Property not found'}, status=404)


@login_required
@staff_required
def broker_statistics_view(request):
    """View broker statistics."""
    from .models import BrokerIndividualStats, BrokerSystemStats
    
    # Get system stats
    system_stats = BrokerSystemStats.objects.first()
    
    # Get individual broker stats
    broker_stats = BrokerIndividualStats.objects.select_related('broker').all().order_by('-properties_added')
    
    return render(request, 'properties/broker_statistics.html', {
        'system_stats': system_stats,
        'broker_stats': broker_stats,
    })

# User Settings Views

@login_required
def user_settings(request):
    """Main user settings page with tabs"""
    # Get or create user settings
    settings_obj, created = UserSettings.objects.get_or_create(user=request.user)
    
    # Get user's favorites
    favorite_properties = PropertySave.objects.filter(user=request.user).select_related('property')[:10]
    
    # Get blocked users
    blocked_users = BlockedUser.objects.filter(blocker=request.user).select_related('blocked')
    
    # Get saved searches
    saved_searches = SavedSearch.objects.filter(user=request.user)
    
    # Get recent viewed properties
    viewed_cache_key = f'user_{request.user.id}_viewed_properties'
    viewed_properties = cache.get(viewed_cache_key, [])
    
    context = {
        'settings': settings_obj,
        'favorite_properties': favorite_properties,
        'blocked_users': blocked_users,
        'saved_searches': saved_searches,
        'viewed_properties': viewed_properties[:10],
    }
    
    return render(request, 'properties/user_settings.html', context)


@login_required
def settings_hub_enhanced_view(request):
    """Enhanced settings hub with modern design"""
    from properties.models import PropertySave, UserProfile, Broker
    
    # Get user profile
    try:
        user_profile = request.user.profile
    except UserProfile.DoesNotExist:
        user_profile = UserProfile.objects.create(user=request.user)
    
    # Get broker information
    broker = None
    try:
        broker = Broker.objects.get(user=request.user)
    except Broker.DoesNotExist:
        pass
    
    # Get favorites
    try:
        favorites = PropertySave.objects.filter(user=request.user).select_related('property')
    except:
        favorites = []
    
    context = {
        'user': request.user,
        'unread_count': 0,
        'broker': broker,
    }
    
    return render(request, 'properties/settings_hub_enhanced.html', context)


@login_required
def user_settings_profile(request):
    """Update user profile settings"""
    settings_obj, _ = UserSettings.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        profile_form = UserProfileForm(request.POST, instance=settings_obj)
        basic_form = UserBasicInfoForm(request.POST, instance=request.user)
        
        if profile_form.is_valid() and basic_form.is_valid():
            profile_form.save()
            basic_form.save()
            messages.success(request, 'تم تحديث الملف الشخصي بنجاح')
            return redirect('user_settings_profile')
    else:
        profile_form = UserProfileForm(instance=settings_obj)
        basic_form = UserBasicInfoForm(instance=request.user)
    
    return render(request, 'properties/user_settings_profile.html', {
        'profile_form': profile_form,
        'basic_form': basic_form,
    })


@login_required
def user_settings_security(request):
    """Update user security settings"""
    from .models import UserDevice
    
    settings_obj, _ = UserSettings.objects.get_or_create(user=request.user)
    
    # Track current device
    current_device = None
    try:
        current_device = UserDevice.objects.filter(user=request.user, is_current=True).first()
        if not current_device:
            # Create device record if doesn't exist
            current_device = UserDevice.create_from_request(request)
    except Exception as e:
        # If device creation fails, continue without it
        pass
    
    # Get all user devices
    user_devices = UserDevice.objects.filter(user=request.user).order_by('-last_seen', '-login_at')
    
    if request.method == 'POST':
        form = UserSecurityForm(request.POST)
        
        if form.is_valid():
            current_password = form.cleaned_data.get('current_password')
            new_password = form.cleaned_data.get('new_password')
            confirm_password = form.cleaned_data.get('confirm_password')
            
            # Verify current password
            if request.user.check_password(current_password):
                if new_password and new_password == confirm_password:
                    request.user.set_password(new_password)
                    request.user.save()
                    messages.success(request, 'تم تغيير كلمة المرور بنجاح')
                    return redirect('login')
                else:
                    messages.error(request, 'كلمة المرور الجديدة غير متطابقة')
            else:
                messages.error(request, 'كلمة المرور الحالية غير صحيحة')
    else:
        form = UserSecurityForm()
    
    return render(request, 'properties/user_settings_security.html', {
        'form': form,
        'settings': settings_obj,
        'devices': user_devices,
        'current_device': current_device,
    })


@login_required
@require_POST
def revoke_device_access(request, device_id):
    """Revoke access for a specific device"""
    
    device = get_object_or_404(UserDevice, id=device_id, user=request.user)
    
    if device.is_current:
        messages.error(request, 'لا يمكن إلغاء تفعيل الجهاز الحالي')
    else:
        device.deactivate()
        messages.success(request, 'تم إلغاء تفعيل الجهاز بنجاح')
    
    return redirect('user_settings_security')


@login_required
def user_settings_notifications(request):
    """Update user notification settings"""
    settings_obj, _ = UserSettings.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = UserNotificationForm(request.POST, instance=settings_obj)
        
        if form.is_valid():
            form.save()
            messages.success(request, 'تم تحديث إعدادات الإشعارات بنجاح')
            return redirect('user_settings_notifications')
    else:
        form = UserNotificationForm(instance=settings_obj)
    
    return render(request, 'properties/user_settings_notifications.html', {
        'form': form,
    })


@login_required
def user_settings_privacy(request):
    """Update user privacy settings"""
    settings_obj, _ = UserSettings.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = UserPrivacyForm(request.POST, instance=settings_obj)
        
        if form.is_valid():
            form.save()
            messages.success(request, 'تم تحديث إعدادات الخصوصية بنجاح')
            return redirect('user_settings_privacy')
    else:
        form = UserPrivacyForm(instance=settings_obj)
    
    return render(request, 'properties/user_settings_privacy.html', {
        'form': form,
    })


@login_required
def user_settings_preferences(request):
    """Update user preferences"""
    settings_obj, _ = UserSettings.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = UserPreferencesForm(request.POST, instance=settings_obj)
        
        if form.is_valid():
            form.save()
            messages.success(request, 'تم تحديث التفضيلات بنجاح')
            return redirect('user_settings_preferences')
    else:
        form = UserPreferencesForm(instance=settings_obj)
    
    return render(request, 'properties/user_settings_preferences.html', {
        'form': form,
    })


@login_required
def user_settings_favorites(request):
    """View user's favorites"""
    favorite_properties = PropertySave.objects.filter(user=request.user).select_related('property')
    
    return render(request, 'properties/user_settings_favorites.html', {
        'favorite_properties': favorite_properties,
    })


@login_required
def user_settings_messages(request):
    """View user's messages and blocked users"""
    messages_qs = get_accessible_messages(request.user).select_related('sender', 'recipient', 'conversation')
    blocked_users = BlockedUser.objects.filter(blocker=request.user).select_related('blocked')
    
    return render(request, 'properties/user_settings_messages.html', {
        'messages': messages_qs[:50],
        'blocked_users': blocked_users,
    })


@login_required
@require_POST
def block_user_settings(request):
    form = BlockUserForm(request.user, request.POST)
    
    if form.is_valid():
        blocked_user = form.cleaned_data['blocked_user']
        reason = form.cleaned_data['reason']
        
        BlockedUser.objects.create(
            blocker=request.user,
            blocked=blocked_user,
            reason=reason
        )
        
        messages.success(request, 'تم حظر المستخدم بنجاح')
    else:
        messages.error(request, 'حدث خطأ أثناء حظر المستخدم')
    
    return redirect('user_settings_messages')


@login_required
@require_POST
def unblock_user_settings(request, blocked_user_id):
    """Unblock a user from settings"""
    blocked_user = get_object_or_404(BlockedUser, blocker=request.user, blocked_id=blocked_user_id)
    blocked_user.delete()
    
    messages.success(request, 'تم إلغاء حظر المستخدم بنجاح')
    return redirect('user_settings_messages')


@login_required
def user_settings_activity(request):
    """View user's activity log"""
    
    # Get recently viewed properties
    viewed_cache_key = f'user_{request.user.id}_viewed_properties'
    viewed_properties = cache.get(viewed_cache_key, [])
    
    # Get saved searches
    saved_searches = SavedSearch.objects.filter(user=request.user)
    
    return render(request, 'properties/user_settings_activity.html', {
        'viewed_properties': viewed_properties[:20],
        'saved_searches': saved_searches,
    })


@login_required
def user_settings_account(request):
    """Account management - download data, disable, delete"""
    settings_obj, _ = UserSettings.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'disable':
            settings_obj.account_disabled = True
            settings_obj.disabled_at = timezone.now()
            settings_obj.disabled_reason = request.POST.get('reason', '')
            settings_obj.save()
            
            # Logout user
            logout(request)
            messages.success(request, 'تم تعطيل حسابك مؤقتاً')
            return redirect('home')
        
        elif action == 'delete':
            # Permanently delete account
            user = request.user
            logout(request)
            user.delete()
            messages.success(request, 'تم حذف حسابك نهائياً')
            return redirect('home')
        
        elif action == 'download':
            # Download user data as JSON
            from django.http import HttpResponse
            
            user_data = {
                'user': {
                    'username': request.user.username,
                    'email': request.user.email,
                    'first_name': request.user.first_name,
                    'last_name': request.user.last_name,
                    'date_joined': request.user.date_joined.isoformat(),
                },
                'settings': {
                    'phone': settings_obj.phone,
                    'governorate': settings_obj.governorate,
                    'city': settings_obj.city,
                }
            }
            
            response = HttpResponse(json.dumps(user_data, indent=2, ensure_ascii=False), content_type='application/json')
            response['Content-Disposition'] = f'attachment; filename="{request.user.username}_data.json"'
            return response
    
    return render(request, 'properties/user_settings_account.html', {'settings': settings_obj})


# ==================== Admin Panel Views ====================

@login_required
def admin_panel_enhanced(request):
    """لوحة تحكم الإدارة الاحترافية - نسخة محسنة"""
    from django.db.models import Sum, Count, Q, Avg
    from datetime import timedelta, datetime

    if not request.user.is_staff:
        messages.error(request, 'ليس لديك صلاحية للوصول إلى لوحة الإدارة')
        return redirect('home')
    
    # إحصائيات أساسية
    total_properties = Property.objects.count()
    active_properties = Property.objects.filter(status='active').count()
    sold_properties = Property.objects.filter(status='sold').count()
    
    total_users = User.objects.count()
    active_users = User.objects.filter(is_active=True).count()
    total_brokers = Broker.objects.count()
    
    # إحصائيات الاشتراكات
    total_subscriptions = BrokerPlanSubscription.objects.none().count()
    
    # إحصائيات الدلالين
    active_brokers = Broker.objects.filter(is_active=True).count()
    verified_brokers = Broker.objects.filter(is_verified=True).count()
    
    # إحصائيات الإيرادات
    today = timezone.now().date()
    yesterday = today - timedelta(days=1)
    
    daily_revenue = FinancialTransaction.objects.filter(
        created_at__date=today,
        status='completed'
    ).aggregate(total=Sum('sale_price'))['total'] or 0
    
    avg_revenue = FinancialTransaction.objects.filter(
        created_at__date__gte=today - timedelta(days=30),
        status='completed'
    ).aggregate(avg=Avg('sale_price'))['avg'] or 0
    
    # إحصائيات المشاهدات
    try:
        total_views = PropertyViewStats.objects.aggregate(total=Sum('total_views'))['total'] or 0
        today_views = PropertyViewStats.objects.filter(updated_at__date=today).aggregate(total=Sum('total_views'))['total'] or 0
        yesterday_views = PropertyViewStats.objects.filter(updated_at__date=yesterday).aggregate(total=Sum('total_views'))['total'] or 0
    except Exception:
        total_views = 0
        today_views = 0
        yesterday_views = 0
    
    # المستخدمين المتصلين (محاكاة)
    online_users = int(active_users * 0.15)  # تقدير 15% من المستخدمين النشطين
    
    # إحصائيات المحافظات
    governorate_stats = []
    for code, name in IRAQ_GOVERNORATES:
        count = Property.objects.filter(governorate=code).count()
        if count > 0:
            governorate_stats.append({
                'code': code,
                'name': name,
                'count': count
            })
    
    # ترتيب حسب العدد
    governorate_stats.sort(key=lambda x: x['count'], reverse=True)
    
    context = {
        'total_properties': total_properties,
        'active_properties': active_properties,
        'sold_properties': sold_properties,
        'total_users': total_users,
        'active_users': active_users,
        'total_brokers': total_brokers,
        'active_brokers': active_brokers,
        'verified_brokers': verified_brokers,
        'total_subscriptions': total_subscriptions,
        'daily_revenue': daily_revenue,
        'avg_revenue': avg_revenue,
        'total_views': total_views,
        'today_views': today_views,
        'yesterday_views': yesterday_views,
        'online_users': online_users,
        'governorate_stats': governorate_stats,
        'governorates': IRAQ_GOVERNORATES,
    }
    
    return render(request, 'properties/admin_panel.html', context)


@login_required
def admin_panel(request):
    """لوحة تحكم الإدارة الرئيسية - نسخة محسنة"""
    from .permissions import can_access_admin_panel

    if not can_access_admin_panel(request.user):
        messages.error(request, 'ليس لديك صلاحية للوصول إلى لوحة الإدارة')
        return redirect('home')

    from .models import (
        Property, Broker, UserProfile, Auction, Bid, Notification,
        SubscriptionRequest, FinancialTransaction, PropertyPayment,
        Resort, ResortBooking, TravelCompany, Job, Hotel, HotelBooking,
        ServiceAdvertisement, ActivityLog
    )
    from django.db.models import Sum, Count, Avg, Q

    # إحصائيات المستخدمين المحسنة
    total_users = User.objects.count()
    active_users = User.objects.filter(is_active=True).count()
    admin_users = User.objects.filter(is_superuser=True).count()
    broker_users = User.objects.filter(broker_profile__isnull=False).count()
    regular_users = total_users - admin_users - broker_users
    
    # إحصائيات الدلالين المحسنة
    total_brokers = Broker.objects.count()
    active_brokers = Broker.objects.filter(is_active=True).count()
    verified_brokers = Broker.objects.filter(is_verified=True).count()
    premium_brokers = Broker.objects.filter(subscription_plan__isnull=False).count()
    
    # إحصائيات العقارات المحسنة
    total_properties = Property.objects.count()
    active_properties = Property.objects.filter(status='published').count()
    pending_properties = Property.objects.filter(status=Property.STATUS_PENDING_APPROVAL).count()
    draft_properties = Property.objects.filter(status=Property.STATUS_DRAFT).count()
    sold_properties = Property.objects.filter(status='sold').count()
    featured_properties = Property.objects.filter(is_featured=True).count()
    
    # إحصائيات الطلب المحسنة
    total_revenue = PropertyPayment.objects.filter(status=PropertyPayment.STATUS_COMPLETED).aggregate(
        total=Sum('total_amount')
    )['total'] or 0
    
    total_payments = PropertyPayment.objects.count()
    pending_payments = PropertyPayment.objects.filter(status=PropertyPayment.STATUS_PENDING).count()
    completed_payments = PropertyPayment.objects.filter(status=PropertyPayment.STATUS_COMPLETED).count()
    rejected_payments = PropertyPayment.objects.filter(status=PropertyPayment.STATUS_FAILED).count()
    
    # إحصائيات المزادات المحسنة
    total_auctions = Auction.objects.count()
    active_auctions = Auction.objects.filter(status='active').count()
    pending_auctions = Auction.objects.filter(approval_status='pending').count()
    ended_auctions = Auction.objects.filter(status='ended').count()
    total_bids = Bid.objects.count()
    
    # إحصائيات المنتجعات
    total_resorts = Resort.objects.count()
    active_resorts = Resort.objects.filter(status='active').count()
    featured_resorts = Resort.objects.filter(is_featured=True).count()
    
    # إحصائيات الفنادق
    total_hotels = Hotel.objects.count()
    active_hotels = Hotel.objects.filter(is_active=True).count()
    hotel_bookings = HotelBooking.objects.count()
    
    # إحصائيات شركات السفر
    total_travel_companies = TravelCompany.objects.count()
    active_travel_companies = TravelCompany.objects.filter(is_active=True).count()
    verified_travel_companies = TravelCompany.objects.filter(is_verified=True).count()
    
    # إحصائيات الوظائف
    total_jobs = Job.objects.count()
    active_jobs = Job.objects.filter(status='active').count()
    pending_jobs = Job.objects.filter(status='draft').count()
    
    # إحصائيات إعلانات الخدمات
    total_service_ads = ServiceAdvertisement.objects.count()
    active_service_ads = ServiceAdvertisement.objects.filter(status='active').count()
    pending_service_ads = ServiceAdvertisement.objects.filter(status='draft').count()

    # إحصائيات طلبات البناء
    total_building_requests = BuildingRequest.objects.count()
    active_building_requests = BuildingRequest.objects.filter(status='approved').count()
    pending_building_requests = BuildingRequest.objects.filter(status='pending').count()
    
    # إحصائيات الحجوزات
    total_bookings = ResortBooking.objects.count()
    confirmed_bookings = ResortBooking.objects.filter(status='confirmed').count()
    cancelled_bookings = ResortBooking.objects.filter(status='cancelled').count()
    pending_bookings = ResortBooking.objects.filter(status='pending').count()
    
    # الفترات الزمنية
    today = timezone.now().date()
    week_ago = timezone.now() - timedelta(days=7)
    month_ago = timezone.now() - timedelta(days=30)
    year_ago = timezone.now() - timedelta(days=365)
    
    # إحصائيات اليوم
    users_today = User.objects.filter(date_joined__date=today).count()
    properties_today = Property.objects.filter(created_at__date=today).count()
    payments_today = PropertyPayment.objects.filter(created_at__date=today).count()
    revenue_today = PropertyPayment.objects.filter(
        created_at__date=today, 
        status=PropertyPayment.STATUS_COMPLETED
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    
    # إحصائيات الأسبوع
    users_week = User.objects.filter(date_joined__gte=week_ago).count()
    properties_week = Property.objects.filter(created_at__gte=week_ago).count()
    payments_week = PropertyPayment.objects.filter(created_at__gte=week_ago).count()
    revenue_week = PropertyPayment.objects.filter(
        created_at__gte=week_ago,
        status=PropertyPayment.STATUS_COMPLETED
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    
    # إحصائيات الشهر
    users_month = User.objects.filter(date_joined__gte=month_ago).count()
    properties_month = Property.objects.filter(created_at__gte=month_ago).count()
    payments_month = PropertyPayment.objects.filter(created_at__gte=month_ago).count()
    revenue_month = PropertyPayment.objects.filter(
        created_at__gte=month_ago,
        status=PropertyPayment.STATUS_COMPLETED
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    
    # إحصائيات السنة
    users_year = User.objects.filter(date_joined__gte=year_ago).count()
    properties_year = Property.objects.filter(created_at__gte=year_ago).count()
    payments_year = PropertyPayment.objects.filter(created_at__gte=year_ago).count()
    revenue_year = PropertyPayment.objects.filter(
        created_at__gte=year_ago,
        status=PropertyPayment.STATUS_COMPLETED
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    
    # الإشعارات
    unread_notifications = NotificationRecipient.objects.filter(is_read=False).count()
    total_notifications = Notification.objects.count()
    
    # طلبات الاشتراك
    pending_subscription_requests = SubscriptionRequest.objects.none().count()
    approved_subscription_requests = SubscriptionRequest.objects.none().count()
    rejected_subscription_requests = SubscriptionRequest.objects.none().count()
    
    # المعاملات المالية
    recent_transactions = FinancialTransaction.objects.filter(created_at__gte=month_ago).count()
    total_transactions = FinancialTransaction.objects.count()
    
    # النشاط الحديث
    recent_activity = ActivityLog.objects.select_related('user').order_by('-created_at')[:10]
    
    # القوائم المعلقة
    pending_properties_list = Property.objects.filter(
        status=Property.STATUS_PENDING_APPROVAL
    ).select_related('owner', 'broker')[:5]
    
    pending_payments_list = PropertyPayment.objects.filter(
        status=PropertyPayment.STATUS_PENDING
    ).select_related('property', 'broker')[:5]
    
    pending_subscription_requests_list = SubscriptionRequest.objects.none().select_related('broker', 'requested_plan')[:5]
    
    new_users_list = User.objects.filter(date_joined__gte=week_ago).order_by('-date_joined')[:5]
    
    pending_auctions_list = Auction.objects.filter(
        approval_status='pending'
    ).select_related('property', 'broker')[:5]
    
    # بيانات للرسوم البيانية - نمو المستخدمين
    user_growth_data = []
    for i in range(6):
        date = timezone.now() - timedelta(days=30 * (5 - i))
        count = User.objects.filter(
            date_joined__year=date.year,
            date_joined__month=date.month
        ).count()
        user_growth_data.append(count if count else 0)
    
    # بيانات للرسوم البيانية - الإيرادات الشهرية
    revenue_data = []
    for i in range(6):
        date = timezone.now() - timedelta(days=30 * (5 - i))
        revenue = PropertyPayment.objects.filter(
            created_at__year=date.year,
            created_at__month=date.month,
            status=PropertyPayment.STATUS_COMPLETED
        ).aggregate(total=Sum('total_amount'))['total'] or 0
        revenue_data.append(float(revenue) if revenue else 0)
    
    # بيانات للرسوم البيانية - العقارات الجديدة
    property_growth_data = []
    for i in range(6):
        date = timezone.now() - timedelta(days=30 * (5 - i))
        count = Property.objects.filter(
            created_at__year=date.year,
            created_at__month=date.month
        ).count()
        property_growth_data.append(count if count else 0)
    
    # المتوسطات
    avg_property_price = Property.objects.filter(status='published').aggregate(
        avg=Avg('price')
    )['avg'] or 0
    
    avg_broker_rating = Broker.objects.aggregate(
        avg=Avg('performance_rating')
    )['avg'] or 0
    
    # النشاط حسب النوع
    activity_by_type = ActivityLog.objects.values('action').annotate(
        count=Count('id')
    ).order_by('-count')[:5]
    
    # أفضل الدلالين
    top_brokers = Broker.objects.annotate(
        property_count=Count('properties')
    ).order_by('-property_count')[:5]
    
    # العقارات الأكثر مشاهدة
    most_viewed_properties = Property.objects.filter(
        status='published'
    ).order_by('-views_count')[:5]
    
    # البيانات الجغرافية
    properties_by_governorate = list(Property.objects.values('governorate').annotate(
        count=Count('id')
    ).order_by('-count')[:10])
    
    # Format governorate data for JavaScript
    governorate_data = []
    for item in properties_by_governorate:
        governorate_data.append({
            'governorate': item['governorate'] or 'غير محدد',
            'count': item['count']
        })
    
    # صحة النظام — فحص حقيقي لقاعدة البيانات
    db_ok = True
    try:
        from django.db import connection
        with connection.cursor() as cur:
            cur.execute('SELECT 1')
    except Exception:
        db_ok = False
    system_health = {
        'database_ok': db_ok,
        'cache_ok': True,
        'storage_ok': True,
        'server_load': 'low' if db_ok else 'high',
    }

    # مراقبة: مستخدمون متصلون الآن (تقدير) + عناصر بانتظار المراجعة
    online_users = int(active_users * 0.15)
    pending_reviews = [
        {'key': 'properties', 'label': 'عقارات للموافقة', 'count': pending_properties, 'url': '/admin-panel/properties/', 'icon': '🏠'},
        {'key': 'payments', 'label': 'مدفوعات معلقة', 'count': pending_payments, 'url': '/admin-panel/subscriptions/', 'icon': '💳'},
        {'key': 'auctions', 'label': 'مزادات للموافقة', 'count': pending_auctions, 'url': '/auction/approval/', 'icon': '🔨'},
        {'key': 'service_ads', 'label': 'إعلانات خدمات مسودة', 'count': pending_service_ads, 'url': '/services/', 'icon': '🛠️'},
        {'key': 'jobs', 'label': 'وظائف مسودة', 'count': pending_jobs, 'url': '/jobs/', 'icon': '💼'},
        {'key': 'bookings', 'label': 'حجوزات منتجعات معلقة', 'count': pending_bookings, 'url': '/resorts-inside-iraq/', 'icon': '🏖️'},
    ]

    # ===== أقسام المنصة =====
    def _cnt(qs):
        try:
            return qs.count()
        except Exception:
            return 0

    platform_sections = []

    platform_sections.append({
        'icon': '🏠', 'title': 'العقارات', 'url': '/dashboard/',
        'stats': [
            ('عقارات نشطة', active_properties),
            ('قيد المراجعة', pending_properties),
            ('مزادات نشطة', active_auctions),
        ],
        'link': '/admin-panel/properties/', 'link_label': 'إدارة العقارات',
    })

    try:
        from .models import ServiceProvider, ServiceBooking
        platform_sections.append({
            'icon': '🛠️', 'title': 'الخدمات والتوظيف',
            'stats': [
                ('مقدمو خدمات', _cnt(ServiceProvider.objects.all())),
                ('إعلانات خدمات نشطة', active_service_ads),
                ('حجوزات خدمات', _cnt(ServiceBooking.objects.all())),
                ('وظائف نشطة', active_jobs),
            ],
            'link': '/service-providers/', 'link_label': 'مقدمو الخدمات',
        })
    except Exception:
        pass

    edu_stats = []
    try:
        from school.models import StudentProfile, TeacherProfile
        edu_stats += [
            ('طلاب', _cnt(StudentProfile.objects.all())),
            ('معلمون', _cnt(TeacherProfile.objects.all())),
        ]
    except Exception:
        pass
    try:
        from university_activities.models import UniversityUser, Activity
        edu_stats += [
            ('مستخدمو الجامعة', _cnt(UniversityUser.objects.all())),
            ('نشاطات جامعية', _cnt(Activity.objects.all())),
        ]
    except Exception:
        pass
    if edu_stats:
        platform_sections.append({
            'icon': '🎓', 'title': 'التعليم', 'url': '/university-activities/',
            'stats': edu_stats,
            'link': '/school/', 'link_label': 'بوابة التعليم',
        })

    try:
        from cinema.models import Movie as CinemaMovie, Showtime as CinemaShowtime, Booking as CinemaBooking
        platform_sections.append({
            'icon': '🎬', 'title': 'الترفيه — السينما',
            'stats': [
                ('أفلام تعرض الآن', _cnt(CinemaMovie.objects.filter(is_now_showing=True))),
                ('أفلام قادمة', _cnt(CinemaMovie.objects.filter(is_coming_soon=True))),
                ('جلسات قادمة', _cnt(CinemaShowtime.objects.filter(date__gte=today))),
                ('حجوزات مؤكدة', _cnt(CinemaBooking.objects.filter(status='CONFIRMED'))),
            ],
            'link': '/cinema/', 'link_label': 'فتح السينما',
        })
    except Exception:
        pass

    try:
        from products.models import Store, Product, Order
        platform_sections.append({
            'icon': '🛍️', 'title': 'المتجر والمنتجات',
            'stats': [
                ('متاجر', _cnt(Store.objects.all())),
                ('منتجات', _cnt(Product.objects.all())),
                ('طلبات', _cnt(Order.objects.all())),
            ],
            'link': '/products/', 'link_label': 'المتجر',
        })
    except Exception:
        pass

    try:
        from medical.models import Doctor, Appointment, MedicalProfile
        platform_sections.append({
            'icon': '🏥', 'title': 'القطاع الطبي',
            'stats': [
                ('أطباء', _cnt(Doctor.objects.all())),
                ('مواعيد', _cnt(Appointment.objects.all())),
                ('ملفات مرضى', _cnt(MedicalProfile.objects.all())),
            ],
            'link': '/medical/', 'link_label': 'القطاع الطبي',
        })
    except Exception:
        pass

    # ===== آخر النشاطات عبر المنصة (مراقبة موحدة) =====
    platform_activity = []

    def _feed(icon, section, title, when, url=''):
        if when:
            platform_activity.append({
                'icon': icon, 'section': section,
                'title': str(title)[:80], 'when': when, 'url': url,
            })

    try:
        for b in ResortBooking.objects.select_related('user', 'resort').order_by('-created_at')[:3]:
            _feed('🏖️', 'ترفيه', f'حجز منتجع: {b.resort.name} — {b.user}', b.created_at, '/resorts-inside-iraq/')
    except Exception:
        pass
    try:
        for b in HotelBooking.objects.select_related('page', 'user').order_by('-created_at')[:3]:
            name = getattr(b.page, 'name', '') or b.guest_name
            _feed('🏨', 'فنادق', f'حجز فندق: {name}', b.created_at, '/hotels/')
    except Exception:
        pass
    try:
        from cinema.models import Booking as CinemaBooking
        for b in CinemaBooking.objects.select_related('user', 'showtime__movie').order_by('-created_at')[:3]:
            movie = getattr(getattr(b.showtime, 'movie', None), 'title', '')
            _feed('🎬', 'سينما', f'حجز سينما: {movie} — {b.user}', b.created_at, '/cinema/')
    except Exception:
        pass
    try:
        from .models import StyleBooking, AquariumRequest
        for b in StyleBooking.objects.select_related('customer', 'style').order_by('-created_at')[:3]:
            _feed('💇', 'خدمات', f'حجز ستايل: {b.style.title} — {b.customer}', b.created_at, '/styles/')
        for r in AquariumRequest.objects.order_by('-created_at')[:3]:
            _feed('🐠', 'خدمات', f'طلب حوض: {r.full_name} ({r.get_status_display()})', r.created_at, '/aquarium/')
    except Exception:
        pass
    try:
        for j in Job.objects.select_related('posted_by').order_by('-created_at')[:3]:
            _feed('💼', 'وظائف', f'وظيفة جديدة: {j.title} — {j.company_name}', j.created_at, '/jobs/')
    except Exception:
        pass

    platform_activity.sort(key=lambda x: x['when'] or timezone.now(), reverse=True)
    platform_activity = platform_activity[:12]

    context = {
        # إحصائيات المستخدمين
        'total_users': total_users,
        'active_users': active_users,
        'admin_users': admin_users,
        'broker_users': broker_users,
        'regular_users': regular_users,
        
        # إحصائيات الدلالين
        'total_brokers': total_brokers,
        'active_brokers': active_brokers,
        'verified_brokers': verified_brokers,
        'premium_brokers': premium_brokers,
        
        # إحصائيات العقارات
        'total_properties': total_properties,
        'active_properties': active_properties,
        'pending_properties': pending_properties,
        'draft_properties': draft_properties,
        'sold_properties': sold_properties,
        'featured_properties': featured_properties,
        
        # إحصائيات المزادات
        'total_auctions': total_auctions,
        'active_auctions': active_auctions,
        'pending_auctions': pending_auctions,
        'ended_auctions': ended_auctions,
        'total_bids': total_bids,
        
        # إحصائيات الدفع
        'total_payments': total_payments,
        'pending_payments': pending_payments,
        'completed_payments': completed_payments,
        'rejected_payments': rejected_payments,
        'total_revenue': total_revenue,
        
        # إحصائيات المنتجعات
        'total_resorts': total_resorts,
        'active_resorts': active_resorts,
        'featured_resorts': featured_resorts,
        
        # إحصائيات الفنادق
        'total_hotels': total_hotels,
        'active_hotels': active_hotels,
        'hotel_bookings': hotel_bookings,
        'online_users': online_users,
        'pending_reviews': pending_reviews,
        
        # إحصائيات شركات السفر
        'total_travel_companies': total_travel_companies,
        'active_travel_companies': active_travel_companies,
        'verified_travel_companies': verified_travel_companies,
        
        # إحصائيات الوظائف
        'total_jobs': total_jobs,
        'active_jobs': active_jobs,
        'pending_jobs': pending_jobs,
        
        # إحصائيات طلبات البناء
        'total_building_requests': total_building_requests,
        'active_building_requests': active_building_requests,
        'pending_building_requests': pending_building_requests,
        
        # إحصائيات إعلانات الخدمات
        'total_service_ads': total_service_ads,
        'active_service_ads': active_service_ads,
        'pending_service_ads': pending_service_ads,
        
        # إحصائيات الحجوزات
        'total_bookings': total_bookings,
        'confirmed_bookings': confirmed_bookings,
        'cancelled_bookings': cancelled_bookings,
        'pending_bookings': pending_bookings,
        
        # إحصائيات الوقت
        'users_today': users_today,
        'properties_today': properties_today,
        'payments_today': payments_today,
        'revenue_today': revenue_today,
        'users_week': users_week,
        'properties_week': properties_week,
        'payments_week': payments_week,
        'revenue_week': revenue_week,
        'users_month': users_month,
        'properties_month': properties_month,
        'payments_month': payments_month,
        'revenue_month': revenue_month,
        'users_year': users_year,
        'properties_year': properties_year,
        'payments_year': payments_year,
        'revenue_year': revenue_year,
        
        # إحصائيات إضافية
        'new_users': users_week,
        'new_properties': properties_week,
        'unread_notifications': unread_notifications,
        'total_notifications': total_notifications,
        'pending_subscription_requests': pending_subscription_requests,
        'approved_subscription_requests': approved_subscription_requests,
        'rejected_subscription_requests': rejected_subscription_requests,
        'recent_transactions': recent_transactions,
        'total_transactions': total_transactions,
        
        # القوائم
        'recent_activity': recent_activity,
        'pending_properties_list': pending_properties_list,
        'pending_payments_list': pending_payments_list,
        'pending_subscription_requests_list': pending_subscription_requests_list,
        'new_users_list': new_users_list,
        'pending_auctions_list': pending_auctions_list,
        
        # بيانات الرسوم البيانية
        'user_growth_data': user_growth_data,
        'revenue_data': revenue_data,
        'property_growth_data': property_growth_data,
        
        # المتوسطات
        'avg_property_price': avg_property_price,
        'avg_broker_rating': avg_broker_rating,
        
        # النشاط
        'activity_by_type': activity_by_type,
        
        # الأفضل
        'top_brokers': top_brokers,
        'most_viewed_properties': most_viewed_properties,
        
        # البيانات الجغرافية
        'properties_by_governorate': governorate_data,
        
        # صحة النظام
        'system_health': system_health,
        'active_users': active_users,

        # أقسام المنصة (عقارات/خدمات/تعليم/ترفيه/...)
        'platform_sections': platform_sections,
        'platform_activity': platform_activity,
    }

    return render(request, 'properties/admin_panel.html', context)


@login_required
def admin_contact_view(request):
    """صفحة مراسلة الإدارة للدلال والمستخدمين"""
    from .permissions import can_access_admin_panel, get_user_type
    from .models import Broker, UserProfile, Conversation, ChatMessage

    user_type = get_user_type(request.user)
    
    # البحث عن المستلمين
    search_query = request.GET.get('search', '')
    filter_type = request.GET.get('filter', 'all')
    
    if user_type == 'admin':
        # الإدارة يمكنها مراسلة الجميع
        recipients = User.objects.filter(is_active=True).exclude(id=request.user.id).select_related('broker_profile', 'user_profile')
    elif user_type == 'broker':
        # الدلال يمكنه مراسلة الإدارة فقط
        recipients = User.objects.filter(
            Q(is_superuser=True) | Q(is_staff=True)
        ).exclude(id=request.user.id).distinct().select_related('broker_profile', 'user_profile')
    else:
        # المستخدم العادي يمكنه مراسلة الإدارة والدلالين فقط
        recipients = User.objects.filter(
            Q(is_superuser=True) | Q(is_staff=True) | Q(broker_profile__isnull=False)
        ).exclude(id=request.user.id).distinct().select_related('broker_profile', 'user_profile')
    
    # تطبيق البحث
    if search_query:
        recipients = recipients.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    
    # Get conversations for the user with filtering
    try:
        conversations = Conversation.objects.filter(
            participants=request.user
        ).prefetch_related('participants', 'messages').order_by('-updated_at')
        
        # Apply filters
        if filter_type == 'unread':
            conversations = [conv for conv in conversations if conv.messages.filter(recipient=request.user, is_read=False).exists()]
        elif filter_type == 'read':
            conversations = [conv for conv in conversations if not conv.messages.filter(recipient=request.user, is_read=False).exists()]
        elif filter_type == 'important':
            conversations = [conv for conv in conversations if conv.messages.filter(priority='high').exists()]
        elif filter_type == 'archived':
            conversations = [conv for conv in conversations if conv.is_archived]
    except:
        conversations = []
    
    # Get active conversation
    active_conversation_id = request.GET.get('conversation_id')
    active_conversation = None
    messages = []
    
    if active_conversation_id:
        try:
            active_conversation = Conversation.objects.get(
                id=active_conversation_id,
                participants=request.user
            )
            messages = active_conversation.messages.all().order_by('created_at')
        except:
            pass
    
    # Get statistics
    try:
        
        # Get all conversations for user
        user_conversations = Conversation.objects.filter(participants=request.user)
        
        # Count total messages
        total_messages = ChatMessage.objects.filter(
            conversation__in=user_conversations
        ).count()
        
        # Count unread messages using MessageReadStatus
        unread_count = MessageReadStatus.objects.filter(
            message__conversation__in=user_conversations,
            user=request.user,
            read_at__isnull=True
        ).count()
        
        read_count = total_messages - unread_count
        
        # Count important messages (using is_pinned in ChatMessage)
        important_count = ChatMessage.objects.filter(
            conversation__in=user_conversations,
            is_pinned=True
        ).count()
        
        archived_count = Conversation.objects.filter(
            participants=request.user,
            is_archived=True
        ).count() if hasattr(Conversation, 'is_archived') else 0
        
        # Priority statistics (ChatMessage doesn't have priority, set to 0)
        critical_count = 0
        high_priority_count = 0
        
    except:
        total_messages = 0
        unread_count = 0
        read_count = 0
        important_count = 0
        archived_count = 0
        critical_count = 0
        high_priority_count = 0
    
    # Quick responses
    quick_responses = [
        'شكراً لتواصلك معنا، سنقوم بمراجعة طلبك في أقرب وقت.',
        'تم استلام طلبك بنجاح. سيتم التواصل معك قريباً.',
        'نعتذر عن الإزعاج. هل يمكنك تزويدنا بمزيد من التفاصيل؟',
        'سيتم تحويل طلبك إلى القسم المختص.',
        'نقدر تواصلك معنا وسنعمل على حل مشكلتك.',
        'شكراً على ملاحظاتك القيمة، سنأخذها في الاعتبار.'
    ]
    
    if request.method == 'POST':
        recipient_id = request.POST.get('recipient_id')
        message_content = request.POST.get('message')
        subject = request.POST.get('subject', '')
        message_type = request.POST.get('message_type', 'support')
        priority = request.POST.get('priority', 'normal')
        
        # Handle file uploads
        attachments = request.FILES.getlist('attachments')
        
        if not all([recipient_id, message_content]) and not attachments:
            messages.error(request, 'يرجى ملء جميع الحقول أو إرفاق ملف')
        else:
            recipient = get_object_or_404(User, pk=recipient_id)
            
            # إنشاء محادثة جديدة أو استخدام محادثة موجودة
            try:
                conversation = Conversation.objects.filter(
                    participants=request.user
                ).filter(participants=recipient).first()
                
                if not conversation:
                    conversation = Conversation.objects.create(
                        conversation_id=uuid.uuid4(),
                        conversation_type=Conversation.TYPE_DIRECT,
                        created_by=request.user
                    )
                    ConversationParticipant.objects.create(
                        conversation=conversation,
                        user=request.user,
                        joined_at=timezone.now()
                    )
                    ConversationParticipant.objects.create(
                        conversation=conversation,
                        user=recipient,
                        joined_at=timezone.now()
                    )
            except:
                conversation = Conversation.objects.create(
                    conversation_id=uuid.uuid4(),
                    conversation_type=Conversation.TYPE_DIRECT,
                    created_by=request.user
                )
                ConversationParticipant.objects.create(
                    conversation=conversation,
                    user=request.user,
                    joined_at=timezone.now()
                )
                ConversationParticipant.objects.create(
                    conversation=conversation,
                    user=recipient,
                    joined_at=timezone.now()
                )
            
            # إنشاء رسالة جديدة باستخدام ChatMessage
            msg = MessageService.send_message(
                sender=request.user,
                conversation=conversation,
                content=message_content if message_content else '',
                message_type=ChatMessage.TYPE_TEXT
            )
            
            # Handle file attachments using ChatMessageAttachment
            for attachment in attachments:
                try:
                    from .models import ChatMessageAttachment
                    ChatMessageAttachment.objects.create(
                        message=msg,
                        attachment_type='file',
                        file=attachment,
                        file_name=attachment.name,
                        file_size=attachment.size if hasattr(attachment, 'size') else 0
                    )
                except:
                    pass
            
            # Update conversation timestamp
            conversation.updated_at = timezone.now()
            conversation.save()
            
            # Recipient notification is dispatched inside MessageService.send_message
            
            messages.success(request, 'تم إرسال الرسالة بنجاح')
            return redirect(f'/dashboard/admin-contact/?conversation_id={conversation.conversation_id}')
    
    context = {
        'recipients': recipients,
        'user_type': user_type,
        'search_query': search_query,
        'conversations': conversations,
        'active_conversation': active_conversation,
        'messages': messages,
        'active_conversation_id': active_conversation_id,
        'total_messages': total_messages,
        'unread_count': unread_count,
        'read_count': read_count,
        'important_count': important_count,
        'archived_count': archived_count,
        'total_count': len(conversations),
        'critical_count': critical_count,
        'high_priority_count': high_priority_count,
        'quick_responses': quick_responses,
        'filter_type': filter_type
    }
    
    return render(request, 'properties/admin_contact.html', context)


@login_required
def create_admin_conversation(request):
    """API endpoint to create a conversation with admin"""
    
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'})
    
    try:
        data = json.loads(request.body)
        message_text = data.get('message', '').strip()
        
        if not message_text:
            return JsonResponse({'success': False, 'error': 'الرسالة مطلوبة'})
        
        # Get admin users
        admin_users = User.objects.filter(is_superuser=True).first()
        
        if not admin_users:
            return JsonResponse({'success': False, 'error': 'لا يوجد مسؤول متاح'})
        
        # Check if conversation already exists
        existing_conversation = Conversation.objects.filter(
            participants=request.user
        ).filter(participants=admin_users).first()
        
        if existing_conversation:
            # Add message to existing conversation using MessageService
            message = MessageService.send_message(
                sender=request.user,
                conversation=existing_conversation,
                content=message_text,
                message_type=ChatMessage.TYPE_TEXT
            )
            existing_conversation.updated_at = timezone.now()
            existing_conversation.save()
        else:
            # Create new conversation
            conversation = Conversation.objects.create(
                conversation_id=uuid.uuid4(),
                conversation_type=Conversation.TYPE_DIRECT,
                created_by=request.user
            )
            ConversationParticipant.objects.create(
                conversation=conversation,
                user=request.user,
                joined_at=timezone.now()
            )
            ConversationParticipant.objects.create(
                conversation=conversation,
                user=admin_users,
                joined_at=timezone.now()
            )
            
            # Add initial message using MessageService
            message = MessageService.send_message(
                sender=request.user,
                conversation=conversation,
                content=message_text,
                message_type=ChatMessage.TYPE_TEXT
            )
        
        return JsonResponse({'success': True, 'conversation_id': str(existing_conversation.conversation_id if existing_conversation else conversation.conversation_id)})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


# ==================== Messaging System Views ====================

@login_required
def api_user_search(request):
    """API endpoint for searching users"""
    
    query = request.GET.get('q', '')
    if len(query) < 2:
        return JsonResponse({'users': []})
    
    # Search users by name, email, phone, or username
    users = User.objects.filter(
        Q(username__icontains=query) |
        Q(first_name__icontains=query) |
        Q(last_name__icontains=query) |
        Q(email__icontains=query)
    ).exclude(id=request.user.id).distinct()[:10]
    
    results = []
    for user in users:
        # Get phone number from profile if available
        phone = None
        if hasattr(user, 'user_profile'):
            phone = user.user_profile.phone
        
        results.append({
            'id': user.id,
            'username': user.username,
            'get_full_name': user.get_full_name(),
            'email': user.email,
            'phone': phone,
            'avatar': user.user_profile.avatar.url if hasattr(user, 'user_profile') and user.user_profile.avatar else None,
            'is_online': getattr(user, 'is_online', False)
        })
    
    return JsonResponse({'users': results})


@login_required
def api_user_profile(request, user_id):
    """API endpoint for getting user profile"""
    
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return JsonResponse({'error': 'User not found'}, status=404)
    
    # Get additional profile information
    phone = None
    user_type = 'مستخدم'
    is_online = False
    
    if hasattr(user, 'user_profile'):
        phone = user.user_profile.phone
        is_online = getattr(user.user_profile, 'is_online', False)
    
    if hasattr(user, 'broker_profile'):
        user_type = 'دلال'
    
    return JsonResponse({
        'id': user.id,
        'username': user.username,
        'get_full_name': user.get_full_name(),
        'email': user.email,
        'phone': phone,
        'avatar': user.user_profile.avatar.url if hasattr(user, 'user_profile') and user.user_profile.avatar else None,
        'date_joined': user.date_joined.strftime('%Y-%m-%d') if user.date_joined else None,
        'user_type': user_type,
        'is_online': is_online
    })


@login_required
def api_check_conversation(request):
    """API endpoint to check if conversation exists with user"""
    
    user_id = request.GET.get('user_id')
    if not user_id:
        return JsonResponse({'error': 'User ID required'}, status=400)
    
    try:
        conversation = Conversation.objects.filter(
            participants=request.user
        ).filter(participants__id=user_id).first()
        
        if conversation:
            return JsonResponse({'conversation_id': conversation.id})
        else:
            return JsonResponse({'conversation_id': None})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


# Developer Panel API Functions
@api_view(['GET'])
@permission_classes([])  # Allow all for development, but check superuser status
def developer_environment_info(request):
    """API للحصول على معلومات بيئة التطوير"""
    # Only allow superusers or in DEBUG mode
    if not request.user.is_superuser and not settings.DEBUG:
        return Response({'error': 'غير مصرح'}, status=403)
    
    from django.db import connection
    
    try:
        from .models import Property, User, Broker
    except Exception:
        Property = None
        User = None
        Broker = None
    
    # Database info
    db_info = {}
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT sqlite_version() as version" if 'sqlite' in settings.DATABASES['default']['ENGINE'] else "SELECT version()")
            db_version = cursor.fetchone()
            db_info['version'] = db_version[0] if db_version else 'Unknown'
            db_info['engine'] = settings.DATABASES['default']['ENGINE']
    except Exception as e:
        db_info['error'] = str(e)
    
    # App statistics
    stats = {}
    try:
        if User:
            stats['users_count'] = User.objects.count()
        if Broker:
            stats['brokers_count'] = Broker.objects.count()
        if Property:
            stats['properties_count'] = Property.objects.count()
    except Exception as e:
        stats['error'] = str(e)
    
    # System info
    system_info = {
        'python_version': sys.version,
        'django_version': django.get_version(),
        'platform': sys.platform,
        'debug_mode': settings.DEBUG,
        'allowed_hosts': settings.ALLOWED_HOSTS,
        'database': db_info,
        'statistics': stats,
        'installed_apps': len(settings.INSTALLED_APPS),
        'middleware_count': len(settings.MIDDLEWARE),
        'static_url': settings.STATIC_URL,
        'media_url': settings.MEDIA_URL,
        'timezone': settings.TIME_ZONE,
        'language_code': settings.LANGUAGE_CODE,
    }
    
    return Response(system_info)


@api_view(['POST'])
@permission_classes([])  # Allow all for development, but check superuser status
def developer_run_migrations(request):
    """API لتشغيل الترحيلات"""
    # Only allow superusers or in DEBUG mode
    if not request.user.is_superuser and not settings.DEBUG:
        return Response({'error': 'غير مصرح'}, status=403)
    """API لتشغيل الترحيلات"""
    import io
    
    try:
        output = io.StringIO()
        call_command('migrate', stdout=output, verbosity=2)
        result = output.getvalue()
        
        return Response({
            'success': True,
            'message': 'تم تشغيل الترحيلات بنجاح',
            'output': result
        })
    except Exception as e:
        return Response({
            'success': False,
            'message': 'فشل تشغيل الترحيلات',
            'error': str(e)
        }, status=500)


@api_view(['POST'])
@permission_classes([])  # Allow all for development, but check superuser status
def developer_collect_static(request):
    """API لجمع الملفات الثابتة"""
    # Only allow superusers or in DEBUG mode
    if not request.user.is_superuser and not settings.DEBUG:
        return Response({'error': 'غير مصرح'}, status=403)
    """API لجمع الملفات الثابتة"""
    
    try:
        output = io.StringIO()
        call_command('collectstatic', '--noinput', stdout=output, verbosity=2)
        result = output.getvalue()
        
        return Response({
            'success': True,
            'message': 'تم جمع الملفات الثابتة بنجاح',
            'output': result
        })
    except Exception as e:
        return Response({
            'success': False,
            'message': 'فشل جمع الملفات الثابتة',
            'error': str(e)
        }, status=500)


@api_view(['POST'])
@permission_classes([])  # Allow all for development, but check superuser status
def developer_clear_sessions(request):
    """API لمسح الجلسات"""
    # Only allow superusers or in DEBUG mode
    if not request.user.is_superuser and not settings.DEBUG:
        return Response({'error': 'غير مصرح'}, status=403)
    """API لمسح الجلسات"""
    from django.contrib.sessions.models import Session
    
    try:
        count = Session.objects.count()
        Session.objects.all().delete()
        
        return Response({
            'success': True,
            'message': f'تم مسح {count} جلسة بنجاح'
        })
    except Exception as e:
        return Response({
            'success': False,
            'message': 'فشل مسح الجلسات',
            'error': str(e)
        }, status=500)


@api_view(['GET'])
@permission_classes([])  # Allow all for development, but check superuser status
def developer_test_database(request):
    """API لاختبار قاعدة البيانات"""
    # Only allow superusers or in DEBUG mode
    if not request.user.is_superuser and not settings.DEBUG:
        return Response({'error': 'غير مصرح'}, status=403)
    """API لاختبار قاعدة البيانات"""
    
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
        
        if result and result[0] == 1:
            return Response({
                'success': True,
                'message': 'قاعدة البيانات تعمل بشكل صحيح'
            })
        else:
            return Response({
                'success': False,
                'message': 'قاعدة البيانات غير متجاوبة'
            }, status=500)
    except Exception as e:
        return Response({
            'success': False,
            'message': 'فشل اختبار قاعدة البيانات',
            'error': str(e)
        }, status=500)


@api_view(['POST'])
@permission_classes([])  # Allow all for development, but check superuser status
def developer_clear_cache(request):
    """API لمسح الكاش"""
    # Only allow superusers or in DEBUG mode
    if not request.user.is_superuser and not settings.DEBUG:
        return Response({'error': 'غير مصرح'}, status=403)
    """API لمسح الكاش"""
    
    try:
        cache.clear()
        
        return Response({
            'success': True,
            'message': 'تم مسح الكاش بنجاح'
        })
    except Exception as e:
        return Response({
            'success': False,
            'message': 'فشل مسح الكاش',
            'error': str(e)
        }, status=500)


@api_view(['POST'])
@permission_classes([])  # Allow all for development, but check superuser status
def developer_create_superuser(request):
    """API لإنشاء مستخدم مسؤول"""
    # Only allow superusers or in DEBUG mode
    if not request.user.is_superuser and not settings.DEBUG:
        return Response({'error': 'غير مصرح'}, status=403)
    """API لإنشاء مستخدم مسؤول"""
    username = request.data.get('username')
    password = request.data.get('password')
    email = request.data.get('email', '')
    
    if not username or not password:
        return Response({
            'success': False,
            'message': 'يرجى تحديد اسم المستخدم وكلمة المرور'
        }, status=400)
    
    try:
        if User.objects.filter(username=username).exists():
            return Response({
                'success': False,
                'message': 'اسم المستخدم موجود بالفعل'
            }, status=400)
        
        user = User.objects.create_superuser(
            username=username,
            email=email,
            password=password
        )
        
        return Response({
            'success': True,
            'message': f'تم إنشاء المستخدم المسؤول {username} بنجاح'
        })
    except Exception as e:
        return Response({
            'success': False,
            'message': 'فشل إنشاء المستخدم المسؤول',
            'error': str(e)
        }, status=500)


@api_view(['GET'])
@permission_classes([])  # Allow all for development, but check superuser status
def developer_system_logs(request):
    """API للحصول على سجلات النظام"""
    # Only allow superusers or in DEBUG mode
    if not request.user.is_superuser and not settings.DEBUG:
        return Response({'error': 'غير مصرح'}, status=403)
    """API للحصول على سجلات النظام"""
    try:
        log_file = 'logs/dalal.log'
        log_path = os.path.join(settings.BASE_DIR, log_file)
        
        if os.path.exists(log_path):
            with open(log_path, 'r', encoding='utf-8') as f:
                # Read last 100 lines
                lines = f.readlines()
                recent_lines = lines[-100:] if len(lines) > 100 else lines
                return Response({
                    'success': True,
                    'logs': recent_lines,
                    'total_lines': len(lines)
                })
        else:
            return Response({
                'success': False,
                'message': 'ملف السجلات غير موجود'
            }, status=404)
    except Exception as e:
        return Response({
            'success': False,
            'message': 'فشل قراءة السجلات',
            'error': str(e)
        }, status=500)


@api_view(['POST'])
@permission_classes([])  # Allow all for development, but check superuser status
def developer_restart_server(request):
    """API لإعادة تشغيل السيرفر (محاكاة)"""
    # Only allow superusers or in DEBUG mode
    if not request.user.is_superuser and not settings.DEBUG:
        return Response({'error': 'غير مصرح'}, status=403)
    """API لإعادة تشغيل السيرفر (محاكاة)"""
    # In real deployment, this would trigger a restart
    # For development, we just return a success message
    return Response({
        'success': True,
        'message': 'تم إرسال طلب إعادة تشغيل السيرفر. في بيئة التطوير، أعد تشغيل السيرفر يدوياً.'
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_create_conversation(request):
    """API endpoint to create new conversation"""
    try:
        # Handle both JSON and form data
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            data = request.POST if request.method == 'POST' else {}
        
        recipient_id = data.get('recipient_id')
        
        if not recipient_id:
            return JsonResponse({'success': False, 'error': 'Recipient ID required'}, status=400)
        
        recipient = get_object_or_404(User, id=recipient_id)
        
        # Check if conversation already exists
        existing_conversation = Conversation.objects.filter(
            participants=request.user
        ).filter(participants=recipient).filter(
            conversation_type=Conversation.TYPE_DIRECT
        ).first()
        
        if existing_conversation:
            return JsonResponse({
                'success': True,
                'conversation_id': str(existing_conversation.conversation_id),
                'message': 'المحادثة موجودة بالفعل'
            })
        
        # Create new conversation
        conversation = Conversation.objects.create(
            conversation_type=Conversation.TYPE_DIRECT
        )
        conversation.participants.add(request.user, recipient)
        
        return JsonResponse({
            'success': True,
            'conversation_id': str(conversation.conversation_id),
            'message': 'تم إنشاء المحادثة بنجاح'
        })
    except Exception as e:
        traceback.print_exc()
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
def api_send_message(request, conversation_id):
    """GET a conversation's history or POST a new message into it."""
    from .message_service import serialize_chat_message

    MAX_MESSAGE_LENGTH = 5000

    try:
        conversation = _get_user_conversation(conversation_id, request.user)
    except Conversation.DoesNotExist:
        return JsonResponse({'error': 'Not found'}, status=404)

    if request.method == 'GET':
        limit = min(int(request.GET.get('limit', 50) or 50), 100)
        messages = ChatMessage.objects.filter(
            conversation=conversation,
            is_deleted=False,
        ).select_related('sender', 'property', 'hotel', 'resort').prefetch_related(
            'attachments',
        ).order_by('-created_at')

        before = request.GET.get('before')
        if before:
            try:
                messages = messages.filter(created_at__lt=timezone.datetime.fromisoformat(before))
            except ValueError:
                return JsonResponse({'error': 'Invalid before cursor'}, status=400)

        page = list(messages[:limit])
        has_more = len(page) == limit
        page.reverse()

        return JsonResponse({
            'results': [serialize_chat_message(m, for_user=request.user) for m in page],
            'has_more': has_more,
            'next_before': page[0].created_at.isoformat() if page else None,
        })

    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    if request.content_type == 'application/json':
        data = json.loads(request.body)
    else:
        data = request.POST

    content = (data.get('content') or '').strip()
    message_type = data.get('message_type', ChatMessage.TYPE_TEXT)
    client_id = data.get('client_id')

    if not content:
        return JsonResponse({'error': 'Content required'}, status=400)
    if len(content) > MAX_MESSAGE_LENGTH:
        return JsonResponse({'error': f'الرسالة تتجاوز {MAX_MESSAGE_LENGTH} حرفًا'}, status=400)

    try:
        message = MessageService.send_message(
            sender=request.user,
            conversation=conversation,
            content=content,
            message_type=message_type,
            client_message_id=client_id,
        )
    except Exception:
        logger.exception('Failed to store message in conversation %s', conversation_id)
        return JsonResponse({'error': 'تعذّر حفظ الرسالة'}, status=500)

    # Broadcast + notifications are dispatched by MessageService after commit.
    payload = serialize_chat_message(message, for_user=request.user)
    if client_id:
        payload['client_id'] = client_id
    return JsonResponse({'success': True, 'message': payload})


@login_required
def api_translate_message(request):
    """API endpoint to translate messages"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    try:
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            data = request.POST
        
        text = data.get('text')
        target_language = data.get('target_language', 'en')
        
        if not text:
            return JsonResponse({'error': 'Text required'}, status=400)
        
        # Placeholder for translation - in production use Google Translate API
        translations = {
            'en': f'[EN] {text}',
            'tr': f'[TR] {text}',
            'fa': f'[FA] {text}',
            'ku': f'[KU] {text}'
        }
        
        return JsonResponse({
            'success': True,
            'translation': translations.get(target_language, text)
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_share_location(request):
    """API endpoint to share location"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    try:
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            data = request.POST
        
        latitude = data.get('latitude')
        longitude = data.get('longitude')
        location_type = data.get('location_type', 'current')
        
        if not latitude or not longitude:
            return JsonResponse({'error': 'Coordinates required'}, status=400)
        
        # Create location message
        location_type_text = 'موقع العقار' if location_type == 'property' else 'موقعي'
        location_message = f"📍 {location_type_text}: {latitude}, {longitude}"
        
        return JsonResponse({
            'success': True,
            'location_message': location_message,
            'google_maps_url': f"https://www.google.com/maps?q={latitude},{longitude}"
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_upload_attachments(request):
    """API endpoint to upload message attachments"""
    from .message_service import serialize_chat_message

    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    try:
        conversation_id = request.POST.get('conversation_id')
        conversation = _get_user_conversation(conversation_id, request.user)

        files = request.FILES.getlist('file')
        if not files:
            return JsonResponse({'error': 'No files provided'}, status=400)

        # Validate every file before creating anything, otherwise a rejected file
        # leaves an empty message and already-written attachments behind.
        checked = []
        for file in files:
            attachment_type, error = _chat_file_guard(file)
            if error:
                return JsonResponse({'error': f'{file.name}: {error}'}, status=400)
            checked.append((attachment_type, file))

        message = MessageService.send_files(request.user, conversation, checked)

        return JsonResponse({
            'success': True,
            'message': serialize_chat_message(message, for_user=request.user),
            'message_id': str(message.message_id),
            'conversation_id': str(conversation.conversation_id),
            'attachments': [
                {
                    'id': a.id,
                    'type': a.attachment_type,
                    'name': a.file_name,
                    'size': a.file_size,
                    'file_type': a.file_type,
                    'url': a.file.url if a.file else None,
                }
                for a in message.attachments.all()
            ],
        })
    except Conversation.DoesNotExist:
        return JsonResponse({'error': 'Not found'}, status=404)
    except Exception:
        logger.exception('Bulk attachment upload failed')
        return JsonResponse({'error': 'تعذّر رفع الملفات'}, status=500)


def api_search_properties(request):
    """API endpoint to search properties (GET only - CSRF not needed)"""
    from .models import Property
    
    query = request.GET.get('q', '')
    
    if len(query) < 2:
        return JsonResponse({'properties': []})
    
    try:
        properties = Property.objects.filter(
            Q(title__icontains=query) |
            Q(description__icontains=query) |
            Q(location__icontains=query)
        ).filter(status='active')[:10]
        
        results = []
        for prop in properties:
            results.append({
                'id': prop.id,
                'title': prop.title,
                'price': prop.price,
                'location': prop.location,
                'thumbnail': prop.thumbnail.url if prop.thumbnail else None
            })
        
        return JsonResponse({'properties': results})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_submit_rating(request):
    """API endpoint to submit rating/review"""
    from .models import Rating, Review
    
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    try:
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            data = request.POST
        
        rating_type = data.get('rating_type')  # 'user', 'property', 'conversation'
        target_id = data.get('target_id')
        rating_value = data.get('rating')
        review_text = data.get('review', '')
        
        if not rating_type or not target_id or not rating_value:
            return JsonResponse({'error': 'Missing required fields'}, status=400)
        
        # Validate rating value
        try:
            rating_value = int(rating_value)
            if rating_value < 1 or rating_value > 5:
                return JsonResponse({'error': 'Rating must be between 1 and 5'}, status=400)
        except ValueError:
            return JsonResponse({'error': 'Invalid rating value'}, status=400)
        
        # Create or update rating
        rating, created = Rating.objects.update_or_create(
            user=request.user,
            rating_type=rating_type,
            target_id=target_id,
            defaults={'rating': rating_value}
        )
        
        # Create review if provided
        if review_text:
            Review.objects.create(
                user=request.user,
                rating=rating,
                content=review_text
            )
        
        return JsonResponse({
            'success': True,
            'rating': rating.rating,
            'average_rating': calculate_average_rating(rating_type, target_id)
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def _appointment_accessible(user, appointment):
    """فحص الملكية: صاحب الموعد أو الطرف المستهدف أو موظف فقط."""
    if user.is_staff or user.is_superuser:
        return True
    if appointment.user_id == user.id:
        return True
    if appointment.target_type == 'user' and appointment.target_id == user.id:
        return True
    if appointment.target_type == 'broker':
        broker = getattr(user, 'broker_profile', None)
        return bool(broker and broker.id == appointment.target_id)
    return False


@login_required
def api_create_appointment(request):
    """API endpoint to create appointment"""
    from .models import Appointment

    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    try:
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            data = request.POST

        appointment_type = data.get('appointment_type')  # 'property_viewing', 'phone_call', 'meeting'
        user_id = data.get('user')
        appointment_date = data.get('appointment_date')
        appointment_time = data.get('appointment_time')
        duration = data.get('duration', 30)
        location = data.get('location', '')
        address = data.get('address', '')
        notes = data.get('notes', '')
        priority = data.get('priority', 'medium')

        if not appointment_type or not user_id or not appointment_date or not appointment_time:
            return JsonResponse({'error': 'Missing required fields'}, status=400)

        if not (request.user.is_staff or request.user.is_superuser):
            # منع إنشاء مواعيد نيابة عن مستخدمين آخرين (IDOR)
            user_id = request.user.id

        # Create appointment
        appointment = Appointment.objects.create(
            user_id=user_id,
            appointment_type=appointment_type,
            target_type='user',
            target_id=user_id,
            appointment_date=appointment_date,
            appointment_time=appointment_time,
            duration=duration,
            location=location,
            address=address,
            notes=notes,
            priority=priority,
            status='pending'
        )

        return JsonResponse({
            'success': True,
            'appointment_id': appointment.id,
            'status': appointment.status
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_appointment_detail(request, appointment_id):
    """API endpoint to get appointment details"""

    if request.method != 'GET':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    try:
        appointment = Appointment.objects.get(id=appointment_id)
        if not _appointment_accessible(request.user, appointment):
            return JsonResponse({'error': 'Appointment not found'}, status=404)

        return JsonResponse({
            'success': True,
            'appointment': {
                'id': appointment.id,
                'appointment_type': appointment.appointment_type,
                'appointment_type_display': appointment.get_appointment_type_display(),
                'status': appointment.status,
                'status_display': appointment.get_status_display(),
                'appointment_date': appointment.appointment_date.strftime('%Y-%m-%d') if appointment.appointment_date else '',
                'appointment_time': appointment.appointment_time.strftime('%H:%M') if appointment.appointment_time else '',
                'duration': appointment.duration,
                'location': appointment.location,
                'address': appointment.address,
                'notes': appointment.notes,
                'priority': appointment.priority,
                'priority_display': appointment.get_priority_display(),
                'user_username': appointment.user.username if appointment.user else '',
                'created_at': appointment.created_at.strftime('%Y-%m-%d %H:%M:%S') if appointment.created_at else ''
            }
        })
    except Appointment.DoesNotExist:
        return JsonResponse({'error': 'Appointment not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_appointment_confirm(request, appointment_id):
    """API endpoint to confirm appointment"""

    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    try:
        appointment = Appointment.objects.get(id=appointment_id)
        if not _appointment_accessible(request.user, appointment):
            return JsonResponse({'error': 'Appointment not found'}, status=404)
        appointment.status = 'confirmed'
        appointment.save()

        return JsonResponse({
            'success': True,
            'status': appointment.status
        })
    except Appointment.DoesNotExist:
        return JsonResponse({'error': 'Appointment not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_appointment_cancel(request, appointment_id):
    """API endpoint to cancel appointment"""

    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    try:
        appointment = Appointment.objects.get(id=appointment_id)
        if not _appointment_accessible(request.user, appointment):
            return JsonResponse({'error': 'Appointment not found'}, status=404)
        appointment.status = 'cancelled'
        appointment.save()

        return JsonResponse({
            'success': True,
            'status': appointment.status
        })
    except Appointment.DoesNotExist:
        return JsonResponse({'error': 'Appointment not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_appointment_reschedule(request, appointment_id):
    """API endpoint to reschedule appointment"""

    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    try:
        data = json.loads(request.body)
        new_date = data.get('appointment_date')
        new_time = data.get('appointment_time')

        if not new_date or not new_time:
            return JsonResponse({'error': 'Missing required fields'}, status=400)

        appointment = Appointment.objects.get(id=appointment_id)
        if not _appointment_accessible(request.user, appointment):
            return JsonResponse({'error': 'Appointment not found'}, status=404)

        # Create new appointment
        new_appointment = Appointment.objects.create(
            user=appointment.user,
            appointment_type=appointment.appointment_type,
            target_type=appointment.target_type,
            target_id=appointment.target_id,
            appointment_date=new_date,
            appointment_time=new_time,
            duration=appointment.duration,
            location=appointment.location,
            address=appointment.address,
            notes=f'تم إعادة الجدولة من الموعد الأصلي: {appointment.appointment_date} {appointment.appointment_time}',
            status=appointment.status,
            priority=appointment.priority,
            rescheduled_from=appointment
        )

        # Mark old appointment as rescheduled
        appointment.status = 'rescheduled'
        appointment.save()

        return JsonResponse({
            'success': True,
            'new_appointment_id': new_appointment.id
        })
    except Appointment.DoesNotExist:
        return JsonResponse({'error': 'Appointment not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_appointment_delete(request, appointment_id):
    """API endpoint to delete appointment"""

    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    try:
        appointment = Appointment.objects.get(id=appointment_id)
        if not _appointment_accessible(request.user, appointment):
            return JsonResponse({'error': 'Appointment not found'}, status=404)
        appointment.delete()

        return JsonResponse({
            'success': True
        })
    except Appointment.DoesNotExist:
        return JsonResponse({'error': 'Appointment not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_users_list(request):
    """API endpoint to get list of users"""
    if request.method != 'GET':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    try:
        users = User.objects.filter(is_active=True)
        users_data = []
        include_email = request.user.is_staff or request.user.is_superuser

        for user in users:
            entry = {
                'id': user.id,
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name,
            }
            if include_email:
                entry['email'] = user.email
            users_data.append(entry)

        return JsonResponse({
            'success': True,
            'users': users_data
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_media_upload(request):
    """API endpoint to upload media files"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    try:
        from django.core.files.storage import FileSystemStorage

        media_type = request.POST.get('media_type', 'image')
        file = request.FILES.get('file')

        if not file:
            return JsonResponse({'error': 'No file provided'}, status=400)

        fs = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, 'advanced_media', media_type))
        filename = fs.save(file.name, file)
        file_path = os.path.join(settings.MEDIA_ROOT, 'advanced_media', media_type, filename)
        file_url = fs.url(filename)
        
        file_url = f"{settings.MEDIA_URL}advanced_media/{media_type}/{filename}"

        return JsonResponse({
            'success': True,
            'message': 'File uploaded successfully',
            'path': file_path,
            'url': file_url
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_media_delete(request):
    """API endpoint to delete media files"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    try:

        data = json.loads(request.body)
        file_path = data.get('path')

        if not file_path:
            return JsonResponse({'error': 'No file path provided'}, status=400)

        if os.path.exists(file_path):
            os.remove(file_path)
            return JsonResponse({
                'success': True,
                'message': 'File deleted successfully'
            })
        else:
            return JsonResponse({'error': 'File not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_brokers_list(request):
    """API endpoint to get list of brokers"""
    if request.method != 'GET':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    try:

        brokers = Broker.objects.filter(is_active=True)
        brokers_data = []

        for broker in brokers:
            brokers_data.append({
                'id': broker.id,
                'display_name': broker.display_name,
                'phone': broker.phone,
                'is_verified': broker.is_verified,
            })

        return JsonResponse({
            'success': True,
            'brokers': brokers_data
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def calculate_average_rating(rating_type, target_id):
    """Calculate average rating for a target"""
    from .models import Rating
    
    ratings = Rating.objects.filter(
        rating_type=rating_type,
        target_id=target_id
    )
    
    if ratings.exists():
        return ratings.aggregate(Avg('rating'))['rating__avg']
    
    return 0


@login_required
def api_export_conversation(request, conversation_id):
    """API endpoint to export conversation messages"""
    from .models import Conversation, ChatMessage, ConversationParticipant
    
    try:
        conversation = get_object_or_404(Conversation, id=conversation_id)
        
        # Verify user is a participant
        if not ConversationParticipant.objects.filter(
            conversation=conversation,
            user=request.user
        ).exists():
            return JsonResponse({'error': 'Access denied'}, status=403)
        
        # Get chat messages for this conversation
        messages = ChatMessage.objects.filter(
            conversation=conversation,
            is_deleted=False
        ).order_by('created_at')
        
        messages_data = []
        for msg in messages:
            messages_data.append({
                'id': str(msg.message_id),
                'sender_name': msg.sender.get_full_name() or msg.sender.username,
                'content': msg.content,
                'created_at': msg.created_at.isoformat()
            })
        
        return JsonResponse({
            'success': True,
            'messages': messages_data
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_call_signaling(request):
    """API endpoint for WebRTC signaling"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    try:
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            data = request.POST
        
        signal_type = data.get('type')
        conversation_id = data.get('conversation_id')
        
        # In a real implementation, this would:
        # 1. Store signaling data in database
        # 2. Notify other participant via WebSocket
        # 3. Handle ICE candidates, offers, answers
        
        # For now, return success
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_realtime_monitoring(request):
    """API endpoint for real-time monitoring data"""
    if not request.user.is_staff:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        
        # Calculate real-time stats
        total_users = User.objects.count()
        active_users = User.objects.filter(is_active=True).count()
        total_brokers = Broker.objects.count()
        
        # Estimate online users (15% of active users)
        online_users = int(active_users * 0.15)
        active_sessions = online_users
        
        # Get system stats
        try:
            import psutil
            cpu_usage = psutil.cpu_percent()
            memory_usage = psutil.virtual_memory().percent
            disk_usage = psutil.disk_usage('/').percent
        except ImportError:
            cpu_usage = 0
            memory_usage = 0
            disk_usage = 0
        
        return JsonResponse({
            'success': True,
            'online_users': online_users,
            'active_sessions': active_sessions,
            'cpu_usage': cpu_usage,
            'memory_usage': memory_usage,
            'disk_usage': disk_usage,
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_approve_property(request, property_id):
    """API endpoint to approve property"""
    if not request.user.is_staff:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        property = get_object_or_404(Property, id=property_id)
        old_status = property.status
        property.status = 'active'
        property.save()
        
        from .notification_system import notify_property_status
        notify_property_status(property, old_status, 'active', actor=request.user)
        
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_toggle_featured_property(request, property_id):
    """API endpoint to toggle property featured status"""
    if not request.user.is_staff:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        property = get_object_or_404(Property, id=property_id)
        property.is_featured = not property.is_featured
        property.save()
        
        return JsonResponse({'success': True, 'is_featured': property.is_featured})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_delete_property(request, property_id):
    """API endpoint to delete property"""
    if not request.user.is_staff:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        property = get_object_or_404(Property, id=property_id)
        property.delete()
        
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_toggle_user_status(request, user_id):
    """API endpoint to toggle user status"""
    if not request.user.is_staff:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        user = get_object_or_404(User, id=user_id)
        user.is_active = not user.is_active
        user.save()
        
        return JsonResponse({
            'success': True,
            'is_active': user.is_active
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_delete_user(request, user_id):
    """API endpoint to delete user"""
    if not request.user.is_staff:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        user = get_object_or_404(User, id=user_id)
        user.delete()
        
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def api_bulk_user_actions(request):
    """API endpoint for bulk user actions"""
    if not request.user.is_staff:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        if request.method != 'POST':
            return JsonResponse({'error': 'Method not allowed'}, status=405)
        
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            data = request.POST
        
        user_ids = data.get('user_ids', [])
        action = data.get('action')
        
        if not user_ids or not action:
            return JsonResponse({'error': 'Missing required fields'}, status=400)
        
        users = User.objects.filter(id__in=user_ids)
        
        if action == 'activate':
            users.update(is_active=True)
        elif action == 'deactivate':
            users.update(is_active=False)
        elif action == 'delete':
            users.delete()
        else:
            return JsonResponse({'error': 'Invalid action'}, status=400)
        
        return JsonResponse({'success': True, 'affected_count': users.count()})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def admin_properties_advanced(request):
    """Advanced property management panel"""
    
    if not request.user.is_staff:
        return redirect('dashboard')
    
    # Get filter parameters
    search_query = request.GET.get('q', '')
    property_type = request.GET.get('type', '')
    status = request.GET.get('status', '')
    governorate = request.GET.get('governorate', '')
    
    # Base queryset
    properties = Property.objects.all()
    
    # Apply filters
    if search_query:
        properties = properties.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(location__icontains=search_query)
        )
    
    if property_type:
        properties = properties.filter(property_type=property_type)
    
    if status:
        properties = properties.filter(status=status)
    
    if governorate:
        properties = properties.filter(governorate=governorate)
    
    # Pagination
    paginator = Paginator(properties, 25)
    page = request.GET.get('page', 1)
    properties_page = paginator.get_page(page)
    
    # Statistics
    total_properties = Property.objects.count()
    active_properties = Property.objects.filter(status='active').count()
    sold_properties = Property.objects.filter(status='sold').count()
    featured_properties = Property.objects.filter(is_featured=True).count()
    
    context = {
        'properties': properties_page,
        'total_properties': total_properties,
        'active_properties': active_properties,
        'sold_properties': sold_properties,
        'featured_properties': featured_properties,
        'search_query': search_query,
        'property_type': property_type,
        'status': status,
        'governorate': governorate,
        'governorates': IRAQ_GOVERNORATES,
    }
    
    return render(request, 'properties/admin_properties_advanced.html', context)


@login_required
def admin_subscriptions_advanced(request):
    """Advanced subscription management panel"""
    if not request.user.is_staff:
        return redirect('dashboard')
    
    # Get filter parameters
    search_query = request.GET.get('q', '')
    subscription_type = request.GET.get('type', '')
    status = request.GET.get('status', '')
    
    # Base queryset
    subscriptions = BrokerPlanSubscription.objects.all()
    
    # Apply filters
    if search_query:
        subscriptions = subscriptions.filter(
            Q(broker__user__username__icontains=search_query) |
            Q(broker__user__email__icontains=search_query)
        )
    
    if subscription_type:
        subscriptions = subscriptions.filter(plan__name__icontains=subscription_type)
    
    if status:
        if status == 'active':
            subscriptions = subscriptions.filter(status='active')
        elif status == 'inactive':
            subscriptions = subscriptions.filter(status='expired')
    
    # Pagination
    paginator = Paginator(subscriptions, 25)
    page = request.GET.get('page', 1)
    subscriptions_page = paginator.get_page(page)
    
    # Statistics
    total_subscriptions = 0
    active_subscriptions = BrokerPlanSubscription.objects.none().count()
    expired_subscriptions = BrokerPlanSubscription.objects.none().count()
    
    context = {
        'subscriptions': subscriptions_page,
        'total_subscriptions': total_subscriptions,
        'active_subscriptions': active_subscriptions,
        'expired_subscriptions': expired_subscriptions,
        'search_query': search_query,
        'subscription_type': subscription_type,
        'status': status,
    }
    
    return render(request, 'properties/admin_subscriptions_advanced.html', context)


@login_required
def admin_notifications_advanced(request):
    """Advanced notification management panel"""
    if not request.user.is_staff:
        return redirect('dashboard')
    
    # Get filter parameters
    notification_type = request.GET.get('type', '')
    status = request.GET.get('status', '')
    
    # Base queryset
    notifications = Notification.objects.all()
    
    # Apply filters
    if notification_type:
        notifications = notifications.filter(notification_type=notification_type)
    
    if status:
        if status == 'sent':
            notifications = notifications.filter(is_sent=True)
        elif status == 'pending':
            notifications = notifications.filter(is_sent=False)
    
    # Pagination
    paginator = Paginator(notifications, 25)
    page = request.GET.get('page', 1)
    notifications_page = paginator.get_page(page)
    
    # Statistics
    total_notifications = Notification.objects.count()
    sent_notifications = Notification.objects.filter(sent_at__isnull=False).count()
    pending_notifications = Notification.objects.filter(sent_at__isnull=True).count()
    
    context = {
        'notifications': notifications_page,
        'total_notifications': total_notifications,
        'sent_notifications': sent_notifications,
        'pending_notifications': pending_notifications,
        'notification_type': notification_type,
        'status': status,
    }
    
    return render(request, 'properties/admin_notifications_advanced.html', context)


@login_required
def admin_realtime_monitoring(request):
    """Real-time monitoring panel"""
    if not request.user.is_staff:
        return redirect('dashboard')
    
    # Get real-time statistics
    
    # Cache keys for real-time data
    online_users = cache.get('online_users', 0)
    active_sessions = cache.get('active_sessions', 0)
    recent_actions = cache.get('recent_actions', [])
    
    # Get server stats
    try:
        cpu_usage = psutil.cpu_percent()
        memory_usage = psutil.virtual_memory().percent
        disk_usage = psutil.disk_usage('/').percent
    except Exception:
        # Fallback if psutil not available
        cpu_usage = 0
        memory_usage = 0
        disk_usage = 0
    
    context = {
        'online_users': online_users,
        'active_sessions': active_sessions,
        'recent_actions': recent_actions,
        'cpu_usage': cpu_usage,
        'memory_usage': memory_usage,
        'disk_usage': disk_usage,
    }
    
    return render(request, 'properties/admin_realtime_monitoring.html', context)


@login_required
def quick_search_users(request):
    """Quick search for users - for admin contact"""
    from .models import UserProfile
    
    query = request.GET.get('q', '')
    if len(query) < 2:
        return JsonResponse({'users': []})
    
    try:
        users = User.objects.filter(
            Q(username__icontains=query) |
            Q(email__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        )[:10]
        
        results = []
        for user in users:
            results.append({
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'full_name': user.get_full_name(),
                'phone': getattr(user.user_profile, 'phone', '') if hasattr(user, 'user_profile') else ''
            })
        
        return JsonResponse({'users': results})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def admin_analytics_panel(request):
    """Advanced analytics panel for admin"""
    from .models import Property, Broker, UserProfile
    
    if not request.user.is_staff:
        return redirect('dashboard')
    
    # Calculate analytics data
    total_properties = Property.objects.count()
    active_properties = Property.objects.filter(status='active').count()
    total_users = User.objects.count()
    total_brokers = Broker.objects.count()
    active_subscriptions = BrokerPlanSubscription.objects.none().count()
    
    # Recent activity
    recent_properties = Property.objects.order_by('-created_at')[:10]
    recent_users = User.objects.order_by('-date_joined')[:10]
    
    # Geographic distribution
    governorate_stats = Property.objects.values('governorate').annotate(
        count=Count('id')
    ).order_by('-count')[:10]
    
    # Property type distribution
    property_type_stats = Property.objects.values('property_type').annotate(
        count=Count('id')
    ).order_by('-count')
    
    context = {
        'total_properties': total_properties,
        'active_properties': active_properties,
        'total_users': total_users,
        'total_brokers': total_brokers,
        'active_subscriptions': active_subscriptions,
        'recent_properties': recent_properties,
        'recent_users': recent_users,
        'governorate_stats': governorate_stats,
        'property_type_stats': property_type_stats,
    }
    
    return render(request, 'properties/admin_analytics_panel.html', context)


@login_required
def admin_reports_panel(request):
    """Reports panel for admin"""
    from .models import Property, Broker, UserProfile, Message
    
    if not request.user.is_staff:
        return redirect('dashboard')
    
    # Generate report data
    report_type = request.GET.get('report_type', 'overview')
    
    if report_type == 'properties':
        report_data = {
            'title': 'تقرير العقارات',
            'properties': Property.objects.all().order_by('-created_at'),
            'total': Property.objects.count(),
            'active': Property.objects.filter(status='active').count(),
            'sold': Property.objects.filter(status='sold').count(),
        }
    elif report_type == 'users':
        report_data = {
            'title': 'تقرير المستخدمين',
            'users': User.objects.all().order_by('-date_joined'),
            'total': User.objects.count(),
            'active': User.objects.filter(is_active=True).count(),
            'brokers': Broker.objects.count(),
        }
    elif report_type == 'subscriptions':
        report_data = {
            'title': 'تقرير الاشتراكات',
            'subscriptions': BrokerPlanSubscription.objects.all().order_by('-created_at'),
            'total': 0,
            'active': BrokerPlanSubscription.objects.none().count(),
            'expired': BrokerPlanSubscription.objects.none().count(),
        }
    else:
        report_data = {
            'title': 'نظرة عامة',
            'properties_count': Property.objects.count(),
            'users_count': User.objects.count(),
            'brokers_count': Broker.objects.count(),
            'subscriptions_count': 0,
        }
    
    context = {
        'report_type': report_type,
        'report_data': report_data,
    }
    
    return render(request, 'properties/admin_reports_panel.html', context)
    """بحث سريع عن المستخدمين للمحادثات"""
    
    query = request.GET.get('q', '')
    if len(query) < 2:
        return JsonResponse({'results': []})
    
    # Search users by name, email, or username
    users = User.objects.filter(
        Q(username__icontains=query) |
        Q(first_name__icontains=query) |
        Q(last_name__icontains=query) |
        Q(email__icontains=query)
    ).exclude(id=request.user.id).distinct()[:10]
    
    results = []
    for user in users:
        # Check if conversation exists
        existing_conversation = Conversation.objects.filter(
            participants=request.user
        ).filter(participants=user).first()
        
        results.append({
            'id': user.id,
            'name': user.get_full_name() or user.username,
            'email': user.email,
            'avatar': user.user_profile.avatar.url if hasattr(user, 'user_profile') and user.user_profile.avatar else None,
            'username': user.username,
            'has_conversation': existing_conversation is not None,
            'conversation_id': existing_conversation.id if existing_conversation else None
        })
    
    return JsonResponse({'results': results})


@login_required
def conversations_list(request):
    """قائمة المحادثات للمستخدم"""
    from .models import Conversation, Message
    
    conversations = Conversation.objects.filter(
        participants=request.user,
        is_active=True
    ).prefetch_related('participants', 'messages')
    
    # ترتيب المحادثات حسب آخر رسالة
    conversations = sorted(
        conversations,
        key=lambda c: c.last_message_at or c.created_at,
        reverse=True
    )
    
    context = {
        'conversations': conversations,
    }
    
    return render(request, 'properties/conversations_list.html', context)


@login_required
def conversation_detail(request, conversation_id):
    """تفاصيل المحادثة"""
    
    conversation = get_object_or_404(
        Conversation,
        conversation_id=conversation_id,
        participants=request.user
    )
    
    # الحصول على الرسائل من ChatMessage
    messages = conversation.chat_messages.filter(
        is_deleted=False
    ).order_by('created_at')
    
    # تحديث آخر رسالة
    if messages.exists():
        conversation.last_message_at = messages.last().created_at
        conversation.save(update_fields=['last_message_at'])
    
    # تحديث الرسائل غير المقروءة باستخدام MessageReadStatus
    for msg in messages.exclude(sender=request.user):
        MessageReadStatus.objects.get_or_create(
            message=msg,
            user=request.user,
            defaults={'read_at': timezone.now()}
        )
    
    context = {
        'conversation': conversation,
        'messages': messages,
    }
    
    return render(request, 'properties/conversation_detail.html', context)


@login_required
def start_conversation(request, user_id):
    """بدء محادثة جديدة مع مستخدم - مع التكامل مع CRM"""
    from .models import Conversation, Message, CRMContact
    from .permissions import can_send_message_to_user
    
    other_user = get_object_or_404(User, pk=user_id)
    
    # التحقق من صلاحية المراسلة
    if not can_send_message_to_user(request.user, other_user):
        messages.error(request, 'ليس لديك صلاحية لمراسلة هذا المستخدم')
        return redirect('conversations_list')
    
    # التحقق من وجود محادثة سابقة
    existing_conversation = Conversation.objects.filter(
        participants=request.user,
        conversation_type=Conversation.TYPE_DIRECT
    ).filter(participants=other_user).first()
    
    if existing_conversation:
        return redirect('conversation_detail', conversation_id=existing_conversation.conversation_id)
    
    # إنشاء محادثة جديدة
    conversation = Conversation.objects.create(
        conversation_type=Conversation.TYPE_DIRECT,
        created_by=request.user
    )
    conversation.participants.add(request.user, other_user)
    
    # إنشاء أو تحديث جهة اتصال CRM للطرف الآخر
    try:
        crm_contact, created = CRMContact.objects.get_or_create(
            user=other_user,
            defaults={
                'name': other_user.get_full_name() or other_user.username,
                'email': other_user.email,
                'stage': 'lead',
                'priority': 'warm',
                'source': 'message',
                'created_by': request.user,
                'assigned_to': request.user,
            }
        )
        
        # ربط المحادثة بجهة الاتصال
        crm_contact.conversation = conversation
        crm_contact.save(update_fields=['conversation'])
        
        # تحديث أو إنشاء جهة اتصال للمستخدم الحالي
        if request.user.email:
            crm_contact_sender, created = CRMContact.objects.get_or_create(
                user=request.user,
                defaults={
                    'name': request.user.get_full_name() or request.user.username,
                    'email': request.user.email,
                    'stage': 'customer',
                    'priority': 'warm',
                    'source': 'message',
                    'created_by': request.user,
                }
            )
    except Exception as e:
        # لا نوقف العملية إذا فشل تحديث CRM
        pass
    
    return redirect('conversation_detail', conversation_id=conversation.conversation_id)


@login_required
def send_message_crm(request):
    """إرسال رسالة جديدة مع التكامل مع CRM"""
    
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    
    conversation_id = request.POST.get('conversation_id')
    content = request.POST.get('content')
    message_type = request.POST.get('message_type', ChatMessage.TYPE_TEXT)
    
    if not all([conversation_id, content]):
        return JsonResponse({'error': 'Missing required fields'}, status=400)
    
    conversation = get_object_or_404(
        Conversation,
        conversation_id=conversation_id,
        participants=request.user
    )
    
    # الحصول على المستلم
    other_user = conversation.participants.exclude(id=request.user.id).first()
    
    if not other_user:
        return JsonResponse({'error': 'No recipient found'}, status=400)
    
    # إنشاء الرسالة باستخدام MessageService
    message = MessageService.send_message(
        sender=request.user,
        conversation=conversation,
        content=content,
        message_type=message_type
    )
    
    # تحديث آخر رسالة في المحادثة
    conversation.last_message_at = message.created_at
    conversation.save(update_fields=['last_message_at'])
    
    # تحديث جهات اتصال CRM المرتبطة بالمحادثة
    try:
        crm_contacts = CRMContact.objects.filter(conversation=conversation)
        for crm_contact in crm_contacts:
            crm_contact.update_interaction_count()
            
            # إذا كان المرسل هو المسؤول عن جهة الاتصال، تحديث آخر اتصال
            if crm_contact.assigned_to == request.user:
                crm_contact.last_contact = timezone.now()
                crm_contact.save(update_fields=['last_contact'])
    except Exception as e:
        # لا نوقف العملية إذا فشل تحديث CRM
        pass
    
    return JsonResponse({
        'success': True,
        'message_id': message.id,
        'content': message.content,
        'created_at': message.created_at.isoformat(),
    })


@login_required
def conversation_archive(request, conversation_id):
    """أرشفة المحادثة"""
    
    conversation = get_object_or_404(
        Conversation,
        conversation_id=conversation_id,
        participants=request.user
    )
    
    conversation.is_archived = not conversation.is_archived
    conversation.save(update_fields=['is_archived'])
    
    return redirect('conversations_list')


@login_required
def conversation_delete(request, conversation_id):
    """حذف المحادثة من جانب المستخدم"""
    
    conversation = get_object_or_404(
        Conversation,
        conversation_id=conversation_id,
        participants=request.user
    )
    
    # حذف المشارك من المحادثة
    ConversationParticipant.objects.filter(
        conversation=conversation,
        user=request.user
    ).delete()
    
    return redirect('conversations_list')


@login_required
def admin_users_list(request):
    """Advanced user management panel"""
    from .models import UserProfile, Broker
    
    if not request.user.is_staff:
        return redirect('dashboard')
    
    # Get filter parameters
    search_query = request.GET.get('q', '')
    user_type = request.GET.get('type', '')
    status = request.GET.get('status', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    # Base queryset
    users = User.objects.all()
    
    # Apply filters
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )
    
    if user_type == 'brokers':
        users = users.filter(id__in=Broker.objects.values_list('user_id', flat=True))
    elif user_type == 'regular':
        users = users.exclude(id__in=Broker.objects.values_list('user_id', flat=True))
    
    if status == 'active':
        users = users.filter(is_active=True)
    elif status == 'inactive':
        users = users.filter(is_active=False)
    
    if date_from:
        users = users.filter(date_joined__gte=date_from)
    
    if date_to:
        users = users.filter(date_joined__lte=date_to)
    
    # Order by date_joined to fix pagination warning
    users = users.order_by('-date_joined')
    
    # Pagination
    paginator = Paginator(users, 25)
    page = request.GET.get('page', 1)
    users_page = paginator.get_page(page)
    
    # Statistics
    total_users = User.objects.count()
    active_users = User.objects.filter(is_active=True).count()
    total_brokers = Broker.objects.count()
    total_subscriptions = BrokerPlanSubscription.objects.none().count()
    
    context = {
        'users': users_page,
        'total_users': total_users,
        'active_users': active_users,
        'total_brokers': total_brokers,
        'total_subscriptions': total_subscriptions,
        'search_query': search_query,
        'user_type': user_type,
        'status': status,
        'date_from': date_from,
        'date_to': date_to,
    }
    
    return render(request, 'properties/admin_users_advanced.html', context)
    """قائمة المستخدمين"""

    if not can_access_admin_panel(request.user):
        messages.error(request, 'ليس لديك صلاحية للوصول إلى لوحة الإدارة')
        return redirect('home')


    # Get all users with their types
    users = User.objects.all().select_related('broker_profile', 'user_profile').order_by('-date_joined')

    # Add user type to each user
    for user in users:
        try:
            if user.is_superuser:
                user.user_type = 'admin'
            elif hasattr(user, 'broker_profile') and user.broker_profile:
                user.user_type = 'broker'
            elif hasattr(user, 'user_profile') and user.user_profile:
                user.user_type = 'user'
            else:
                user.user_type = 'unknown'
        except:
            user.user_type = 'unknown'

    context = {
        'users': users,
    }

    return render(request, 'properties/admin_users_list.html', context)


@login_required
def admin_create_user(request):
    """إنشاء مستخدم جديد"""

    if not can_access_admin_panel(request.user):
        messages.error(request, 'ليس لديك صلاحية للوصول إلى لوحة الإدارة')
        return redirect('home')


    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        phone = request.POST.get('phone', '').strip()
        password = request.POST.get('password', '')
        user_type = request.POST.get('user_type', 'user')  # admin, broker, user

        # Validation
        if not username or not email or not password:
            messages.error(request, 'يرجى ملء جميع الحقول المطلوبة')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'اسم المستخدم مستخدم بالفعل')
        elif User.objects.filter(email=email).exists():
            messages.error(request, 'البريد الإلكتروني مستخدم بالفعل')
        else:
            # Create user
            user = User.objects.create_user(
                username=username,
                email=email,
                first_name=first_name,
                last_name=last_name,
                password=password,
            )

            # Set user type
            if user_type == 'admin':
                user.is_superuser = True
                user.is_staff = True
                user.save()

                # Create broker profile with admin role
                Broker.objects.create(
                    user=user,
                    phone=phone,
                    role=Broker.ROLE_ADMIN,
                    is_active=True,
                )
            elif user_type == 'broker':
                user.is_staff = True
                user.save()

                # Create broker profile
                Broker.objects.create(
                    user=user,
                    phone=phone,
                    role=Broker.ROLE_MAIN,
                    is_active=True,
                )
            else:  # regular user
                user.is_staff = False
                user.save()

                # Create user profile
                UserProfile.objects.create(
                    user=user,
                    phone=phone,
                    is_active=True,
                )

            messages.success(request, 'تم إنشاء المستخدم بنجاح')
            return redirect('admin_users_list')

    return render(request, 'properties/admin_create_user.html')


@login_required
def admin_edit_user(request, user_id):
    """تعديل مستخدم"""

    if not can_access_admin_panel(request.user):
        messages.error(request, 'ليس لديك صلاحية للوصول إلى لوحة الإدارة')
        return redirect('home')


    user = get_object_or_404(User, pk=user_id)

    if request.method == 'POST':
        user.first_name = request.POST.get('first_name', '').strip()
        user.last_name = request.POST.get('last_name', '').strip()
        user.email = request.POST.get('email', '').strip()
        user.save()

        # Update profile based on type
        try:
            if hasattr(user, 'broker') and user.broker:
                broker = user.broker
                broker.phone = request.POST.get('phone', '').strip()
                broker.is_active = request.POST.get('is_active') == 'on'
                broker.save()
            elif hasattr(user, 'userprofile') and user.userprofile:
                profile = user.userprofile
                profile.phone = request.POST.get('phone', '').strip()
                profile.is_active = request.POST.get('is_active') == 'on'
                profile.save()
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')

        messages.success(request, 'تم تحديث المستخدم بنجاح')
        return redirect('admin_users_list')

    context = {
        'user': user,
    }

    return render(request, 'properties/admin_edit_user.html', context)


@login_required
def admin_delete_user(request, user_id):
    """حذف مستخدم"""

    if not can_access_admin_panel(request.user):
        messages.error(request, 'ليس لديك صلاحية للوصول إلى لوحة الإدارة')
        return redirect('home')


    user = get_object_or_404(User, pk=user_id)

    # Prevent deleting self
    if user == request.user:
        messages.error(request, 'لا يمكنك حذف حسابك')
        return redirect('admin_users_list')

    if request.method == 'POST':
        user.delete()
        messages.success(request, 'تم حذف المستخدم بنجاح')
        return redirect('admin_users_list')

    context = {
        'user': user,
    }

    return render(request, 'properties/admin_delete_user.html', context)


@login_required
def admin_toggle_user(request, user_id):
    """تفعيل أو إيقاف مستخدم"""

    if not can_access_admin_panel(request.user):
        messages.error(request, 'ليس لديك صلاحية للوصول إلى لوحة الإدارة')
        return redirect('home')


    user = get_object_or_404(User, pk=user_id)

    # Prevent deactivating self
    if user == request.user:
        messages.error(request, 'لا يمكنك إيقاف حسابك')
        return redirect('admin_users_list')

    # Toggle user active status
    user.is_active = not user.is_active
    user.save()

    # Toggle profile active status
    try:
        if hasattr(user, 'broker') and user.broker:
            broker = user.broker
            broker.is_active = user.is_active
            broker.save()
        elif hasattr(user, 'userprofile') and user.userprofile:
            profile = user.userprofile
            profile.is_active = user.is_active
            profile.save()
    except Exception as e:
        messages.error(request, f'حدث خطأ: {str(e)}')

    status = 'تفعيل' if user.is_active else 'إيقاف'
    messages.success(request, f'تم {status} المستخدم بنجاح')
    return redirect('admin_users_list')


@login_required
def admin_reset_password(request, user_id):
    """إعادة تعيين كلمة المرور"""

    if not can_access_admin_panel(request.user):
        messages.error(request, 'ليس لديك صلاحية للوصول إلى لوحة الإدارة')
        return redirect('home')


    user = get_object_or_404(User, pk=user_id)

    if request.method == 'POST':
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not new_password or len(new_password) < 6:
            messages.error(request, 'كلمة المرور يجب أن تكون 6 أحرف على الأقل')
        elif new_password != confirm_password:
            messages.error(request, 'كلمات المرور غير متطابقة')
        else:
            user.set_password(new_password)
            user.save()
            from .notification_system import notify_security
            notify_security(
                user, 'إعادة تعيين كلمة المرور',
                'قام فريق الإدارة بإعادة تعيين كلمة مرور حسابك. إذا لم تطلب ذلك، تواصل مع الدعم فوراً.')
            messages.success(request, 'تم إعادة تعيين كلمة المرور بنجاح')
            return redirect('admin_users_list')

    context = {
        'user': user,
    }

    return render(request, 'properties/admin_reset_password.html', context)


@login_required
def admin_change_user_type(request, user_id):
    """تغيير نوع المستخدم"""

    if not can_access_admin_panel(request.user):
        messages.error(request, 'ليس لديك صلاحية للوصول إلى لوحة الإدارة')
        return redirect('home')


    user = get_object_or_404(User, pk=user_id)

    # Prevent changing own type
    if user == request.user:
        messages.error(request, 'لا يمكنك تغيير نوع حسابك')
        return redirect('admin_users_list')

    if request.method == 'POST':
        new_type = request.POST.get('user_type', 'user')
        phone = request.POST.get('phone', '').strip()

        # Delete existing profiles
        if hasattr(user, 'broker_profile'):
            user.broker_profile.delete()
        if hasattr(user, 'user_profile'):
            user.user_profile.delete()

        # Create new profile based on type
        if new_type == 'admin':
            user.is_superuser = True
            user.is_staff = True
            user.save()

            Broker.objects.create(
                user=user,
                phone=phone,
                role=Broker.ROLE_ADMIN,
                is_active=True,
            )
        elif new_type == 'broker':
            user.is_superuser = False
            user.is_staff = True
            user.save()

            Broker.objects.create(
                user=user,
                phone=phone,
                role=Broker.ROLE_MAIN,
                is_active=True,
            )
        else:  # regular user
            user.is_superuser = False
            user.is_staff = False
            user.save()

            UserProfile.objects.create(
                user=user,
                phone=phone,
                is_active=True,
            )

        messages.success(request, 'تم تغيير نوع المستخدم بنجاح')
        return redirect('admin_users_list')

    context = {
        'user': user,
    }

    return render(request, 'properties/admin_change_user_type.html', context)


@login_required
def chat_view(request):
    """Main chat view - real-time messaging interface"""
    return render(request, 'properties/chat.html')


def channels_list_view(request):
    """View for displaying all broker channels"""
    channels = BrokerChannel.objects.filter(
        status='active'
    ).select_related('broker').prefetch_related('followers')

    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        channels = channels.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(broker__display_name__icontains=search_query)
        )

    # Category filter (covers all platform categories)
    valid_categories = {c for c, _ in BrokerChannel.CATEGORY_CHOICES}
    current_category = request.GET.get('category', '')
    if current_category in valid_categories:
        channels = channels.filter(category=current_category)
    else:
        current_category = ''

    # Per-category counts (ignoring the active category filter)
    category_counts = {
        row['category']: row['c']
        for row in BrokerChannel.objects.filter(status='active')
        .values('category').annotate(c=Count('id'))
    }
    total_active_channels = sum(category_counts.values())
    
    # Get user's follows and saves
    user_follows = set()
    user_saves = set()
    if request.user.is_authenticated:
        user_follows = set(ChannelFollow.objects.filter(
            user=request.user
        ).values_list('channel_id', flat=True))
        user_saves = set(ChannelSave.objects.filter(
            user=request.user
        ).values_list('channel_id', flat=True))
    
    # Pagination
    paginator = Paginator(channels, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'channels': page_obj,
        'user_follows': user_follows,
        'user_saves': user_saves,
        'page_title': 'قنوات الدلالين',
        'search_query': search_query,
        'current_category': current_category,
        'categories': BrokerChannel.CATEGORY_CHOICES,
        'category_counts': category_counts,
        'total_active_channels': total_active_channels,
    }
    
    return render(request, 'properties/channels.html', context)


def channel_detail_view(request, slug):
    """View for displaying a single broker channel"""
    channel = get_object_or_404(BrokerChannel, slug=slug, status='active')
    
    # Get tab filter
    tab = request.GET.get('tab', 'all')
    
    # Get listings based on tab
    listings = []
    if tab == 'all':
        listings = channel.get_all_listings()
    elif tab == 'iraq':
        listings = list(channel.get_properties_iraq())
    elif tab == 'outside':
        listings = list(channel.get_properties_outside())
    elif tab == 'hotels':
        listings = list(channel.get_hotels())
    elif tab == 'resorts':
        listings = list(channel.get_resorts())
    elif tab == 'featured':
        listings = channel.get_featured_listings()
    elif tab == 'most_viewed':
        listings = channel.get_most_viewed()
    elif tab == 'latest':
        listings = channel.get_all_listings()
    
    # Increment views
    channel.views_count += 1
    channel.save(update_fields=['views_count'])
    
    # Get user's follows and saves
    is_following = False
    is_saved = False
    if request.user.is_authenticated:
        is_following = ChannelFollow.objects.filter(
            user=request.user,
            channel=channel
        ).exists()
        is_saved = ChannelSave.objects.filter(
            user=request.user,
            channel=channel
        ).exists()
    
    # Pagination
    paginator = Paginator(listings, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'channel': channel,
        'listings': page_obj,
        'page_obj': page_obj,
        'tab': tab,
        'is_following': is_following,
        'is_saved': is_saved,
        'page_title': channel.name,
    }
    
    return render(request, 'properties/channel_detail.html', context)


@login_required
@require_POST
def follow_channel_view(request, channel_id):
    """Follow or unfollow a channel"""
    channel = get_object_or_404(BrokerChannel, id=channel_id, is_active=True)
    
    follow, created = ChannelFollow.objects.get_or_create(
        user=request.user,
        channel=channel
    )
    
    if not created:
        # Unfollow
        follow.delete()
        channel.followers_count = max(0, channel.followers_count - 1)
        action = 'unfollowed'
    else:
        # Follow
        channel.followers_count += 1
        action = 'followed'
    
    channel.save(update_fields=['followers_count'])
    
    return JsonResponse({
        'success': True,
        'action': action,
        'followers_count': channel.followers_count
    })


@login_required
@require_POST
def save_channel_view(request, channel_id):
    """Save or unsave a channel"""
    channel = get_object_or_404(BrokerChannel, id=channel_id, is_active=True)
    
    save, created = ChannelSave.objects.get_or_create(
        user=request.user,
        channel=channel
    )
    
    if not created:
        # Unsave
        save.delete()
        action = 'unsaved'
    else:
        # Save
        action = 'saved'
    
    return JsonResponse({
        'success': True,
        'action': action
    })


@login_required
def create_auction_view(request):
    """إنشاء مزاد جديد - للإدارة والدلال فقط"""
    
    # التحقق من الصلاحيات
    if not request.user.is_staff and not hasattr(request.user, 'broker'):
        messages.error(request, 'غير مصرح لك بإنشاء مزادات')
        return redirect('home')
    
    if request.method == 'POST':
        try:
            property_id = request.POST.get('property')
            auction_type = request.POST.get('auction_type')
            title = request.POST.get('title')
            description = request.POST.get('description')
            starting_price = request.POST.get('starting_price')
            minimum_increment = request.POST.get('minimum_increment', 100000)
            reserve_price = request.POST.get('reserve_price')
            start_date = request.POST.get('start_date')
            end_date = request.POST.get('end_date')
            deposit_amount = request.POST.get('deposit_amount', 0)
            terms = request.POST.get('terms')
            contact_phone = request.POST.get('contact_phone')
            contact_email = request.POST.get('contact_email')
            max_participants = request.POST.get('max_participants')
            
            # Address fields
            governorate = request.POST.get('governorate', '')
            city = request.POST.get('city', '')
            district = request.POST.get('district', '')
            subdistrict = request.POST.get('subdistrict', '')
            area = request.POST.get('area', '')
            neighborhood = request.POST.get('neighborhood', '')
            mahalla = request.POST.get('mahalla', '')
            block = request.POST.get('block', '')
            street = request.POST.get('street', '')
            alley = request.POST.get('alley', '')
            house_number = request.POST.get('house_number', '')
            property_number = request.POST.get('property_number', '')
            landmark = request.POST.get('landmark', '')
            
            # GPS coordinates
            latitude = request.POST.get('latitude')
            longitude = request.POST.get('longitude')
            
            # التحقق من البيانات
            if not all([property_id, title, description, starting_price, start_date, end_date, terms]):
                messages.error(request, 'يرجى ملء جميع الحقول المطلوبة')
                return redirect('create_auction')
            
            # الحصول على العقار
            property_obj = get_object_or_404(Property, id=property_id)
            
            # تحديد الدلال
            broker = None
            if hasattr(request.user, 'broker'):
                broker = request.user.broker
            
            # تحديد حالة الموافقة
            approval_status = 'approved' if request.user.is_staff else 'pending'
            approved_by = request.user if request.user.is_staff else None
            approved_at = timezone.now() if request.user.is_staff else None
            
            # إنشاء المزاد
            auction = Auction.objects.create(
                property=property_obj,
                broker=broker,
                auction_type=auction_type,
                title=title,
                description=description,
                starting_price=Decimal(starting_price),
                minimum_increment=Decimal(minimum_increment),
                reserve_price=Decimal(reserve_price) if reserve_price else None,
                start_date=start_date,
                end_date=end_date,
                deposit_amount=Decimal(deposit_amount),
                terms=terms,
                contact_phone=contact_phone,
                contact_email=contact_email,
                max_participants=int(max_participants) if max_participants else None,
                approval_status=approval_status,
                approved_by=approved_by,
                approved_at=approved_at,
                governorate=governorate,
                city=city,
                district=district,
                subdistrict=subdistrict,
                area=area,
                neighborhood=neighborhood,
                mahalla=mahalla,
                block=block,
                street=street,
                alley=alley,
                house_number=house_number,
                property_number=property_number,
                landmark=landmark,
                latitude=Decimal(latitude) if latitude else None,
                longitude=Decimal(longitude) if longitude else None
            )
            
            if request.user.is_staff:
                messages.success(request, 'تم إنشاء المزاد بنجاح')
            else:
                messages.success(request, 'تم إرسال طلب إنشاء المزاد للإدارة للمراجعة')
            
            return redirect('auction_detail', auction.id)
            
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')
            return redirect('create_auction')
    
    # عرض نموذج الإنشاء
    properties_list = Property.objects.filter(status='active')
    
    return render(request, 'properties/create_auction.html', {
        'properties': properties_list,
        'auction_types': Auction.AUCTION_TYPES
    })


@login_required
def auction_approval_view(request):
    """إدارة موافقة المزادات - للإدارة فقط"""
    if not request.user.is_staff:
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('home')
    
    pending_auctions = Auction.objects.filter(approval_status='pending')
    
    if request.method == 'POST':
        auction_id = request.POST.get('auction_id')
        action = request.POST.get('action')
        rejection_reason = request.POST.get('rejection_reason', '')
        
        auction = get_object_or_404(Auction, id=auction_id)
        from .notification_system import notify_user
        
        if action == 'approve':
            auction.approval_status = 'approved'
            auction.approved_by = request.user
            auction.approved_at = timezone.now()
            auction.save()
            messages.success(request, 'تمت الموافقة على المزاد')
            
            # إرسال إشعار للدلال
            if auction.broker:
                notify_user(
                    auction.broker.user, 'auction',
                    'تمت الموافقة على مزادك',
                    f'تمت الموافقة على مزاد "{auction.title}"',
                    link=f'/auction/{auction.id}/',
                    dedupe_key=f'auc:{auction.id}:approved',
                )
                
        elif action == 'reject':
            auction.approval_status = 'rejected'
            auction.rejection_reason = rejection_reason
            auction.save()
            messages.success(request, 'تم رفض المزاد')
            
            # إرسال إشعار للدلال
            if auction.broker:
                notify_user(
                    auction.broker.user, 'auction',
                    'تم رفض مزادك',
                    f'تم رفض مزاد "{auction.title}". السبب: {rejection_reason}',
                    link=f'/auction/{auction.id}/',
                    dedupe_key=f'auc:{auction.id}:rejected',
                )
                
        elif action == 'request_revision':
            auction.approval_status = 'needs_revision'
            auction.rejection_reason = rejection_reason
            auction.save()
            messages.success(request, 'تم طلب تعديل المزاد')
            
            # إرسال إشعار للدلال
            if auction.broker:
                notify_user(
                    auction.broker.user, 'auction',
                    'يحتاج تعديل',
                    f'مزاد "{auction.title}" يحتاج تعديل. {rejection_reason}',
                    link=f'/auction/{auction.id}/edit/',
                    dedupe_key=f'auc:{auction.id}:revision',
                )
        
        return redirect('auction_approval')
    
    return render(request, 'properties/auction_approval.html', {
        'pending_auctions': pending_auctions
    })


@login_required
def auction_detail_view(request, auction_id):
    """صفحة تفاصيل المزاد مع المزايدة الحية"""
    auction = get_object_or_404(Auction, id=auction_id)
    
    # التحقق من الموافقة للمزادات التي لم تتم الموافقة عليها بعد
    if auction.approval_status != 'approved' and not request.user.is_staff:
        if auction.broker and auction.broker.user == request.user:
            pass  # الدلال يمكنه رؤية مزاده
        else:
            messages.error(request, 'هذا المزاد قيد المراجعة')
            return redirect('auctions_list')
    
    # التحقق من التسجيل
    is_participant = False
    if request.user.is_authenticated:
        is_participant = auction.participants.filter(user=request.user).exists()
    
    # الحصول على المزايدات
    bids = auction.bids.select_related('user').order_by('-created_at')[:10]
    
    # الحصول على أعلى مزايدة
    highest_bid = auction.get_current_highest_bid()
    
    # الوقت المتبقي
    time_remaining = auction.get_time_remaining()
    
    return render(request, 'properties/auction_detail.html', {
        'auction': auction,
        'is_participant': is_participant,
        'bids': bids,
        'highest_bid': highest_bid,
        'time_remaining': time_remaining
    })


@login_required
def join_auction_view(request, auction_id):
    """التسجيل في المزاد"""
    auction = get_object_or_404(Auction, id=auction_id)
    
    # التحقق من أن المزاد موافق عليه
    if auction.approval_status != 'approved':
        messages.error(request, 'هذا المزاد غير متاح للتسجيل')
        return redirect('auction_detail', auction.id)
    
    # التحقق من أن المستخدم ليس مسجلاً بالفعل
    if auction.participants.filter(user=request.user).exists():
        messages.error(request, 'أنت مسجل بالفعل في هذا المزاد')
        return redirect('auction_detail', auction.id)
    
    # التحقق من الحد الأقصى للمشاركين
    if auction.max_participants and auction.participants.count() >= auction.max_participants:
        messages.error(request, 'تم الوصول للحد الأقصى للمشاركين')
        return redirect('auction_detail', auction.id)
    
    if request.method == 'POST':
        phone = request.POST.get('phone')
        email = request.POST.get('email')
        terms_accepted = request.POST.get('terms_accepted')
        
        if not all([phone, email, terms_accepted]):
            messages.error(request, 'يرجى ملء جميع الحقول والموافقة على الشروط')
            return redirect('auction_detail', auction.id)
        
        # إنشاء مشارك
        participant = AuctionParticipant.objects.create(
            auction=auction,
            user=request.user,
            phone=phone,
            email=email,
            approval_status='pending'  # يحتاج موافقة الإدارة إذا كان مفعل
        )
        
        # إذا كان مبلغ التأمين 0، يتم الموافقة تلقائياً
        if auction.deposit_amount == 0:
            participant.approval_status = 'approved'
            participant.approved_at = timezone.now()
            participant.save()
            messages.success(request, 'تم التسجيل في المزاد بنجاح')
        else:
            messages.success(request, 'تم التسجيل في المزاد. يرجى دفع مبلغ التأمين')
        
        return redirect('auction_detail', auction.id)
    
    return redirect('auction_detail', auction.id)


@login_required
def place_bid_view(request, auction_id):
    """المزايدة (AJAX)"""
    
    auction = get_object_or_404(Auction, id=auction_id)
    
    # التحقق من أن المزاد نشط
    if not auction.is_active():
        return JsonResponse({
            'success': False,
            'error': 'المزاد غير نشط حالياً'
        })
    
    # التحقق من أن المستخدم مشارك وموافق عليه
    try:
        participant = auction.participants.get(user=request.user)
        if participant.approval_status != 'approved':
            return JsonResponse({
                'success': False,
                'error': 'لم يتم الموافقة على مشاركتك بعد'
            })
    except AuctionParticipant.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'يجب التسجيل في المزاد أولاً'
        })
    
    if request.method == 'POST':
        bid_amount = request.POST.get('bid_amount')
        
        try:
            bid_amount = Decimal(bid_amount)
        except:
            return JsonResponse({
                'success': False,
                'error': 'قيمة المزايدة غير صحيحة'
            })
        
        # التحقق من الحد الأدنى
        current_highest = auction.get_current_highest_bid()
        minimum_bid = current_highest + auction.minimum_increment
        
        if bid_amount < minimum_bid:
            return JsonResponse({
                'success': False,
                'error': f'أقل مزايدة مسموحة هي {minimum_bid:,} د.ع'
            })
        
        # إنشاء المزايدة
        bid = Bid.objects.create(
            auction=auction,
            user=request.user,
            amount=bid_amount
        )
        
        from .notification_system import notify_auction_bid
        notify_auction_bid(auction, bid)
        
        # التحقق من التمديد التلقائي
        if auction.should_extend():
            auction.extend_auction()
        
        return JsonResponse({
            'success': True,
            'bid_amount': str(bid_amount),
            'current_highest': str(auction.get_current_highest_bid()),
            'message': 'تمت المزايدة بنجاح'
        })
    
    return JsonResponse({
        'success': False,
        'error': 'طلب غير صحيح'
    })


# ==================== Payment System Views ====================

@login_required
def property_publication(request, slug):
    """View for choosing publication type and duration"""
    property = get_object_or_404(Property, slug=slug)
    
    # Check ownership
    if property.owner != request.user:
        messages.error(request, 'ليس لديك صلاحية نشر هذا العقار')
        return redirect('property_detail', slug=slug)
    
    # Get pricing settings (default: 50 IQD per day)
    daily_price = getattr(settings, 'DAILY_PROPERTY_PRICE', 50.00)
    featured_price = getattr(settings, 'FEATURED_PROPERTY_PRICE', 0.00)
    
    if request.method == 'POST':
        form = PropertyPublicationForm(request.POST, daily_price=daily_price, featured_price=featured_price)
        if form.is_valid():
            publication_type = form.cleaned_data['publication_type']
            publication_days = form.cleaned_data['publication_days']
            
            # Store in session for payment step
            request.session['publication_data'] = {
                'property_id': property.id,
                'publication_type': publication_type,
                'publication_days': publication_days,
                'daily_price': str(daily_price),
                'featured_price': str(featured_price),
                'total_amount': str(form.calculate_total()),
            }
            
            return redirect('property_payment', slug=slug)
    else:
        form = PropertyPublicationForm(daily_price=daily_price, featured_price=featured_price)
    
    context = {
        'property': property,
        'form': form,
        'daily_price': daily_price,
        'featured_price': featured_price,
    }
    
    return render(request, 'properties/property_publication.html', context)


@login_required
def property_payment(request, slug):
    """View for processing property payment"""
    property = get_object_or_404(Property, slug=slug)
    
    # Check ownership
    if property.owner != request.user:
        messages.error(request, 'ليس لديك صلاحية دفع هذا العقار')
        return redirect('property_detail', slug=slug)
    
    # Get publication data from session
    publication_data = request.session.get('publication_data')
    if not publication_data or publication_data.get('property_id') != property.id:
        messages.error(request, 'يجب اختيار خطة النشر أولاً')
        return redirect('property_publication', slug=slug)
    
    broker = get_broker(request.user)
    if not broker:
        messages.error(request, 'يجب أن تكون دلالاً لنشر العقارات')
        return redirect('dashboard')
    
    payment_methods = PaymentMethod.objects.filter(is_active=True)
    
    if request.method == 'POST':
        form = PropertyPaymentForm(request.POST, request.FILES)
        if form.is_valid():
            # Create payment record
            payment = PropertyPayment.objects.create(
                property=property,
                broker=broker,
                payment_method=form.cleaned_data['payment_method'],
                publication_type=publication_data['publication_type'],
                days=int(publication_data['publication_days']),
                daily_price=Decimal(publication_data['daily_price']),
                featured_price=Decimal(publication_data['featured_price']),
                total_amount=Decimal(publication_data['total_amount']),
                payment_proof=form.cleaned_data.get('payment_proof'),
                status=PropertyPayment.STATUS_PENDING,
            )
            
            # Update property status
            property.status = Property.STATUS_PAID
            property.publication_type = publication_data['publication_type']
            property.publication_days = int(publication_data['publication_days'])
            property.save()
            
            # Create notification
            PropertyNotification.objects.create(
                user=request.user,
                property=property,
                notification_type=PropertyNotification.TYPE_PAYMENT_SUCCESS,
                title='تم استلام طلب الدفع',
                message=f'تم استلام طلب دفع لنشر العقار: {property.display_title}. سيتم مراجعة الدفع من قبل الإدارة.'
            )
            
            # Clear session data
            del request.session['publication_data']
            
            messages.success(request, 'تم استلام طلب الدفع بنجاح. سيتم مراجعته من قبل الإدارة.')
            return redirect('dashboard')
    else:
        form = PropertyPaymentForm()
    
    context = {
        'property': property,
        'form': form,
        'payment_methods': payment_methods,
        'publication_type_display': 'مميز' if publication_data['publication_type'] == 'featured' else 'عادي',
        'publication_days': publication_data['publication_days'],
        'daily_price': Decimal(publication_data['daily_price']),
        'featured_price': Decimal(publication_data['featured_price']),
        'total_amount': Decimal(publication_data['total_amount']),
    }
    
    return render(request, 'properties/property_payment.html', context)


@login_required
@staff_required
def approve_property_payment(request, payment_id):
    """Admin view to approve property payment"""
    payment = get_object_or_404(PropertyPayment, id=payment_id)
    
    if payment.status != PropertyPayment.STATUS_PENDING:
        messages.error(request, 'هذا الدفع ليس في حالة انتظار')
        return redirect('admin_panel')
    
    if request.method == 'POST':
        payment.status = PropertyPayment.STATUS_COMPLETED
        payment.approved_by = request.user
        payment.approved_at = timezone.now()
        payment.payment_date = timezone.now()
        
        # Set publication dates
        payment.publication_start_date = timezone.now()
        payment.publication_end_date = timezone.now() + timedelta(days=payment.days)
        
        payment.save()
        
        # Update property status
        property = payment.property
        property.status = Property.STATUS_PUBLISHED
        property.publication_start_date = payment.publication_start_date
        property.publication_end_date = payment.publication_end_date
        property.save()
        
        # Create notification
        PropertyNotification.objects.create(
            user=payment.broker.user,
            property=property,
            notification_type=PropertyNotification.TYPE_PROPERTY_APPROVED,
            title='تم قبول الدفع وبدء النشر',
            message=f'تم قبول دفع العقار: {property.display_title}. بدأ النشر الآن.'
        )
        
        # Unified in-app + push notification and saved-search matching
        from .notification_system import notify_property_status
        notify_property_status(property, 'paid', Property.STATUS_PUBLISHED,
                               actor=request.user)
        
        messages.success(request, 'تم قبول الدفع وبدء النشر بنجاح')
        return redirect('admin_panel')
    
    context = {
        'payment': payment,
        'property': payment.property,
    }
    
    return render(request, 'properties/approve_payment.html', context)


# ==================== New Category Views ====================

@login_required
@require_POST
def save_current_search(request):
    """Save the current filtered listing URL as a named saved search"""
    from properties.models import SavedSearch
    from urllib.parse import urlparse, parse_qs

    url = request.POST.get('url', '').strip()
    parsed = urlparse(url)
    # Only allow internal listing URLs
    if not url.startswith('/') or 'category' not in parsed.path:
        return JsonResponse({'error': 'invalid_url'}, status=400)
    qs = parse_qs(parsed.query)
    flat = {k: v[0] for k, v in qs.items() if v}
    name = request.POST.get('name', '').strip() or 'بحث محفوظ'
    if len(name) > 100:
        name = name[:100]
    # avoid exact duplicates
    existing = SavedSearch.objects.filter(user=request.user, filters__url=url).first()
    if existing:
        return JsonResponse({'saved': True, 'id': existing.id, 'duplicate': True})
    s = SavedSearch.objects.create(user=request.user, name=name, filters={'url': url, **flat})
    return JsonResponse({'saved': True, 'id': s.id})


@login_required
def my_saved_searches(request):
    """List user's saved property searches"""
    from properties.models import SavedSearch
    searches = SavedSearch.objects.filter(user=request.user)
    return render(request, 'properties/my_saved_searches.html', {'searches': searches})


@login_required
@require_POST
def delete_saved_search(request, search_id):
    from properties.models import SavedSearch
    SavedSearch.objects.filter(pk=search_id, user=request.user).delete()
    messages.success(request, 'تم حذف البحث المحفوظ')
    return redirect('my_saved_searches')


def _resolve_country_param(request, code=None):
    """Resolve the user's selected country to a Country row.
    Priority: explicit code arg > ?country=xx (2-letter navbar code) >
    preferred_country cookie > Iraq. Returns (country_obj, code)."""
    from properties.models import Country
    if code is None:
        code = (request.GET.get('country')
                or request.COOKIES.get('preferred_country')
                or 'iq').strip().lower()
    else:
        code = (code or 'iq').strip().lower()
    country_obj = None
    if code and code not in ('iq', 'irq', 'all'):
        country_obj = Country.objects.filter(code__iexact=code[:2]).first()
    if country_obj is None:
        country_obj = Country.objects.filter(code='IQ').first()
    return country_obj, code


def _apply_listing_filters(request, qs):
    """Shared filters matching the category templates' GET params."""
    from django.db.models import Q
    q = request.GET.get('search', '').strip()
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q) |
                       Q(city__icontains=q) | Q(district__icontains=q) |
                       Q(neighborhood__icontains=q) | Q(city_outside__name_ar__icontains=q))
    purpose = request.GET.get('purpose', '').strip()
    if purpose:
        qs = qs.filter(purpose=purpose)
    ptype = request.GET.get('type', '').strip()
    if ptype:
        qs = qs.filter(type=ptype)
    try:
        if request.GET.get('price_min'):
            qs = qs.filter(price__gte=int(request.GET['price_min']))
        if request.GET.get('price_max'):
            qs = qs.filter(price__lte=int(request.GET['price_max']))
        if request.GET.get('area_min'):
            qs = qs.filter(area__gte=int(request.GET['area_min']))
        if request.GET.get('area_max'):
            qs = qs.filter(area__lte=int(request.GET['area_max']))
        if request.GET.get('bedrooms'):
            qs = qs.filter(bedrooms__gte=int(request.GET['bedrooms']))
    except (ValueError, TypeError):
        pass
    if request.GET.get('featured'):
        qs = qs.filter(is_featured=True)
    currency = request.GET.get('currency', '').strip()
    if currency:
        qs = qs.filter(currency=currency)
    # Sorting
    sort = request.GET.get('sort', 'newest')
    if sort == 'price_low':
        qs = qs.order_by('price', '-created_at')
    elif sort == 'price_high':
        qs = qs.order_by('-price', '-created_at')
    elif sort == 'popular':
        qs = qs.order_by('-views_count', '-created_at')
    elif sort == 'featured':
        qs = qs.order_by('-is_featured', '-created_at')
    else:
        qs = qs.order_by('-is_featured', '-created_at')
    return qs


def properties_inside_iraq_view(request):
    """Properties inside the user's selected country (?country=xx, default Iraq)"""
    logger = logging.getLogger(__name__)
    try:
        from properties.models import Property, Country
        from .constants import IRAQ_GOVERNORATES, PUBLIC_LISTING_STATUSES

        country_obj, country_code = _resolve_country_param(request)
        is_iraq = (country_obj.code or '').upper() == 'IQ'
        country_name = country_obj.name_ar if country_obj else 'العراق'

        if is_iraq:
            qs = Property.objects.filter(
                category='property_iraq', status__in=PUBLIC_LISTING_STATUSES
            ).select_related('broker', 'owner')
        else:
            qs = Property.objects.filter(
                category='property_outside', country=country_obj,
                status__in=PUBLIC_LISTING_STATUSES
            ).select_related('broker', 'owner', 'country', 'city_outside', 'area_outside')

        # Stats: per-governorate (Iraq) or per-city (foreign) counts for quick chips
        location_counts = {}
        if is_iraq:
            for row in qs.values('governorate').annotate(n=Count('id')):
                if row['governorate']:
                    location_counts[row['governorate']] = row['n']
        else:
            for row in qs.values('city_outside__name_ar').annotate(n=Count('id')):
                if row['city_outside__name_ar']:
                    location_counts[row['city_outside__name_ar']] = row['n']

        # Location filters
        governorate = request.GET.get('governorate', '').strip()
        city = request.GET.get('city', '').strip()
        city_id = request.GET.get('city_id', '').strip()
        district = request.GET.get('district', '').strip()

        # Default to the governorate saved in the user's profile info
        if is_iraq and not governorate and request.user.is_authenticated:
            try:
                gov = getattr(getattr(request.user, 'settings', None), 'governorate', '') or \
                      getattr(getattr(request.user, 'user_profile', None), 'governorate', '')
                if gov:
                    governorate = gov
            except Exception:
                pass

        if governorate and is_iraq:
            qs = qs.filter(governorate=governorate)
        if city and is_iraq:
            qs = qs.filter(city__icontains=city)
        if city_id and not is_iraq and city_id.isdigit():
            qs = qs.filter(city_outside_id=int(city_id))
        if district:
            if is_iraq:
                qs = qs.filter(Q(district__icontains=district) | Q(city__icontains=district) |
                               Q(neighborhood__icontains=district))
            else:
                qs = qs.filter(Q(city_outside__name_ar__icontains=district) |
                               Q(area_outside__name_ar__icontains=district) |
                               Q(city__icontains=district))

        qs = _apply_listing_filters(request, qs)

        # Pagination
        try:
            per_page = min(48, max(6, int(request.GET.get('per_page', 12))))
        except (ValueError, TypeError):
            per_page = 12
        paginator = Paginator(qs, per_page)
        page_obj = paginator.get_page(request.GET.get('page'))

        user_likes, user_saves = set(), set()
        if request.user.is_authenticated:
            try:
                user_likes = set(PropertyLike.objects.filter(user=request.user).values_list('property_id', flat=True))
                user_saves = set(PropertySave.objects.filter(user=request.user).values_list('property_id', flat=True))
            except Exception as e:
                logger.warning(f"Error getting user likes/saves: {e}")

        # Cities of the selected foreign country (for the city dropdown)
        foreign_cities = []
        if not is_iraq and country_obj:
            from properties.models import City as _City
            foreign_cities = list(_City.objects.filter(country=country_obj, is_active=True).order_by('name_ar'))

        return render(request, 'properties/categories/inside_iraq.html', {
            'properties': page_obj.object_list,
            'foreign_cities': foreign_cities,
            'selected_city_id': city_id,
            'page_obj': page_obj,
            'is_paginated': page_obj.has_other_pages(),
            'paginator': paginator,
            'per_page': per_page,
            'governorate': governorate,
            'city': city,
            'district': district,
            'user_likes': user_likes,
            'user_saves': user_saves,
            'governorates': IRAQ_GOVERNORATES,
            'location_counts': location_counts,
            'featured_count': qs.filter(is_featured=True).count(),
            'country_code': country_code,
            'country_obj': country_obj,
            'country_name': country_name,
            'is_iraq': is_iraq,
            'category_title': f'عقارات داخل {country_name}',
            'category_icon': '🏠' if is_iraq else country_obj.flag_emoji,
            'total_count': paginator.count,
        })
    except Exception as e:
        logger.error(f"Error in properties_inside_iraq_view: {e}", exc_info=True)
        messages.error(request, 'حدث خطأ في تحميل العقارات')
        return redirect('home')


def hotels_category_view(request):
    """View for hotels category inside Iraq"""
    from properties.models import PropertyHotel
    from properties.constants import IRAQ_GOVERNORATES
    
    # Get filters
    star_rating = request.GET.get('star_rating', '')
    governorate = request.GET.get('governorate', '')
    district = request.GET.get('district', '')
    rent_type = request.GET.get('rent_type', '')
    price_min = request.GET.get('price_min', '')
    price_max = request.GET.get('price_max', '')
    
    hotels = PropertyHotel.objects.filter(property__country__code='IQ')
    
    if star_rating:
        hotels = hotels.filter(star_rating=int(star_rating))
    
    if governorate:
        hotels = hotels.filter(governorate=governorate)
    
    if district:
        hotels = hotels.filter(district__icontains=district)
    
    if rent_type == 'collective':
        hotels = hotels.filter(supports_collective_rent=True)
    
    if price_min:
        hotels = [h for h in hotels if h.price_per_night and h.price_per_night >= int(price_min)]
    if price_max:
        hotels = [h for h in hotels if h.price_per_night and h.price_per_night <= int(price_max)]
    
    return render(request, 'properties/categories/hotels.html', {
        'hotels': hotels,
        'star_rating': star_rating,
        'governorate': governorate,
        'district': district,
        'rent_type': rent_type,
        'price_min': price_min,
        'price_max': price_max,
        'governorates': IRAQ_GOVERNORATES,
        'category_title': 'فنادق',
        'category_icon': '🏨',
        'can_create_hotel': request.user.is_authenticated,
    })


def hotels_outside_category_view(request):
    """View for hotels outside the user's selected country (?country=xx code or cookie)."""
    from properties.models import PropertyHotel, Country

    # ?country= may be a navbar 2-letter code OR a legacy numeric country-id filter
    country_param = (request.GET.get('country') or '').strip()
    if country_param.isdigit():
        country_id = country_param
        home_obj, home_code = _resolve_country_param(request, code=request.COOKIES.get('preferred_country'))
    else:
        country_id = ''
        home_obj, home_code = _resolve_country_param(request)
    home_name = home_obj.name_ar if home_obj else 'العراق'

    # Get filters
    star_rating = request.GET.get('star_rating', '')
    district = request.GET.get('district', '')
    rent_type = request.GET.get('rent_type', '')
    price_min = request.GET.get('price_min', '')
    price_max = request.GET.get('price_max', '')

    hotels = PropertyHotel.objects.exclude(property__country=home_obj)

    if star_rating:
        hotels = hotels.filter(star_rating=int(star_rating))

    if country_id:
        hotels = hotels.filter(country_id=int(country_id))
    
    if district:
        hotels = hotels.filter(district__icontains=district)
    
    if rent_type == 'collective':
        hotels = hotels.filter(supports_collective_rent=True)
    
    if price_min:
        hotels = [h for h in hotels if h.price_per_night and h.price_per_night >= int(price_min)]
    if price_max:
        hotels = [h for h in hotels if h.price_per_night and h.price_per_night <= int(price_max)]
    
    # Get all countries
    countries = Country.objects.all().order_by('name_ar')
    
    return render(request, 'properties/categories/hotels_outside.html', {
        'hotels': hotels,
        'star_rating': star_rating,
        'country_id': country_id,
        'district': district,
        'rent_type': rent_type,
        'price_min': price_min,
        'price_max': price_max,
        'countries': countries,
        'category_title': f'فنادق خارج {home_name}',
        'category_icon': '🏨🌍',
        'home_country_name': home_name,
        'can_create_hotel': request.user.is_authenticated,
    })