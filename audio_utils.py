"""
Audio Utils Module
Utilities for audio device detection and management
"""

import logging
import subprocess
from typing import Optional, List, Dict
import sounddevice as sd


class AudioUtils:
    """Utility class for audio device detection and management."""
    
    def __init__(self):
        """Initialize audio utilities."""
        self.logger = logging.getLogger(__name__)
    
    def list_audio_devices(self) -> List[Dict]:
        """
        List all available audio devices.
        
        Returns:
            List of audio device information dicts
        """
        try:
            devices = sd.query_devices()
            self.logger.debug(f"Found {len(devices)} audio devices")
            return devices
        except Exception as e:
            self.logger.error(f"Failed to query audio devices: {e}")
            return []
    
    def get_default_input_device(self) -> Optional[Dict]:
        """
        Get default input (microphone) device.
        
        Returns:
            Device info dict, or None if not found
        """
        try:
            device_id = sd.default.device[0]  # Input device
            if device_id is None or device_id < 0:
                return None
            
            devices = sd.query_devices()
            if device_id < len(devices):
                return devices[device_id]
            return None
        except (Exception, IndexError) as e:
            self.logger.error(f"Failed to get default input device: {e}")
            return None
    
    def get_default_output_device(self) -> Optional[Dict]:
        """
        Get default output (speaker) device.
        
        Returns:
            Device info dict, or None if not found
        """
        try:
            device_id = sd.default.device[1]  # Output device
            if device_id is None or device_id < 0 or not isinstance(device_id, int):
                return None
            
            devices = sd.query_devices()
            if device_id < len(devices):
                return devices[device_id]
            return None
        except Exception as e:
            self.logger.error(f"Failed to get default output device: {e}")
            return None
    
    def check_microphone_available(self) -> bool:
        """
        Check if a microphone (input device) is available.
        
        Returns:
            True if microphone is available, False otherwise
        """
        try:
            input_device = self.get_default_input_device()
            
            if input_device is None:
                self.logger.error("No default input device found")
                return False
            
            # Check if device has input channels
            if input_device.get('max_input_channels', 0) <= 0:
                self.logger.error(f"Device '{input_device['name']}' has no input channels")
                return False
            
            self.logger.info(f"Microphone found: {input_device['name']}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error checking microphone availability: {e}")
            return False
    
    def check_audio_output_available(self) -> bool:
        """
        Check if audio output (speaker) is available.
        
        Returns:
            True if audio output is available, False otherwise
        """
        try:
            output_device = self.get_default_output_device()
            
            if output_device is None:
                self.logger.warning("No default output device found")
                return False
            
            # Check if device has output channels
            if output_device.get('max_output_channels', 0) <= 0:
                self.logger.warning(f"Device '{output_device['name']}' has no output channels")
                return False
            
            self.logger.info(f"Audio output found: {output_device['name']}")
            return True
            
        except Exception as e:
            self.logger.warning(f"Error checking audio output availability: {e}")
            return False
    
    def check_bluetooth_speaker_connected(self) -> bool:
        """
        Check if a Bluetooth speaker is connected (Linux/Raspberry Pi only).
        Uses pactl to check PulseAudio/PipeWire sinks.
        
        Returns:
            True if Bluetooth speaker detected, False otherwise
        """
        try:
            # Try to run pactl to list sinks
            result = subprocess.run(
                ['pactl', 'list', 'short', 'sinks'],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode != 0:
                self.logger.debug("pactl not available or failed")
                return False
            
            # Check if any sink contains "bluez" (Bluetooth indicator)
            output = result.stdout.lower()
            bluetooth_connected = 'bluez' in output or 'bluetooth' in output
            
            if bluetooth_connected:
                self.logger.info("Bluetooth audio sink detected")
            else:
                self.logger.debug("No Bluetooth audio sink detected")
            
            return bluetooth_connected
            
        except FileNotFoundError:
            self.logger.debug("pactl command not found (not on Linux/PulseAudio system)")
            return False
        except subprocess.TimeoutExpired:
            self.logger.warning("pactl command timed out")
            return False
        except Exception as e:
            self.logger.debug(f"Error checking Bluetooth speaker: {e}")
            return False
    
    def get_pulseaudio_default_sink(self) -> Optional[str]:
        """
        Get default PulseAudio/PipeWire sink name.
        
        Returns:
            Sink name, or None if not available
        """
        try:
            result = subprocess.run(
                ['pactl', 'get-default-sink'],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0:
                sink_name = result.stdout.strip()
                self.logger.debug(f"Default sink: {sink_name}")
                return sink_name
            return None
            
        except Exception as e:
            self.logger.debug(f"Could not get default sink: {e}")
            return None
    
    def print_audio_device_info(self):
        """Print detailed audio device information for debugging."""
        try:
            self.logger.info("=" * 60)
            self.logger.info("AUDIO DEVICE INFORMATION")
            self.logger.info("=" * 60)
            
            # List all devices
            devices = self.list_audio_devices()
            self.logger.info(f"\nTotal devices: {len(devices)}")
            
            for i, device in enumerate(devices):
                self.logger.info(f"\n[{i}] {device['name']}")
                self.logger.info(f"    Input channels: {device.get('max_input_channels', 0)}")
                self.logger.info(f"    Output channels: {device.get('max_output_channels', 0)}")
                self.logger.info(f"    Sample rate: {device.get('default_samplerate', 'N/A')} Hz")
            
            # Default devices
            self.logger.info("\n" + "=" * 60)
            input_device = self.get_default_input_device()
            if input_device:
                self.logger.info(f"Default INPUT: {input_device['name']}")
            else:
                self.logger.info("Default INPUT: None")
            
            output_device = self.get_default_output_device()
            if output_device:
                self.logger.info(f"Default OUTPUT: {output_device['name']}")
            else:
                self.logger.info("Default OUTPUT: None")
            
            # Bluetooth check
            if self.check_bluetooth_speaker_connected():
                self.logger.info("Bluetooth speaker: Connected")
            else:
                self.logger.info("Bluetooth speaker: Not detected")
            
            # PulseAudio sink
            sink = self.get_pulseaudio_default_sink()
            if sink:
                self.logger.info(f"PulseAudio sink: {sink}")
            
            self.logger.info("=" * 60)
            
        except Exception as e:
            self.logger.error(f"Error printing audio device info: {e}")