#!/usr/bin/env python3
"""
Quick Setup Script for Teacher Bot Optimizations
Installs dependencies and downloads Vosk model for wake word detection
"""

import os
import sys
import subprocess
import urllib.request
import zipfile
from pathlib import Path


def print_header(text):
    """Print formatted header."""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60 + "\n")


def install_vosk():
    """Install Vosk for wake word detection."""
    print_header("Installing Vosk")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "vosk"])
        print("✅ Vosk installed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install Vosk: {e}")
        return False


def download_vosk_model():
    """Download Vosk model for English."""
    print_header("Downloading Vosk Model")
    
    model_name = "vosk-model-small-en-us-0.15"
    model_url = f"https://alphacephei.com/vosk/models/{model_name}.zip"
    model_path = Path(model_name)
    
    if model_path.exists():
        print(f"✅ Model already exists at: {model_path}")
        return str(model_path)
    
    print(f"Downloading model from: {model_url}")
    print("This may take a few minutes (~40 MB)...")
    
    try:
        # Download model
        zip_path = "vosk_model.zip"
        # Validate URL before downloading
        if not model_url.startswith("https://alphacephei.com/vosk/models/"):
            raise ValueError("Invalid model URL")
        urllib.request.urlretrieve(model_url, zip_path)
        print("✅ Download complete!")
        
        # Extract model
        print("Extracting model...")
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall('.')
        
        # Cleanup
        os.remove(zip_path)
        print(f"✅ Model extracted to: {model_path}")
        return str(model_path)
        
    except urllib.error.URLError as e:
        print(f"❌ Network error while downloading model: {e}")
        return None
    except PermissionError as e:
        print(f"❌ Permission denied while extracting model: {e}")
    except Exception as e:
        print(f"❌ Failed to download model: {e}")
        return None


def update_env_file(model_path):
    """Update .env file with model path."""
    print_header("Updating .env File")
    
    env_path = Path(".env")
    vosk_line = f"VOSK_MODEL_PATH={model_path}\n"
    
    if env_path.exists():
        # Read existing .env
        with open(env_path, 'r') as f:
            lines = f.readlines()
        
        # Check if VOSK_MODEL_PATH already exists
        updated = False
        for i, line in enumerate(lines):
            if line.startswith("VOSK_MODEL_PATH="):
                lines[i] = vosk_line
                updated = True
                break
        
        if not updated:
            lines.append("\n" + vosk_line)
        
        # Write back
        with open(env_path, 'w') as f:
            f.writelines(lines)
        
        print(f"✅ Updated .env with: {vosk_line.strip()}")
    else:
        print("⚠️  .env file not found. Please create it manually with:")
        print(f"   {vosk_line.strip()}")


def main():
    """Main setup function."""
    print_header("Teacher Bot - Optimization Setup")
    print("This script will:")
    print("  1. Install Vosk for wake word detection")
    print("  2. Download Vosk English model (~40 MB)")
    print("  3. Update .env file with model path")
    print("\nPress Ctrl+C to cancel at any time.")
    
    input("\nPress Enter to continue...")
    
    # Install Vosk
    if not install_vosk():
        print("\n❌ Setup failed: Could not install Vosk")
        print("You can still use the bot with basic voice detection.")
        return
    
    # Download model
    model_path = download_vosk_model()
    if not model_path:
        print("\n❌ Setup incomplete: Could not download model")
        print("You can manually download from: https://alphacephei.com/vosk/models")
        return
    
    # Update .env
    update_env_file(model_path)
    
    # Success message
    print_header("Setup Complete!")
    print("✅ Wake word detection is ready!")
    print("\nTo test the optimizations, run:")
    print("  python main.py")
    print("\nThe bot will now:")
    print("  1. Listen for 'Hey Teacher' (local, no API)")
    print("  2. Transcribe your question (Gemini STT)")
    print("  3. Stream response from Teacher Bot (Gemini LLM)")
    print("  4. Speak response immediately (Google TTS)")
    print("\nExpected response time: 2-4 seconds (vs 6-9 seconds before)")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Setup cancelled by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)

```