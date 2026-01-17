"""
Wake Word Detector Module
Local wake word detection for "Hey Teacher" to reduce API calls
"""

import os
import logging
import numpy as np
import sounddevice as sd
from typing import Optional
import tempfile
import wave
from pathlib import Path


class WakeWordDetector:
    """Lightweight wake word detector using local processing."""
    
    def __init__(
        self,
        wake_word: str = "hey teacher",
        sample_rate: int = 8000,
        channels: int = 1,
        chunk_duration: float = 1.5,
        silence_threshold: float = 0.01
    ):
        """
        Initialize wake word detector.
        
        Args:
            wake_word: The wake word phrase to detect
            sample_rate: Audio sample rate in Hz
            channels: Number of audio channels (1 for mono)
            chunk_duration: Duration of audio chunks to process
            silence_threshold: RMS threshold below which audio is considered silence
        """
        self.logger = logging.getLogger(__name__)
        self.wake_word = wake_word.lower()
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_duration = chunk_duration
        self.silence_threshold = silence_threshold
        
        # Try to use vosk for offline speech recognition
        self.recognizer = None
        self._init_recognizer()
    
    def _init_recognizer(self):
        """Initialize offline speech recognizer."""
        try:
            import vosk
            import json
            
            # Try to find vosk model
            model_path = os.getenv('VOSK_MODEL_PATH', 'vosk-model-small-en-us-0.15')
            
            # Validate model path
            model_path_obj = Path(model_path)
            if not model_path_obj.is_absolute():
                model_path_obj = Path.cwd() / model_path_obj
            
            if not model_path_obj.exists():
                self.logger.warning(
                    f"Vosk model not found at {model_path}. "
                    "Wake word detection will use basic audio energy detection. "
                    "For better accuracy, download a model from https://alphacephei.com/vosk/models"
                )
                return
            
            model = vosk.Model(model_path)
            self.recognizer = vosk.KaldiRecognizer(model, self.sample_rate)
            self.recognizer.SetWords(True)
            self.logger.info(f"Initialized Vosk wake word detector with wake word: '{self.wake_word}'")
            
        except ImportError:
            self.logger.warning(
                "Vosk not installed. Wake word detection will use basic audio energy detection. "
                "For better accuracy: pip install vosk"
            )
        except Exception as e:
            self.logger.warning(f"Failed to initialize Vosk: {e}. Using basic detection.")
    
    def _detect_voice_activity(self, audio_data: np.ndarray) -> bool:
        """
        Detect if audio contains voice activity.
        
        Args:
            audio_data: Audio data as numpy array
            
        Returns:
            True if voice activity detected, False otherwise
        """
        rms = np.sqrt(np.mean(audio_data**2))
        return rms > self.silence_threshold
    
    def _check_wake_word_vosk(self, audio_data: np.ndarray) -> bool:
        """
        Check for wake word using Vosk offline recognition.
        
        Args:
            audio_data: Audio data as numpy array
            
        Returns:
            True if wake word detected, False otherwise
        """
        try:
            import json
            
            # Convert float32 to int16 for vosk
            audio_int16 = (audio_data * 32767).astype(np.int16)
            audio_bytes = audio_int16.tobytes()
            
            # Process audio
            if self.recognizer.AcceptWaveform(audio_bytes):
                result = json.loads(self.recognizer.Result())
                text = result.get('text', '').lower()
                
                if self.wake_word in text:
                    self.logger.info(f"Wake word detected: '{text}'")
                    return True
            else:
                # Partial result
                partial = json.loads(self.recognizer.PartialResult())
                text = partial.get('partial', '').lower()
                
                if self.wake_word in text:
                    self.logger.info(f"Wake word detected (partial): '{text}'")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error in Vosk recognition: {e}")
            return False
    
    def listen_for_wake_word(self, timeout: float = 30.0) -> bool:
        """
        Listen continuously for the wake word.
        
        Args:
            timeout: Maximum time to listen in seconds (default: 30)
            
        Returns:
            True if wake word detected, False if timeout or error
        """
        self.logger.info(f"Listening for wake word '{self.wake_word}'...")
        
        try:
            # If we have Vosk, use it
            if self.recognizer:
                return self._listen_with_vosk(timeout)
            else:
                # Fallback to basic energy detection
                return self._listen_with_energy(timeout)
                
        except Exception as e:
            self.logger.error(f"Error listening for wake word: {e}")
            return False
    
    def _listen_with_vosk(self, timeout: float) -> bool:
        """Listen for wake word using Vosk recognition."""
        chunk_samples = int(self.chunk_duration * self.sample_rate)
        max_chunks = int(timeout / self.chunk_duration)
        
        for i in range(max_chunks):
            try:
                # Record audio chunk
                audio_data = sd.rec(
                    chunk_samples,
                    samplerate=self.sample_rate,
                    channels=self.channels,
                    dtype='float32'
                )
                sd.wait()
                
                # Skip if silence
                if not self._detect_voice_activity(audio_data):
                    continue
                
                # Check for wake word
                if self._check_wake_word_vosk(audio_data):
                    return True
                    
            except KeyboardInterrupt:
                raise
            except Exception as e:
                self.logger.error(f"Error processing audio chunk: {e}")
                continue
        
        self.logger.info("Wake word not detected within timeout")
        return False
    
    def _listen_with_energy(self, timeout: float) -> bool:
        """
        Fallback: Listen for any voice activity (no specific wake word).
        This is a simple energy-based detection.
        """
        self.logger.info("Using simple voice activity detection (no wake word verification)")
        
        chunk_samples = int(self.chunk_duration * self.sample_rate)
        max_chunks = int(timeout / self.chunk_duration)
        
        for i in range(max_chunks):
            try:
                # Record audio chunk
                audio_data = sd.rec(
                    chunk_samples,
                    samplerate=self.sample_rate,
                    channels=self.channels,
                    dtype='float32'
                )
                sd.wait()
                
                # Check for voice activity
                if self._detect_voice_activity(audio_data):
                    self.logger.info("Voice activity detected")
                    return True
                    
            except KeyboardInterrupt:
                raise
            except Exception as e:
                self.logger.error(f"Error processing audio chunk: {e}")
                continue
        
        self.logger.info("No voice activity detected within timeout")
        return False
    
    def quick_check(self) -> bool:
        """
        Quick wake word check (1-2 seconds).
        
        Returns:
            True if wake word detected, False otherwise
        """
        return self.listen_for_wake_word(timeout=2.0)

```