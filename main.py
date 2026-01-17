#!/usr/bin/env python3
"""
Talking Robot - Main Entry Point
Raspberry Pi conversation robot using Bluetooth speaker output
"""

import os
import sys
import signal
import logging
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

from speech_to_text import SpeechToText
from llm_client import LLMClient
from text_to_speech import TextToSpeech
from audio_utils import AudioUtils
from wake_word_detector import WakeWordDetector


class TalkingRobot:
    """Main robot controller orchestrating the conversation loop."""
    
    def __init__(self):
        """Initialize robot components."""
        self.running = False
        self.conversation_logger = None
        self.logger = self._setup_logging()
        
        # Load environment variables
        load_dotenv()
        
        # Validate critical environment variables
        if not os.getenv('GEMINI_API_KEY'):
            self.logger.error("GEMINI_API_KEY is required. Please set it in .env file")
            sys.exit(1)
        
        # Initialize components
        try:
            self.audio_utils = AudioUtils()
            self.wake_word = WakeWordDetector(wake_word="hey teacher")
            self.stt = SpeechToText()
            self.llm = LLMClient()
            self.tts = TextToSpeech()
        except Exception as e:
            self.logger.error(f"Failed to initialize robot components: {e}")
            sys.exit(1)
    
    def _setup_logging(self) -> logging.Logger:
        """Configure logging for the application."""
        # Create logs directory if it doesn't exist
        logs_dir = Path("logs")
        logs_dir.mkdir(exist_ok=True)
        
        # Create console handler with UTF-8 encoding support
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
        
        # Create file handler with UTF-8 encoding
        file_handler = logging.FileHandler(logs_dir / 'robot.log', encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
        
        # Configure main logger
        logging.basicConfig(
            level=logging.INFO,
            handlers=[file_handler, console_handler]
        )
        
        # Setup conversation logger with UTF-8 encoding
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        conversation_file = logs_dir / f'conversation_{timestamp}.log'
        self.conversation_logger = logging.getLogger('conversation')
        self.conversation_logger.setLevel(logging.INFO)
        conv_handler = logging.FileHandler(conversation_file, encoding='utf-8')
        conv_handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
        self.conversation_logger.addHandler(conv_handler)
        
        return logging.getLogger(__name__)
    
    def _log_conversation(self, role: str, message: str):
        """Log conversation to dedicated conversation log file."""
        self.conversation_logger.info(f"{role.upper()}: {message}")
    
    def _verify_audio_setup(self) -> bool:
        """Verify audio input/output setup before starting."""
        self.logger.info("Verifying audio setup...")
        
        # Check for USB microphone
        mic_available = self.audio_utils.check_microphone_available()
        if not mic_available:
            self.logger.error("No USB microphone found!")
            self.logger.error("Please connect a USB microphone and try again.")
            return False
        
        # Check for audio output (Bluetooth speaker)
        output_available = self.audio_utils.check_audio_output_available()
        if not output_available:
            self.logger.warning("No default audio output detected!")
            self.logger.warning("Please ensure your Bluetooth speaker is connected.")
            self.logger.warning("Continuing anyway - TTS may fail if output is unavailable.")
        
        self.logger.info("Audio setup verification complete.")
        return True
    
    def _handle_shutdown(self, signum, frame):
        """Handle graceful shutdown on SIGINT/SIGTERM."""
        self.logger.info("\nShutdown signal received. Stopping robot...")
        self.running = False
    
    def start(self):
        """Start the talking robot conversation loop."""
        # Verify audio setup
        if not self._verify_audio_setup():
            self.logger.error("Audio setup verification failed. Exiting.")
            sys.exit(1)
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._handle_shutdown)
        signal.signal(signal.SIGTERM, self._handle_shutdown)
        
        self.logger.info("=" * 60)
        self.logger.info("Talking Robot Started")
        self.logger.info("=" * 60)
        self.logger.info("Speak into the microphone to start a conversation.")
        self.logger.info("Press Ctrl+C to stop the robot.")
        self.logger.info("=" * 60)
        
        # Initial greeting
        greeting = "Hello! I'm your Teacher Bot. Say 'Hey Teacher' followed by your question, and I'll explain any topic or answer your doubts."
        self.logger.info(f"Robot: {greeting}")
        self._log_conversation("assistant", greeting)
        
        try:
            self.tts.speak(greeting)
        except Exception as e:
            self.logger.error(f"Failed to speak greeting: {e}")
            self.logger.warning("Continuing without audio output...")
        
        self.running = True
        
        # Main conversation loop
        while self.running:
            try:
                # Listen for wake word first (local, no API call)
                self.logger.info("\nListening for wake word 'Hey Teacher'...")
                wake_detected = self.wake_word.listen_for_wake_word(timeout=30.0)
                
                if not wake_detected:
                    self.logger.info("No wake word detected. Continuing to listen...")
                    continue
                
                self.logger.info("Wake word detected! Listening for your question...")
                
                # Now do full transcription (API call 1: STT)
                user_text = self.stt.listen_and_transcribe()
                
                if not user_text:
                    self.logger.info("No speech detected. Please try again.")
                    continue
                
                if user_text.lower().strip() in ['exit', 'quit', 'goodbye', 'bye']:
                    self.logger.info("Exit command detected.")
                    farewell = "Goodbye! Keep learning and have a great day!"
                    self.logger.info(f"Robot: {farewell}")
                    self._log_conversation("assistant", farewell)
                    try:
                        self.tts.speak(farewell)
                    except Exception as e:
                        self.logger.error(f"Failed to speak farewell: {e}")
                    break
                
                self.logger.info(f"User: {user_text}")
                self._log_conversation("user", user_text)
                
                # Get streaming LLM response (API call 2: LLM with streaming)
                self.logger.info("Thinking...")
                
                try:
                    # Collect streaming response and start speaking early
                    full_response = ""
                    response_chunks = []
                    
                    for chunk in self.llm.get_response_stream(user_text):
                        if chunk:
                            response_chunks.append(chunk)
                            full_response += chunk
                            
                            # Start speaking when we have a complete sentence
                            if len(response_chunks) >= 3 or any(p in chunk for p in ['.', '!', '?']):
                                if response_chunks:
                                    partial_text = ''.join(response_chunks)
                                    # Speak partial response (API call 3: TTS)
                                    try:
                                        self.tts.speak(partial_text)
                                    except Exception as e:
                                        self.logger.error(f"Failed to speak partial response: {e}")
                                    response_chunks = []  # Clear spoken chunks
                    
                    # Speak any remaining text
                    if response_chunks:
                        remaining_text = ''.join(response_chunks)
                        try:
                            self.tts.speak(remaining_text)
                        except Exception as e:
                            self.logger.error(f"Failed to speak remaining response: {e}")
                    
                    if not full_response:
                        error_msg = "I'm sorry, I'm having trouble thinking right now. Please try again."
                        self.logger.error("No response from LLM")
                        self.logger.info(f"Robot: {error_msg}")
                        self._log_conversation("assistant", error_msg)
                        try:
                            self.tts.speak(error_msg)
                        except Exception as e:
                            self.logger.error(f"Failed to speak error message: {e}")
                        continue
                    
                    self.logger.info(f"Robot: {full_response}")
                    self._log_conversation("assistant", full_response)
                    
                except Exception as e:
                    self.logger.error(f"Error in streaming response: {e}")
                    # Fallback to non-streaming
                    assistant_response = self.llm.get_response(user_text)
                    
                    if not assistant_response:
                        error_msg = "I'm sorry, I'm having trouble thinking right now. Please try again."
                        self.logger.error("No response from LLM")
                        self.logger.info(f"Robot: {error_msg}")
                        self._log_conversation("assistant", error_msg)
                        try:
                            self.tts.speak(error_msg)
                        except Exception as e:
                            self.logger.error(f"Failed to speak error message: {e}")
                        continue
                    
                    self.logger.info(f"Robot: {assistant_response}")
                    self._log_conversation("assistant", assistant_response)
                    
                    # Speak response
                    try:
                        self.tts.speak(assistant_response)
                    except Exception as e:
                        self.logger.error(f"Failed to speak response: {e}")
                        self.logger.warning("Audio output failed. Check Bluetooth speaker connection.")
                
            except KeyboardInterrupt:
                self.logger.info("\nKeyboard interrupt detected.")
                break
            except Exception as e:
                self.logger.error(f"Error in main loop: {e}", exc_info=True)
                error_msg = "I encountered an error. Let me try again."
                try:
                    self.tts.speak(error_msg)
                except:
                    pass
                continue
        
        # Cleanup
        self.logger.info("=" * 60)
        self.logger.info("Talking Robot Stopped")
        self.logger.info("=" * 60)
        self.cleanup()
    
    def cleanup(self):
        """Cleanup resources before exit."""
        try:
            self.tts.cleanup()
        except Exception as e:
            self.logger.error(f"Error during cleanup: {e}")


def main():
    """Main entry point."""
    robot = TalkingRobot()
    robot.start()


if __name__ == "__main__":
    main()

```