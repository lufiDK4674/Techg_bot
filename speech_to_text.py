"""
Speech-to-Text Module
Captures audio from USB microphone and transcribes using Google Gemini
"""

import os
import logging
import numpy as np
import sounddevice as sd
import tempfile
from pathlib import Path
from typing import Optional
import wave
from google import genai
from google.genai import types


class SpeechToText:
    """Handles audio capture and speech-to-text transcription."""
    
    def __init__(
        self,
        sample_rate: int = 8000,
        channels: int = 1,
        duration: int = 4,
        silence_threshold: float = 0.01
    ):
        """
        Initialize Speech-to-Text engine.
        
        Args:
            sample_rate: Audio sample rate in Hz (8000 for faster upload)
            channels: Number of audio channels (1 for mono)
            duration: Maximum recording duration in seconds (4 for complete questions)
            silence_threshold: RMS threshold below which audio is considered silence
        """
        self.logger = logging.getLogger(__name__)
        self.sample_rate = sample_rate
        self.channels = channels
        self.duration = duration
        self.silence_threshold = silence_threshold
        
        # Initialize Gemini
        self._init_gemini()
    
    def _init_gemini(self):
        """Initialize Google Gemini API client."""
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            self.logger.error("GEMINI_API_KEY not found in environment variables")
            raise ValueError("GEMINI_API_KEY is required")
        
        if not isinstance(api_key, str) or len(api_key.strip()) == 0:
            self.logger.error("GEMINI_API_KEY not found in environment variables")
            raise ValueError("GEMINI_API_KEY is required")
        
        try:
            self.client = genai.Client(api_key=api_key)
            self.logger.info("Initialized Gemini for speech-to-text")
        except Exception as e:
            self.logger.error("Failed to initialize Gemini client due to configuration error")
            raise ValueError("Invalid Gemini API configuration") from None
        except Exception as e:
            self.logger.error(f"Failed to initialize Gemini client: {e}")
            raise
    
    def _detect_voice_activity(self, audio_data: np.ndarray) -> bool:
        """
        Detect if audio contains voice activity.
        
        Args:
            audio_data: Audio data as numpy array
            
        Returns:
            True if voice activity detected, False otherwise
        """
        # Calculate RMS (Root Mean Square) of audio
        rms = np.sqrt(np.mean(audio_data**2))
        return rms > self.silence_threshold
    
    def _record_audio(self) -> Optional[np.ndarray]:
        """
        Record audio from default input device (USB microphone).
        
        Returns:
            Audio data as numpy array, or None if recording failed
        """
        try:
            self.logger.info(f"Recording for up to {self.duration} seconds...")
            
            # Record audio
            audio_data = sd.rec(
                int(self.duration * self.sample_rate),
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype='float32'
            )
            sd.wait()  # Wait for recording to finish
            
            # Check for voice activity
            if not self._detect_voice_activity(audio_data):
                self.logger.info("No voice activity detected (silence)")
                return None
            
            return audio_data
            
        except Exception as e:
            self.logger.error(f"Failed to record audio: {e}")
            return None
    
    def _save_audio_to_wav(self, audio_data: np.ndarray, filepath: Path):
        """
        Save audio data to WAV file.
        
        Args:
            audio_data: Audio data as numpy array
            filepath: Path to save WAV file
        """
        # Convert float32 to int16
        audio_int16 = (audio_data * 32767).astype(np.int16)
        
        with wave.open(str(filepath), 'wb') as wav_file:
            wav_file.setnchannels(self.channels)
            wav_file.setsampwidth(2)  # 2 bytes for int16
            wav_file.setframerate(self.sample_rate)
            wav_file.writeframes(audio_int16.tobytes())
    
    def _transcribe_audio(self, audio_file_path: Path) -> Optional[str]:
        """
        Transcribe audio using Gemini API.
        
        Args:
            audio_file_path: Path to audio file
            
        Returns:
            Transcribed text, or None if transcription failed
        """
        try:
            # Upload audio file to Gemini
            with open(audio_file_path, 'rb') as f:
                upload_response = self.client.files.upload(
                    file=f,
                    config=types.UploadFileConfig(
                        mime_type='audio/wav',
                        display_name=audio_file_path.name
                    )
                )
            
            # Generate content with audio
            prompt = "Transcribe this audio to text. Only provide the transcription, no additional commentary."
            response = self.client.models.generate_content(
                model='gemini-2.0-flash-exp',
                contents=[prompt, upload_response],
            )
            
            text = response.text.strip()
            
            # Clean up the uploaded file
            try:
                self.client.files.delete(name=upload_response.name)
            except Exception:
                pass  # Ignore cleanup errors
            
            return text if text else None
            
        except Exception as e:
            self.logger.error(f"Gemini API transcription failed: {e}")
            return None
    
    def listen_and_transcribe(self) -> Optional[str]:
        """
        Listen for audio input and transcribe to text.
        
        Returns:
            Transcribed text, or None if no speech detected or transcription failed
        """
        # Record audio
        audio_data = self._record_audio()
        if audio_data is None:
            return None
        
        # Save to temporary WAV file
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
            temp_path = Path(temp_file.name)
        
        try:
            self._save_audio_to_wav(audio_data, temp_path)
            
            # Transcribe
            self.logger.info("Transcribing audio...")
            text = self._transcribe_audio(temp_path)
            
            if text:
                self.logger.info(f"Transcription successful: '{text}'")
            else:
                self.logger.warning("Transcription returned empty text")
            
            return text
            
        except Exception as e:
            self.logger.error(f"Error during transcription: {e}")
            return None
        finally:
            # Clean up temporary file
            try:
                temp_path.unlink()
            except Exception as e:
                self.logger.warning(f"Failed to delete temporary file: {e}")