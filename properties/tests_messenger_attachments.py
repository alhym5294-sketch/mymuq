"""
Test suite for Messenger attachment functionality.
"""

from django.test import TestCase
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from .models import (
    ChatMessage, ChatMessageAttachment, Conversation, ConversationParticipant
)
from .message_service import MessageService


class ChatMessageAttachmentTest(TestCase):
    """Test cases for ChatMessageAttachment model and send_attachment"""
    
    def setUp(self):
        """Set up test data"""
        self.user1 = User.objects.create_user(
            username='user1',
            email='user1@example.com',
            password='testpass123'
        )
        
        self.user2 = User.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='testpass123'
        )
        
        # Create conversation
        self.conversation = Conversation.objects.create(
            conversation_type=Conversation.TYPE_DIRECT,
            created_by=self.user1,
            is_active=True
        )
        
        # Add participants
        ConversationParticipant.objects.create(
            conversation=self.conversation,
            user=self.user1,
            role='admin'
        )
        ConversationParticipant.objects.create(
            conversation=self.conversation,
            user=self.user2,
            role='member'
        )
    
    def test_send_image_attachment(self):
        """Test sending an image attachment"""
        # Create a simple image file
        image_file = SimpleUploadedFile(
            "test_image.jpg",
            b"fake image content",
            content_type="image/jpeg"
        )
        
        # Send attachment
        message = MessageService.send_attachment(
            sender=self.user1,
            conversation=self.conversation,
            attachment_type=MessageService.TYPE_IMAGE,
            file=image_file,
            file_name='test_image.jpg',
            file_size=len(image_file),
            mime_type='image/jpeg'
        )
        
        # Verify message was created
        self.assertIsNotNone(message)
        self.assertEqual(message.message_type, MessageService.TYPE_IMAGE)
        self.assertEqual(message.sender, self.user1)
        self.assertEqual(message.conversation, self.conversation)
        
        # Verify attachment was created
        attachments = message.attachments.all()
        self.assertEqual(attachments.count(), 1)
        
        attachment = attachments.first()
        self.assertEqual(attachment.attachment_type, ChatMessageAttachment.ATTACHMENT_IMAGE)
        self.assertEqual(attachment.file_name, 'test_image.jpg')
        self.assertEqual(attachment.file_size, len(image_file))
        self.assertEqual(attachment.file_type, 'image/jpeg')
    
    def test_send_video_attachment(self):
        """Test sending a video attachment"""
        video_file = SimpleUploadedFile(
            "test_video.mp4",
            b"fake video content",
            content_type="video/mp4"
        )
        
        message = MessageService.send_attachment(
            sender=self.user1,
            conversation=self.conversation,
            attachment_type=MessageService.TYPE_VIDEO,
            file=video_file,
            file_name='test_video.mp4',
            file_size=len(video_file),
            mime_type='video/mp4',
            duration=120
        )
        
        # Verify attachment was created
        attachments = message.attachments.all()
        self.assertEqual(attachments.count(), 1)
        
        attachment = attachments.first()
        self.assertEqual(attachment.attachment_type, ChatMessageAttachment.ATTACHMENT_VIDEO)
        self.assertEqual(attachment.duration, 120)
    
    def test_send_file_attachment(self):
        """Test sending a file attachment"""
        file_doc = SimpleUploadedFile(
            "test_document.pdf",
            b"fake pdf content",
            content_type="application/pdf"
        )
        
        message = MessageService.send_attachment(
            sender=self.user1,
            conversation=self.conversation,
            attachment_type=MessageService.TYPE_FILE,
            file=file_doc,
            file_name='test_document.pdf',
            file_size=len(file_doc),
            mime_type='application/pdf'
        )
        
        # Verify attachment was created
        attachments = message.attachments.all()
        self.assertEqual(attachments.count(), 1)
        
        attachment = attachments.first()
        self.assertEqual(attachment.attachment_type, ChatMessageAttachment.ATTACHMENT_FILE)
    
    def test_attachment_persistence_on_message_delete(self):
        """Test that attachments are deleted when message is deleted"""
        image_file = SimpleUploadedFile(
            "test_image.jpg",
            b"fake image content",
            content_type="image/jpeg"
        )
        
        message = MessageService.send_attachment(
            sender=self.user1,
            conversation=self.conversation,
            attachment_type=MessageService.TYPE_IMAGE,
            file=image_file,
            file_name='test_image.jpg',
            file_size=len(image_file),
            mime_type='image/jpeg'
        )
        
        attachment_id = message.attachments.first().id
        
        # Delete message
        message.delete()
        
        # Verify attachment was also deleted (CASCADE)
        self.assertFalse(
            ChatMessageAttachment.objects.filter(id=attachment_id).exists()
        )
    
    def test_attachment_file_size_display(self):
        """Test the get_file_size_display method"""
        attachment = ChatMessageAttachment(
            file_name='test.pdf',
            file_size=1024  # 1 KB
        )
        self.assertEqual(attachment.get_file_size_display(), '1.0 KB')
        
        attachment.file_size = 1024 * 1024  # 1 MB
        self.assertEqual(attachment.get_file_size_display(), '1.0 MB')
        
        attachment.file_size = 1024 * 1024 * 1024  # 1 GB
        self.assertEqual(attachment.get_file_size_display(), '1.0 GB')
