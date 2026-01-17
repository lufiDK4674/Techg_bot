"""
Quick test script to verify the talking robot setup on Windows
"""

import sys
import logging

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def test_imports():
    """Test that all required modules can be imported."""
    logger.info("Testing imports...")
    try:
        import numpy
        import sounddevice
        import scipy
        import openai
        import pyttsx3
        from dotenv import load_dotenv
        logger.info("✓ All required packages imported successfully")
        return True
    except ImportError as e:
        logger.error("✗ Import failed: %s", str(e))
        return False

def test_env_file():
    """Test that .env file exists and has API key."""
    logger.info("Testing .env configuration...")
    try:
        from dotenv import load_dotenv
        import os
        
        load_dotenv()
        api_key = os.getenv('OPENAI_API_KEY')
        
        if not api_key:
            logger.error("✗ OPENAI_API_KEY not found in .env file")
            return False
        elif api_key == 'your_openai_api_key_here':
            logger.error("✗ OPENAI_API_KEY not set (still has placeholder value)")
            return False
        else:
            logger.info("✓ OPENAI_API_KEY found (starts with: %s...)", api_key[:10])
            return True
    except Exception as e:
        logger.error("✗ .env test failed: %s", str(e))
        return False

def test_audio_devices():
    """Test audio device detection."""
    logger.info("Testing audio devices...")
    try:
        import sounddevice as sd
        
        devices = sd.query_devices()
        logger.info(f"✓ Found {len(devices)} audio devices")
        
        try:
            default_input = sd.default.device[0]
            default_output = sd.default.device[1]
            # Avoid logging device names to prevent PII exposure
            logger.info("  Default input device index: %d", default_input)
            logger.info("  Default output device index: %d", default_output)
        except Exception as e:
            logger.error("✗ Audio device test failed: %s", str(e))
            return False
        
        return True
    except Exception as e:
        logger.error("✗ Audio device test failed: %s", str(e))
        return False

def test_tts():
    """Test text-to-speech engine."""
    logger.info("Testing TTS engine...")
    try:
        import pyttsx3
        engine = pyttsx3.init()
        logger.info("✓ TTS engine initialized successfully")
        
        # Get available voices
        voices = engine.getProperty('voices')
        logger.info(f"  Available voices: {len(voices)}")
        
        return True
    except Exception as e:
        logger.error(f"✗ TTS test failed: {e}")
        return False

def test_openai_connection():
    """Test OpenAI API connection."""
    logger.info("Testing OpenAI API connection...")
    try:
        from openai import OpenAI
        import os
        from dotenv import load_dotenv
        
        load_dotenv()
        api_key = os.getenv('OPENAI_API_KEY')
        
        if not api_key or api_key == 'your_openai_api_key_here':
            logger.warning("✗ Cannot test API - no valid API key configured")
            return False
        
        client = OpenAI(api_key=api_key)
        
        # Try a minimal API call
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": "Say 'test successful' in 2 words"}],
            max_tokens=10
        )
        
        result = response.choices[0].message.content
        logger.info(f"✓ OpenAI API connection successful")
        logger.info(f"  Response: {result}")
        return True
    except Exception as e:
        logger.error(f"✗ OpenAI API test failed: {e}")
        return False

def main():
    """Run all tests."""
    logger.info("=" * 60)
    logger.info("TALKING ROBOT - SYSTEM TEST")
    logger.info("=" * 60)
    
    tests = [
        ("Package Imports", test_imports),
        ("Environment Config", test_env_file),
        ("Audio Devices", test_audio_devices),
        ("TTS Engine", test_tts),
        ("OpenAI API", test_openai_connection),
    ]
    
    results = []
    for test_name, test_func in tests:
        logger.info("")
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            logger.error(f"Test '{test_name}' crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    logger.info("")
    logger.info("=" * 60)
    logger.info("TEST SUMMARY")
    logger.info("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        logger.info(f"{status}: {test_name}")
    
    logger.info("")
    logger.info(f"Results: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("")
        logger.info("✓ All tests passed! You're ready to run: python main.py")
    else:
        logger.info("")
        logger.info("✗ Some tests failed. Please check the errors above.")
    
    logger.info("=" * 60)

if __name__ == "__main__":
    main()

```