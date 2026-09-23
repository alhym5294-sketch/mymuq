"""
Centralized Error Handling
Consistent error handling and logging across the application
"""

import logging
import traceback
from functools import wraps
from django.http import JsonResponse
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import DatabaseError
from django.conf import settings


logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base application error"""
    def __init__(self, message, code=None, details=None):
        self.message = message
        self.code = code
        self.details = details
        super().__init__(self.message)


class AppValidationError(AppError):
    """Application validation error (renamed from ValidationError to avoid conflict with Django's ValidationError)"""
    pass


class AuthenticationError(AppError):
    """Authentication error"""
    pass


class AuthorizationError(AppError):
    """Authorization error"""
    pass


class NotFoundError(AppError):
    """Resource not found error"""
    pass


class RateLimitError(AppError):
    """Rate limit exceeded error"""
    pass


def handle_error(error, context="Application Error", log_level="error"):
    """
    Centralized error handling
    
    Args:
        error: Exception object
        context: Error context description
        log_level: Logging level ('error', 'warning', 'info')
        
    Returns:
        dict: Error response dictionary
    """
    # Log the error
    log_message = f"{context}: {str(error)}"
    
    if log_level == "error":
        logger.error(log_message, exc_info=True)
    elif log_level == "warning":
        logger.warning(log_message)
    else:
        logger.info(log_message)
    
    # Determine error type and code
    if isinstance(error, (ValidationError, AppValidationError)):
        error_code = "VALIDATION_ERROR"
        status_code = 400
    elif isinstance(error, PermissionDenied):
        error_code = "PERMISSION_DENIED"
        status_code = 403
    elif isinstance(error, AuthenticationError):
        error_code = "AUTHENTICATION_ERROR"
        status_code = 401
    elif isinstance(error, NotFoundError):
        error_code = "NOT_FOUND"
        status_code = 404
    elif isinstance(error, RateLimitError):
        error_code = "RATE_LIMIT_EXCEEDED"
        status_code = 429
    elif isinstance(error, DatabaseError):
        error_code = "DATABASE_ERROR"
        status_code = 500
    else:
        error_code = "INTERNAL_ERROR"
        status_code = 500
    
    # Build error response
    error_response = {
        'success': False,
        'error': error_code,
        'message': str(error),
        'context': context
    }
    
    # Add details if available and in debug mode
    if settings.DEBUG and hasattr(error, 'details'):
        error_response['details'] = error.details
    
    # Add traceback in debug mode
    if settings.DEBUG:
        error_response['traceback'] = traceback.format_exc()
    
    return error_response, status_code


def safe_execute(func, default_return=None, error_context="Operation failed"):
    """
    Safely execute a function with error handling
    
    Args:
        func: Function to execute
        default_return: Default return value on error
        error_context: Context for error logging
        
    Returns:
        Function result or default_return on error
    """
    try:
        return func()
    except Exception as e:
        logger.error(f"{error_context}: {str(e)}", exc_info=True)
        return default_return


def api_error_handler(func):
    """
    Decorator for API error handling
    
    Args:
        func: Function to decorate
        
    Returns:
        Decorated function with error handling
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except AppError as e:
            error_response, status_code = handle_error(e, func.__name__)
            return JsonResponse(error_response, status=status_code)
        except Exception as e:
            error_response, status_code = handle_error(e, func.__name__)
            return JsonResponse(error_response, status=status_code)
    
    return wrapper


def view_error_handler(default_template='properties/error.html'):
    """
    Decorator for view error handling
    
    Args:
        default_template: Template to render on error
        
    Returns:
        Decorated function with error handling
    """
    def decorator(func):
        @wraps(func)
        def wrapper(request, *args, **kwargs):
            try:
                return func(request, *args, **kwargs)
            except AppError as e:
                error_response, _ = handle_error(e, func.__name__)
                from django.shortcuts import render
                return render(request, default_template, {
                    'error': error_response,
                    'status': getattr(e, 'code', 'ERROR')
                }, status=getattr(e, 'status_code', 500))
            except Exception as e:
                error_response, _ = handle_error(e, func.__name__)
                from django.shortcuts import render
                return render(request, default_template, {
                    'error': error_response,
                    'status': 'INTERNAL_ERROR'
                }, status=500)
        
        return wrapper
    return decorator


def safe_model_operation(model_class, operation, *args, **kwargs):
    """
    Safely perform database operations with error handling
    
    Args:
        model_class: Django model class
        operation: Operation to perform ('get', 'filter', 'create', 'update', 'delete')
        *args: Positional arguments for the operation
        **kwargs: Keyword arguments for the operation
        
    Returns:
        Operation result or None on error
    """
    try:
        if operation == 'get':
            return model_class.objects.get(*args, **kwargs)
        elif operation == 'filter':
            return model_class.objects.filter(*args, **kwargs)
        elif operation == 'create':
            return model_class.objects.create(*args, **kwargs)
        elif operation == 'update':
            return model_class.objects.filter(*args).update(**kwargs)
        elif operation == 'delete':
            return model_class.objects.filter(*args).delete()
        else:
            raise ValueError(f"Unknown operation: {operation}")
    except model_class.DoesNotExist:
        logger.warning(f"{model_class.__name__} not found with args: {args}, kwargs: {kwargs}")
        return None
    except model_class.MultipleObjectsReturned:
        logger.error(f"Multiple {model_class.__name__} returned with args: {args}, kwargs: {kwargs}")
        return None
    except Exception as e:
        logger.error(f"Error performing {operation} on {model_class.__name__}: {str(e)}")
        return None


def safe_query_execution(query_func, default_return=None):
    """
    Safely execute database queries with error handling
    
    Args:
        query_func: Function that performs the query
        default_return: Default return value on error
        
    Returns:
        Query result or default_return on error
    """
    try:
        return query_func()
    except DatabaseError as e:
        logger.error(f"Database error: {str(e)}")
        return default_return
    except Exception as e:
        logger.error(f"Query execution error: {str(e)}")
        return default_return


def log_exception(exception, context="Exception occurred", user=None):
    """
    Log exception with context
    
    Args:
        exception: Exception object
        context: Context description
        user: User object (optional)
    """
    user_info = f"User: {user.username}" if user else "User: Anonymous"
    logger.error(
        f"{context} - {user_info} - {str(exception)}",
        exc_info=True,
        extra={
            'exception_type': type(exception).__name__,
            'exception_message': str(exception),
            'context': context,
            'user_id': user.id if user else None
        }
    )


def get_friendly_error_message(error_code):
    """
    Get user-friendly error message for error code
    
    Args:
        error_code: Error code
        
    Returns:
        str: User-friendly error message
    """
    error_messages = {
        'VALIDATION_ERROR': 'البيانات المدخلة غير صحيحة. يرجى التحقق من المعلومات والمحاولة مرة أخرى.',
        'PERMISSION_DENIED': 'ليس لديك صلاحية للوصول إلى هذه الصفحة.',
        'AUTHENTICATION_ERROR': 'يجب تسجيل الدخول للوصول إلى هذه الصفحة.',
        'NOT_FOUND': 'الصفحة المطلوبة غير موجودة.',
        'RATE_LIMIT_EXCEEDED': 'تجاوزت الحد المسموح من الطلبات. يرجى المحاولة بعد قليل.',
        'DATABASE_ERROR': 'حدث خطأ في قاعدة البيانات. يرجى المحاولة لاحقاً.',
        'INTERNAL_ERROR': 'حدث خطأ غير متوقع. يرجى المحاولة لاحقاً.',
    }
    
    return error_messages.get(error_code, 'حدث خطأ غير متوقع.')


def create_error_response(error_code, message=None, status_code=500):
    """
    Create standardized error response
    
    Args:
        error_code: Error code
        message: Custom error message (optional)
        status_code: HTTP status code
        
    Returns:
        JsonResponse: Error response
    """
    if message is None:
        message = get_friendly_error_message(error_code)
    
    return JsonResponse({
        'success': False,
        'error': error_code,
        'message': message
    }, status=status_code)