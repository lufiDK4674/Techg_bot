"""
Test script to verify Google Gemini API connection
"""

import os
from dotenv import load_dotenv

def test_gemini_api():
    """Test Google Gemini API connection."""
    
    # Load environment variables
    load_dotenv()
    
    api_key = os.getenv('GEMINI_API_KEY')
    
    if not api_key:
        print("❌ ERROR: GEMINI_API_KEY not found in .env file")
        return False
    
    if not isinstance(api_key, str) or len(api_key.strip()) == 0:
        print("❌ ERROR: GEMINI_API_KEY not found in .env file")
        print("Please add your Gemini API key to .env:")
        print("GEMINI_API_KEY=your_api_key_here")
        print("\nGet your API key at: https://aistudio.google.com/apikey")
        return False
    
    print(f"✓ API Key found: {api_key[:10]}...{api_key[-4:]}")
    print("\nTesting Gemini API connection...")
    
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        print("\n❌ ERROR: google-genai package not installed")
        print("Install it with: uv add google-genai")
        return False
    
    try:
        # Configure the client
        client = genai.Client(api_key=api_key)
        
        print("Sending test prompt to Gemini...")
        
        # Use gemini-2.0-flash-exp model (latest available)
        response = client.models.generate_content(
            model='gemini-2.0-flash-exp',
            contents='Say "Hello from Gemini!" in exactly 3 words'
        )
        
        print("\n✅ SUCCESS! Gemini API is working!")
        print(f"\nResponse: {response.text}")
        print(f"\nModel used: gemini-2.0-flash-exp")
        
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR: Failed to connect to Gemini API")
        # Don't expose internal error details in production
        if os.getenv('DEBUG_MODE', '').lower() == 'true':
            print(f"Error details: {e}")
        print(f"Error: {e}")
        print("\nTrying to list available models...")
        
        try:
            client = genai.Client(api_key=api_key)
            models = client.models.list()
            print("\nAvailable models:")
            for model in models:
                if hasattr(model, 'name'):
                    print(f"  - {model.name}")
        except:
            pass
        
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("GOOGLE GEMINI API TEST")
    print("=" * 60)
    print()
    
    success = test_gemini_api()
    
    print()
    print("=" * 60)
    if success:
        print("✅ Test completed successfully!")
    else:
        print("❌ Test failed. Please check the errors above.")
    print("=" * 60)
```