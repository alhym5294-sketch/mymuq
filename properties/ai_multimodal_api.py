"""
Multimodal API Views
REST API endpoints for multimodal AI processing
"""

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.http import HttpResponse
import logging

from .ai_unified_multimodal import unified_multimodal_pipeline
from .ai_multimodal_input import (
    MultimodalInputManager, ImageData, DocumentData, VoiceData, LocationData,
    ImageCategory, DocumentType
)

logger = logging.getLogger(__name__)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def multimodal_chat(request):
    """
    Process multimodal chat query
    Accepts text, images, documents, voice, and location
    
    ⚠️ WARNING: Some features are NOT IMPLEMENTED:
    - Audio transcription: NOT IMPLEMENTED (returns 501)
    - Image analysis: NOT IMPLEMENTED (returns 501)
    - Document extraction: NOT IMPLEMENTED (returns 501)
    
    Only text queries are currently supported.
    """
    try:
        user_id = request.user.id
        conversation_id = request.data.get('conversation_id')
        text = request.data.get('text')
        
        # Process images
        images = []
        for image_data in request.FILES.getlist('images', []):
            image = ImageData(
                data=image_data.read(),
                mime_type=image_data.content_type,
                filename=image_data.name
            )
            images.append(image)
        
        # Process documents
        documents = []
        for doc_data in request.FILES.getlist('documents', []):
            doc_type = DocumentType.CV if 'cv' in doc_data.name.lower() else DocumentType.OTHER
            document = DocumentData(
                data=doc_data.read(),
                mime_type=doc_data.content_type,
                filename=doc_data.name,
                document_type=doc_type
            )
            documents.append(document)
        
        # Process voice
        voice_data = None
        voice_file = request.FILES.get('voice')
        if voice_file:
            voice_data = VoiceData(
                data=voice_file.read(),
                mime_type=voice_file.content_type,
                filename=voice_file.name
            )
        
        # Process location
        location_data = None
        if request.data.get('latitude') and request.data.get('longitude'):
            location_data = LocationData(
                latitude=float(request.data['latitude']),
                longitude=float(request.data['longitude']),
                address=request.data.get('address'),
                radius=float(request.data.get('radius')) if request.data.get('radius') else None
            )
        
        # Check for unimplemented features and return 501
        if voice_data:
            return Response(
                {
                    'error': 'Audio transcription is not implemented yet',
                    'code': 'FEATURE_NOT_IMPLEMENTED',
                    'feature': 'audio_transcription'
                },
                status=status.HTTP_501_NOT_IMPLEMENTED
            )
        
        if images:
            return Response(
                {
                    'error': 'Image analysis is not implemented yet',
                    'code': 'FEATURE_NOT_IMPLEMENTED',
                    'feature': 'image_analysis'
                },
                status=status.HTTP_501_NOT_IMPLEMENTED
            )
        
        if documents:
            return Response(
                {
                    'error': 'Document extraction is not implemented yet',
                    'code': 'FEATURE_NOT_IMPLEMENTED',
                    'feature': 'document_extraction'
                },
                status=status.HTTP_501_NOT_IMPLEMENTED
            )
        
        # Process through pipeline (text-only for now)
        response = unified_multimodal_pipeline.process_multimodal_query(
            text=text,
            images=[],
            documents=[],
            voice_data=None,
            location_data=location_data,
            conversation_id=conversation_id,
            user_id=user_id
        )
        
        return Response(response, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error in multimodal chat: {str(e)}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def image_similarity_search(request):
    """
    Search for properties visually similar to uploaded image
    
    ⚠️ NOT IMPLEMENTED: Returns 501
    """
    return Response(
        {
            'error': 'Image similarity search is not implemented yet',
            'code': 'FEATURE_NOT_IMPLEMENTED',
            'feature': 'image_similarity_search'
        },
        status=status.HTTP_501_NOT_IMPLEMENTED
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cv_job_matching(request):
    """
    Upload CV and match with job listings
    
    ⚠️ NOT IMPLEMENTED: Returns 501
    """
    return Response(
        {
            'error': 'CV job matching is not implemented yet',
            'code': 'FEATURE_NOT_IMPLEMENTED',
            'feature': 'cv_job_matching'
        },
        status=status.HTTP_501_NOT_IMPLEMENTED
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def document_qa(request):
    """
    Upload document and ask questions about it
    
    ⚠️ NOT IMPLEMENTED: Returns 501
    """
    return Response(
        {
            'error': 'Document QA is not implemented yet',
            'code': 'FEATURE_NOT_IMPLEMENTED',
            'feature': 'document_qa'
        },
        status=status.HTTP_501_NOT_IMPLEMENTED
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def pipeline_statistics(request):
    """
    Get pipeline statistics (admin/debug only)
    """
    try:
        if not request.user.is_staff:
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        stats = unified_multimodal_pipeline.get_pipeline_statistics()
        
        return Response(stats, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error getting pipeline statistics: {str(e)}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )