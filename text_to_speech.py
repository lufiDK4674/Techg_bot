"""
Text-to-Speech Module
Converts text to speech using Google Cloud Text-to-Speech with pyttsx3 fallback
"""

import os
import logging
import tempfile
from pathlib import Path
from typing import Optional
try:
    from google.cloud import texttospeech
    CLOUD_TTS_AVAILABLE = True
except ImportError:
    CLOUD_TTS_AVAILABLE = False

try:
    import pygame
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False

try:
    import pyttsx3
    PYTTSX3_AVAILABLE = True
except ImportError:
    PYTTSX3_AVAILABLE = False


class TextToSpeech:
    """Handles text-to-speech conversion and audio playback."""
    
    def __init__(
        self,
        language_code: str = "en-US",
        voice_name: str = "en-US-Neural2-C",
        speaking_rate: float = 1.0,
        pitch: float = 0.0,
        volume_gain_db: float = 0.0
    ):
        """
        Initialize Text-to-Speech engine.
        
        Args:
            language_code: Language code (e.g., 'en-US', 'en-GB')
            voice_name: Voice name (e.g., 'en-US-Neural2-C' for female, 'en-US-Neural2-D' for male)
            speaking_rate: Speaking rate (0.25 to 4.0, default 1.0)
            pitch: Voice pitch (-20.0 to 20.0, default 0.0)
            volume_gain_db: Volume gain in dB (-96.0 to 16.0, default 0.0)
        """
        self.logger = logging.getLogger(__name__)
        self.language_code = language_code
        self.voice_name = voice_name
        self.speaking_rate = speaking_rate
        self.pitch = pitch
        self.volume_gain_db = volume_gain_db
        self.use_cloud_tts = False
        self.client = None
        self.pyttsx3_engine = None
        
        # Try to initialize Google Cloud TTS first
        try:
            if CLOUD_TTS_AVAILABLE and PYGAME_AVAILABLE:
                # Only initialize cloud TTS if credentials are available
                if os.getenv('GOOGLE_APPLICATION_CREDENTIALS'):
                    self._init_cloud_tts()
                else:
                    self.logger.info("Google Cloud credentials not found, using fallback")
                if self.client:
                    self.use_cloud_tts = True
                    self._init_audio()
                    return
        except Exception as e:
            self.logger.warning(f"Cloud TTS initialization failed: {e}")
        
        # Fallback to pyttsx3
        if PYTTSX3_AVAILABLE:
            self._init_pyttsx3()
        else:
            self.logger.error("No TTS engine available. Install pyttsx3 or configure Cloud TTS.")
            raise RuntimeError("No TTS engine available")
    
    def _init_cloud_tts(self):
        """Initialize Google Cloud Text-to-Speech client."""
        try:
            # Get API key from environment
            api_key = os.getenv('GEMINI_API_KEY')
            if api_key:
                # Try with API key
                self.client = texttospeech.TextToSpeechClient(
                    client_options={"api_key": api_key}
                )
            else:
                # Try to use default credentials
                self.client = texttospeech.TextToSpeechClient()
            
            self.logger.info("Initialized Google Cloud Text-to-Speech")
        except Exception as e:
            self.logger.warning(f"Failed to initialize Cloud TTS: {e}")
            self.client = None
    
    def _init_pyttsx3(self):
        """Initialize pyttsx3 TTS engine as fallback."""
        try:
            self.pyttsx3_engine = pyttsx3.init()
            
            # Set properties
            rate = int(self.speaking_rate * 150)  # Convert to WPM
            self.pyttsx3_engine.setProperty('rate', rate)
            self.pyttsx3_engine.setProperty('volume', 1.0)
            
            self.logger.info("Initialized pyttsx3 TTS engine (fallback)")
        except Exception as e:
            self.logger.error(f"Failed to initialize pyttsx3: {e}")
            raise
    
    def _init_audio(self):
        """Initialize pygame mixer for audio playback."""
        try:
            pygame.mixer.init()
            self.logger.info("Initialized pygame mixer for audio playback")
        except Exception as e:
            self.logger.error(f"Failed to initialize audio playback: {e}")
            raise
    
    def speak(self, text: str, block: bool = True):
        """
        Convert text to speech and play through system default audio output.
        
        Args:
            text: Text to speak
            block: Whether to block until speech is complete (default True)
        
        Raises:
            ValueError: If text is empty
            RuntimeError: If TTS fails
        """
        if not text or not text.strip():
            raise ValueError("Cannot speak empty text")
        
        try:
            self.logger.info(f"Speaking: '{text[:50]}{'...' if len(text) > 50 else ''}'")
            
            # Clean text for better speech output
            clean_text = self._clean_text(text)
            
            if self.use_cloud_tts and self.client:
                try:
                    self._speak_cloud_tts(clean_text, block)
                except Exception as cloud_error:
                    # Cloud TTS failed, fallback to pyttsx3
                    self.logger.warning(f"Cloud TTS failed: {cloud_error}. Falling back to pyttsx3.")
                    if self.pyttsx3_engine is None and PYTTSX3_AVAILABLE:
                        self._init_pyttsx3()
                    if self.pyttsx3_engine:
                        self.use_cloud_tts = False  # Disable Cloud TTS for future calls
                        self._speak_pyttsx3(clean_text, block)
                    else:
                        raise RuntimeError("No TTS engine available")
            elif self.pyttsx3_engine:
                self._speak_pyttsx3(clean_text, block)
            else:
                raise RuntimeError("No TTS engine available")
            
        except Exception as e:
            self.logger.error(f"Failed to speak text: {e}")
            raise RuntimeError(f"TTS engine error: {e}")
    
    def _speak_cloud_tts(self, text: str, block: bool):
        """Speak using Google Cloud TTS."""
        # Set up the synthesis input
        synthesis_input = texttospeech.SynthesisInput(text=text)
        
        # Configure voice parameters
        voice = texttospeech.VoiceSelectionParams(
            language_code=self.language_code,
            name=self.voice_name
        )
        
        # Configure audio output
        audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3,
            speaking_rate=self.speaking_rate,
            pitch=self.pitch,
            volume_gain_db=self.volume_gain_db
        )
        
        # Perform the TTS request
        response = self.client.synthesize_speech(
            input=synthesis_input,
            voice=voice,
            audio_config=audio_config
        )
        
        # Save to temporary file and play
        with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as temp_file:
            temp_path = Path(temp_file.name)
            temp_file.write(response.audio_content)
        
        try:
            # Play audio using pygame
            pygame.mixer.music.load(str(temp_path))
            pygame.mixer.music.play()
            
            if block:
                # Wait for playback to finish
                while pygame.mixer.music.get_busy():
                    pygame.time.Clock().tick(10)
            
        finally:
            # Clean up temporary file
            try:
                if block:
                    pygame.mixer.music.unload()
                temp_path.unlink()
            except Exception as e:
                self.logger.warning(f"Failed to delete temporary file: {e}")
    
    def _speak_pyttsx3(self, text: str, block: bool):
        """Speak using pyttsx3."""
        try:
            # Reinitialize engine for each speech to avoid Windows COM threading issues
            if self.pyttsx3_engine:
                try:
                    del self.pyttsx3_engine
                except:
                    pass
            
            self.pyttsx3_engine = pyttsx3.init()
            
            # Set properties
            rate = int(self.speaking_rate * 150)  # Convert to WPM
            self.pyttsx3_engine.setProperty('rate', rate)
            self.pyttsx3_engine.setProperty('volume', 1.0)
            
            # Speak
            self.pyttsx3_engine.say(text)
            if block:
                self.pyttsx3_engine.runAndWait()
        except Exception as e:
            self.logger.error(f"pyttsx3 error: {e}")
            raise
    
    def _clean_text(self, text: str) -> str:
        """
        Clean text for better speech output.
        
        Args:
            text: Raw text
            
        Returns:
            Cleaned text suitable for TTS
        """
        # Remove excessive whitespace
        text = ' '.join(text.split())
        
        # Remove or replace characters that don't speak well
        replacements = {
            '&': 'and',
            '@': 'at',
            '#': 'number',
            '$': 'dollars',
            '%': 'percent',
            '*': '',
            '_': ' ',
            '|': ',',
            '~': '',
            '`': '',
        }
        
        for char, replacement in replacements.items():
            text = text.replace(char, replacement)
        
        # Remove markdown formatting
        text = text.replace('**', '')
        text = text.replace('__', '')
        text = text.replace('~~', '')
        
        # Clean up multiple punctuation
        while '...' in text:
            text = text.replace('...', '.')
        while '!!' in text:
            text = text.replace('!!', '!')
        while '??' in text:
            text = text.replace('??', '?')
        
        return text.strip()
    
    def set_speaking_rate(self, rate: float):
        """
        Set speaking rate.
        
        Args:
            rate: Speaking rate (0.25 to 4.0)
        """
        try:
            if not 0.25 <= rate <= 4.0:
                raise ValueError("Speaking rate must be between 0.25 and 4.0")
            
            self.speaking_rate = rate
            self.logger.info(f"Speaking rate set to {rate}")
        except Exception as e:
            self.logger.error(f"Failed to set speaking rate: {e}")
    
    def set_pitch(self, pitch: float):
        """
        Set voice pitch.
        
        Args:
            pitch: Voice pitch (-20.0 to 20.0)
        """
        try:
            if not -20.0 <= pitch <= 20.0:
                raise ValueError("Pitch must be between -20.0 and 20.0")
            
            self.pitch = pitch
            self.logger.info(f"Pitch set to {pitch}")
        except Exception as e:
            self.logger.error(f"Failed to set pitch: {e}")
    
    def set_voice(self, voice_name: str):
        """
        Set voice by name.
        
        Args:
            voice_name: Voice name (e.g., 'en-US-Neural2-C')
        """
        try:
            self.voice_name = voice_name
            self.logger.info(f"Voice set to: {voice_name}")
        except Exception as e:
            self.logger.error(f"Failed to set voice: {e}")
    
    def stop(self):
        """Stop current speech."""
        try:
            if self.use_cloud_tts and PYGAME_AVAILABLE:
                pygame.mixer.music.stop()
            elif self.pyttsx3_engine:
                self.pyttsx3_engine.stop()
            self.logger.info("Speech stopped")
        except Exception as e:
            self.logger.error(f"Failed to stop speech: {e}")
    
    def cleanup(self):
        """Cleanup TTS resources."""
        try:
            if self.use_cloud_tts and PYGAME_AVAILABLE:
                pygame.mixer.music.stop()
                pygame.mixer.quit()
            elif self.pyttsx3_engine:
                self.pyttsx3_engine.stop()
            self.logger.info("TTS engine cleaned up")
        except Exception as e:
            self.logger.warning(f"Error during TTS cleanup: {e}")