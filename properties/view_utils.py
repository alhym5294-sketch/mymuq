"""
Shared utilities for views.py
Contains common helper functions to reduce code duplication
"""

from django.contrib import messages
from django.db.models import Q
from django.shortcuts import redirect
from django.utils import timezone
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


def add_message_with_logging(request, level, message, log_error=False):
    """
    Add a Django message with optional logging
    
    Args:
        request: HTTP request object
        level: Message level (messages.SUCCESS, messages.ERROR, etc.)
        message: Message text
        log_error: Whether to log as error (default: False)
    """
    messages.add_message(request, level, message)
    if log_error:
        logger.error(message)
    else:
        logger.info(message)


def get_base_context(request):
    """
    Get base context for all views
    
    Args:
        request: HTTP request object
        
    Returns:
        dict: Base context with common variables
    """
    return {
        'user': request.user,
        'debug': settings.DEBUG,
        'site_name': getattr(settings, 'SITE_NAME', 'دلال'),
    }


def safe_redirect_with_message(request, url, level, message):
    """
    Safely redirect with a message
    
    Args:
        request: HTTP request object
        url: Redirect URL
        level: Message level
        message: Message text
        
    Returns:
        HttpResponse: Redirect response
    """
    add_message_with_logging(request, level, message)
    return redirect(url)


def handle_api_error(error, context="API Error"):
    """
    Handle API errors consistently
    
    Args:
        error: Exception object
        context: Error context description
        
    Returns:
        dict: Error response dictionary
    """
    logger.error(f"{context}: {str(error)}")
    return {
        'success': False,
        'error': str(error),
        'context': context
    }


def get_pagination(queryset, page_number=1, per_page=20):
    """
    Get paginated results
    
    Args:
        queryset: Django queryset
        page_number: Page number (default: 1)
        per_page: Items per page (default: 20)
        
    Returns:
        tuple: (page_obj, paginator)
    """
    from django.core.paginator import Paginator
    
    paginator = Paginator(queryset, per_page)
    try:
        page_obj = paginator.page(page_number)
    except Exception as e:
        logger.warning(f"Pagination error: {e}")
        page_obj = paginator.page(1)
    
    return page_obj, paginator


def apply_search_filters(queryset, search_fields, search_query):
    """
    Apply search filters to queryset
    
    Args:
        queryset: Django queryset
        search_fields: List of field names to search
        search_query: Search query string
        
    Returns:
        QuerySet: Filtered queryset
    """
    if not search_query:
        return queryset
    
    q_objects = Q()
    for field in search_fields:
        q_objects |= Q(**{f"{field}__icontains": search_query})
    
    return queryset.filter(q_objects)


def validate_request_data(request, required_fields):
    """
    Validate that required fields are present in request data
    
    Args:
        request: HTTP request object
        required_fields: List of required field names
        
    Returns:
        tuple: (is_valid, missing_fields)
    """
    if request.method == 'GET':
        data = request.GET
    else:
        data = request.POST
    
    missing_fields = [field for field in required_fields if field not in data]
    return len(missing_fields) == 0, missing_fields


def get_client_ip(request):
    """
    Get client IP address from request
    
    Args:
        request: HTTP request object
        
    Returns:
        str: Client IP address
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def log_user_action(request, action, details=None):
    """
    Log user action for audit trail
    
    Args:
        request: HTTP request object
        action: Action description
        details: Additional details (optional)
    """
    user = request.user if request.user.is_authenticated else "Anonymous"
    ip = get_client_ip(request)
    
    log_message = f"User: {user}, IP: {ip}, Action: {action}"
    if details:
        log_message += f", Details: {details}"
    
    logger.info(log_message)


def format_datetime(dt, format_string='%Y-%m-%d %H:%M:%S'):
    """
    Format datetime object
    
    Args:
        dt: DateTime object
        format_string: Format string (default: '%Y-%m-%d %H:%M:%S')
        
    Returns:
        str: Formatted datetime string
    """
    if dt is None:
        return ''
    return dt.strftime(format_string)


def is_ajax_request(request):
    """
    Check if request is an AJAX request
    
    Args:
        request: HTTP request object
        
    Returns:
        bool: True if AJAX request
    """
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


def get_json_response(data, status=200):
    """
    Get JSON response with proper headers
    
    Args:
        data: Dictionary or list to serialize
        status: HTTP status code (default: 200)
        
    Returns:
        JsonResponse: JSON response
    """
    from django.http import JsonResponse
    return JsonResponse(data, status=status)


def handle_form_errors(form, error_message="Please correct the errors below."):
    """
    Handle form errors consistently
    
    Args:
        form: Django form object
        error_message: Custom error message
        
    Returns:
        dict: Error dictionary
    """
    errors = {}
    for field, error_list in form.errors.items():
        errors[field] = [str(error) for error in error_list]
    
    return {
        'success': False,
        'errors': errors,
        'message': error_message
    }