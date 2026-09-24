"""
Protected File Views - Prevent IDOR on File Access

Provides secure file serving with authorization checks.
"""

from django.http import HttpResponse, HttpResponseForbidden, HttpResponseNotFound
from django.views.decorators.http import require_GET
from django.contrib.auth.decorators import login_required
from django.conf import settings
import os
import logging

logger = logging.getLogger(__name__)


@require_GET
@login_required
def protected_property_image(request, file_path):
    """
    Serve property images with authorization check.
    
    Security: Only users who can access the property can view its images.
    """
    from .models import Property
    from .permissions import can_access_dashboard, get_accessible_properties
    
    try:
        # Get the property from the file path
        # Assuming path format: property_images/<property_id>/<filename>
        path_parts = file_path.split('/')
        if len(path_parts) < 2:
            return HttpResponseNotFound('Invalid file path')
        
        property_id = path_parts[0]
        
        # Check if user can access this property
        user = request.user
        
        # Admin can access all
        if user.is_superuser:
            return serve_file(file_path)
        
        # Check if property is public
        try:
            property = Property.objects.get(id=property_id)
            from .utils import PUBLIC_STATUSES
            if property.status in PUBLIC_STATUSES:
                return serve_file(file_path)
        except Property.DoesNotExist:
            return HttpResponseNotFound('Property not found')
        
        # Check if user can access dashboard (broker/admin)
        if can_access_dashboard(user):
            accessible_properties = get_accessible_properties(user)
            if accessible_properties.filter(id=property_id).exists():
                return serve_file(file_path)
        
        # User owns the property
        if property.owner == user:
            return serve_file(file_path)
        
        # Access denied
        logger.warning(f'Unauthorized file access attempt: user={user.id}, file={file_path}')
        return HttpResponseForbidden('Access denied')
        
    except Exception as e:
        logger.error(f'Error serving protected file: {str(e)}')
        return HttpResponseNotFound('File not found')


@require_GET
@login_required
def protected_document(request, file_path):
    """
    Serve documents with strict authorization.
    
    Security: Only the owner or authorized parties can access documents.
    """
    from .models import PropertyDocument, ContractDocument
    
    try:
        # Get document from file path
        # Assuming path format: property_documents/<document_id>/<filename>
        path_parts = file_path.split('/')
        if len(path_parts) < 2:
            return HttpResponseNotFound('Invalid file path')
        
        document_id = path_parts[0]
        user = request.user
        
        # Admin can access all
        if user.is_superuser:
            return serve_file(file_path)
        
        # Check PropertyDocument
        try:
            doc = PropertyDocument.objects.get(id=document_id)
            property = doc.property
            
            # Property owner can access
            if property.owner == user:
                return serve_file(file_path)
            
            # Broker of the property can access
            if property.broker and property.broker.user == user:
                return serve_file(file_path)
            
            logger.warning(f'Unauthorized document access: user={user.id}, doc={document_id}')
            return HttpResponseForbidden('Access denied')
            
        except PropertyDocument.DoesNotExist:
            pass
        
        # Check ContractDocument
        try:
            doc = ContractDocument.objects.get(id=document_id)
            contract = doc.contract
            
            # Contract parties can access
            if contract.first_party == user or contract.second_party == user:
                return serve_file(file_path)
            
            # Broker of the contract can access
            if contract.broker and contract.broker.user == user:
                return serve_file(file_path)
            
            logger.warning(f'Unauthorized contract document access: user={user.id}, doc={document_id}')
            return HttpResponseForbidden('Access denied')
            
        except ContractDocument.DoesNotExist:
            pass
        
        return HttpResponseNotFound('Document not found')
        
    except Exception as e:
        logger.error(f'Error serving protected document: {str(e)}')
        return HttpResponseNotFound('Document not found')


@require_GET
@login_required
def protected_verification_document(request, file_path):
    """
    Serve verification documents with strict authorization.
    
    Security: Only admins and property owners can access verification documents.
    """
    from .models import PropertyVerification
    
    try:
        # Get verification from file path
        path_parts = file_path.split('/')
        if len(path_parts) < 2:
            return HttpResponseNotFound('Invalid file path')
        
        verification_id = path_parts[0]
        user = request.user
        
        # Admin can access all
        if user.is_superuser:
            return serve_file(file_path)
        
        # Check PropertyVerification
        try:
            verification = PropertyVerification.objects.get(id=verification_id)
            property = verification.property
            
            # Property owner can access
            if property.owner == user:
                return serve_file(file_path)
            
            # Broker of the property can access
            if property.broker and property.broker.user == user:
                return serve_file(file_path)
            
            logger.warning(f'Unauthorized verification document access: user={user.id}, verification={verification_id}')
            return HttpResponseForbidden('Access denied')
            
        except PropertyVerification.DoesNotExist:
            return HttpResponseNotFound('Verification not found')
        
    except Exception as e:
        logger.error(f'Error serving verification document: {str(e)}')
        return HttpResponseNotFound('Document not found')


@require_GET
@login_required
def protected_broker_document(request, file_path):
    """
    Serve broker documents with authorization.
    
    Security: Only the broker and admins can access broker documents.
    """
    from .models import Broker
    
    try:
        # Get broker from file path
        path_parts = file_path.split('/')
        if len(path_parts) < 2:
            return HttpResponseNotFound('Invalid file path')
        
        broker_id = path_parts[0]
        user = request.user
        
        # Admin can access all
        if user.is_superuser:
            return serve_file(file_path)
        
        # Check if user is the broker
        try:
            broker = Broker.objects.get(id=broker_id)
            if broker.user == user:
                return serve_file(file_path)
            
            logger.warning(f'Unauthorized broker document access: user={user.id}, broker={broker_id}')
            return HttpResponseForbidden('Access denied')
            
        except Broker.DoesNotExist:
            return HttpResponseNotFound('Broker not found')
        
    except Exception as e:
        logger.error(f'Error serving broker document: {str(e)}')
        return HttpResponseNotFound('Document not found')


@require_GET
@login_required
def protected_user_document(request, file_path):
    """
    Serve user documents with authorization.
    
    Security: Only the user and admins can access user documents.
    """
    from django.contrib.auth.models import User
    
    try:
        # Get user from file path
        path_parts = file_path.split('/')
        if len(path_parts) < 2:
            return HttpResponseNotFound('Invalid file path')
        
        user_id = path_parts[0]
        user = request.user
        
        # Admin can access all
        if user.is_superuser:
            return serve_file(file_path)
        
        # Check if user is the owner
        if user.id == int(user_id):
            return serve_file(file_path)
        
        logger.warning(f'Unauthorized user document access: user={user.id}, target={user_id}')
        return HttpResponseForbidden('Access denied')
        
    except Exception as e:
        logger.error(f'Error serving user document: {str(e)}')
        return HttpResponseNotFound('Document not found')


def serve_file(file_path):
    """
    Serve a file securely.
    
    This function should be used with production web server's X-Accel-Redirect
    or X-Sendfile for better performance and security.
    """
    full_path = os.path.join(settings.MEDIA_ROOT, file_path)
    
    if not os.path.exists(full_path):
        return HttpResponseNotFound('File not found')
    
    # In production, use X-Accel-Redirect (nginx) or X-Sendfile (Apache)
    # For now, serve directly (not ideal for production)
    try:
        with open(full_path, 'rb') as f:
            response = HttpResponse(f.read(), content_type='application/octet-stream')
            response['Content-Disposition'] = f'attachment; filename="{os.path.basename(file_path)}"'
            return response
    except Exception as e:
        logger.error(f'Error reading file: {str(e)}')
        return HttpResponseNotFound('Error reading file')
