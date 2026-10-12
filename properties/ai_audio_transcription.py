"""
AI Audio Transcription Service
Enhanced audio-to-text conversion with multi-provider support
"""

import logging
from typing import Optional, Dict, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class TranscriptionResult:
    """Result from audio transcription"""
    success: bool
    text: str
    confidence: float
    language: str
    provider: str
    duration_ms: float = 0.0
    error: Optional[str] = None


class AudioTranscriptionService:
    """
    Enhanced audio transcription service with fallback providers
    Supports: Whisper (OpenAI/Local), Google Speech Recognition, Web Speech API
    """
    
    def __init__(self):
        self.whisper_available = self._check_whisper()
        self.speech_recognition_available = self._check_speech_recognition()
        logger.info(f"Audio transcription initialized - Whisper: {self.whisper_available}, SR: {self.speech_recognition_available}")
    
    def _check_whisper(self) -> bool:
        """Check if Whisper is available"""
        try:
            import whisper
            return True
        except ImportError:
            return False
    
    def _check_speech_recognition(self) -> bool:
        """Check if speech_recognition library is available"""
        try:
            import speech_recognition
            return True
        except ImportError:
            return False
    
    def transcribe(self, audio_data: bytes, language: str = 'ar') -> TranscriptionResult:
        """
        Transcribe audio to text with automatic provider selection
        
        Args:
            audio_data: Raw audio bytes
            language: Language code ('ar', 'en', etc.)
            
        Returns:
            TranscriptionResult with text and metadata
        """
        # Try Whisper first (best quality)
        if self.whisper_available:
            result = self._transcribe_with_whisper(audio_data, language)
            if result.success:
                return result
        
        # Fallback to Google Speech Recognition
        if self.speech_recognition_available:
            result = self._transcribe_with_google_sr(audio_data, language)
            if result.success:
                return result
        
        # No service available
        return TranscriptionResult(
            success=False,
            text="",
            confidence=0.0,
            language=language,
            provider="none",
            error="No transcription service available. Install 'openai-whisper' or 'SpeechRecognition'"
        )
    
    def _transcribe_with_whisper(self, audio_data: bytes, language: str) -> TranscriptionResult:
        """Transcribe using Whisper model"""
        try:
            import whisper
            import tempfile
            import os
            from time import time
            
            start_time = time()
            
            # Save audio to temp file
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_audio:
                temp_audio.write(audio_data)
                temp_path = temp_audio.name
            
            try:
                # Load model (base for speed, can be 'tiny', 'base', 'small', 'medium', 'large')
                model = whisper.load_model("base")
                
                # Transcribe with language hint
                result = model.transcribe(temp_path, language=language)
                
                duration_ms = (time() - start_time) * 1000
                
                return TranscriptionResult(
                    success=True,
                    text=result['text'].strip(),
                    confidence=result.get('confidence', 0.85),
                    language=result.get('language', language),
                    provider="whisper",
                    duration_ms=duration_ms
                )
                
            finally:
                # Clean up temp file
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
                    
        except Exception as e:
            logger.error(f"Whisper transcription error: {str(e)}")
            return TranscriptionResult(
                success=False,
                text="",
                confidence=0.0,
                language=language,
                provider="whisper",
                error=str(e)
            )
    
    def _transcribe_with_google_sr(self, audio_data: bytes, language: str) -> TranscriptionResult:
        """Transcribe using Google Speech Recognition"""
        try:
            import speech_recognition as sr
            import io
            from time import time
            
            start_time = time()
            
            recognizer = sr.Recognizer()
            
            # Convert to AudioData
            audio_stream = io.BytesIO(audio_data)
            
            with sr.AudioFile(audio_stream) as source:
                audio = recognizer.record(source)
            
            # Map language codes
            language_map = {
                'ar': 'ar-IQ',
                'en': 'en-US'
            }
            lang_code = language_map.get(language, language)
            
            # Recognize
            text = recognizer.recognize_google(audio, language=lang_code)
            
            duration_ms = (time() - start_time) * 1000
            
            return TranscriptionResult(
                success=True,
                text=text.strip(),
                confidence=0.75,  # Google doesn't provide confidence
                language=language,
                provider="google_sr",
                duration_ms=duration_ms
            )
            
        except sr.UnknownValueError:
            return TranscriptionResult(
                success=False,
                text="",
                confidence=0.0,
                language=language,
                provider="google_sr",
                error="Could not understand audio"
            )
        except sr.RequestError as e:
            return TranscriptionResult(
                success=False,
                text="",
                confidence=0.0,
                language=language,
                provider="google_sr",
                error=f"Service error: {str(e)}"
            )
        except Exception as e:
            logger.error(f"Google SR transcription error: {str(e)}")
            return TranscriptionResult(
                success=False,
                text="",
                confidence=0.0,
                language=language,
                provider="google_sr",
                error=str(e)
            )
    
    def get_supported_languages(self) -> list:
        """Get list of supported languages"""
        return [
            'ar',  # Arabic
            'ar-IQ',  # Iraqi Arabic
            'ar-SA',  # Saudi Arabic
            'en',  # English
            'en-US',  # US English
            'en-GB',  # UK English
        ]
    
    def get_available_providers(self) -> Dict[str, bool]:
        """Get status of available providers"""
        return {
            'whisper': self.whisper_available,
            'google_sr': self.speech_recognition_available,
            'web_speech_api': True  # Always available client-side
        }


# Global instance
audio_transcription_service = AudioTranscriptionService()
