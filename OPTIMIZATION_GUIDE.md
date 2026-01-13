# Teacher Bot Optimization Guide

## Performance Improvements

This guide documents the optimizations made to reduce response time and add wake word functionality.

### Original Problem
The bot was slow due to **3 sequential API calls**:
1. **Speech-to-Text (STT)** - Gemini API (~1-2 seconds)
2. **LLM Response** - Gemini API (~2-4 seconds)
3. **Text-to-Speech (TTS)** - Google Cloud TTS (~1-2 seconds)

**Total response time: 4-8 seconds** ⏱️

---

## Optimizations Implemented ✨

### 1. Wake Word Detection ("Hey Teacher")
- **Added**: Local wake word detection using Vosk (offline speech recognition)
- **Benefit**: No API call until wake word is detected
- **Impact**: Saves API costs and only processes when user says "Hey Teacher"

**How it works:**
- Continuously listens for "Hey Teacher" using local processing
- Once detected, activates full STT transcription
- Falls back to simple voice activity detection if Vosk is not installed

### 2. Streaming LLM Responses
- **Added**: `get_response_stream()` method in LLMClient
- **Benefit**: Start speaking as soon as first sentence arrives from LLM
- **Impact**: Perceived response time reduced by ~2-3 seconds

**How it works:**
- LLM streams response in chunks
- TTS starts speaking after receiving first complete sentence
- User hears response faster even though total processing time is similar

### 3. Teacher Bot Persona
- **Updated**: System prompt optimized for educational explanations
- **Benefit**: Better suited for explaining topics and answering student doubts
- **Features**:
  - Patient and knowledgeable tone
  - Clear explanations with examples
  - Breaks down complex concepts
  - Concise 2-4 sentence responses

### 4. Optimized Recording Duration
- **Changed**: Recording duration from 3 to 4 seconds
- **Benefit**: Allows for complete questions without cutting off
- **Impact**: Better transcription accuracy for longer questions

---

## Installation & Setup

### Required Dependencies

```bash
# Install core dependencies
pip install -r requirements.txt

# Install Vosk for wake word detection (optional but recommended)
pip install vosk
```

### Download Vosk Model (for accurate wake word detection)

```bash
# Download a small English model
wget https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
unzip vosk-model-small-en-us-0.15.zip

# Or download via Python
python -c "
import urllib.request
import zipfile
url = 'https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip'
urllib.request.urlretrieve(url, 'model.zip')
with zipfile.ZipFile('model.zip', 'r') as zip_ref:
    zip_ref.extractall('.')
"
```

### Environment Variables

Set the Vosk model path in your `.env` file (optional):
```bash
VOSK_MODEL_PATH=vosk-model-small-en-us-0.15
```

---

## Performance Comparison

### Before Optimization
```
User speaks → [Wait 3s] → STT → [Wait 2-4s] → LLM → [Wait 1-2s] → TTS → Hear response
Total: 6-9 seconds
```

### After Optimization
```
Wake word detection (local, continuous)
  ↓ "Hey Teacher" detected
User speaks → [Wait 4s] → STT → LLM streaming starts → TTS starts immediately → Hear response
                                   └─ (Concurrent processing)
Total perceived time: 2-4 seconds ⚡
```

**Improvements:**
- ✅ **Wake word**: Only processes when "Hey Teacher" is said
- ✅ **Streaming**: User hears response 2-3 seconds faster
- ✅ **Better persona**: Optimized for teaching and explanations
- ✅ **API cost savings**: No unnecessary STT calls without wake word

---

## Usage

### Basic Usage
```bash
python main.py
```

### Expected Flow
1. Bot says: "Hello! I'm your Teacher Bot. Say 'Hey Teacher' followed by your question..."
2. **You say**: "Hey Teacher"
3. Bot: "Wake word detected! Listening for your question..."
4. **You say**: "Explain photosynthesis"
5. Bot: Streams response and speaks immediately

### Example Questions
- "Hey Teacher, explain quantum mechanics"
- "Hey Teacher, how does the internet work?"
- "Hey Teacher, what is machine learning?"
- "Hey Teacher, explain the water cycle"

---

## Troubleshooting

### Wake Word Not Detected
If Vosk is not installed or model is missing:
- The system falls back to simple voice activity detection
- Any voice will activate the bot (not just "Hey Teacher")
- Install Vosk and download a model for accurate detection

### Response Still Slow
- Check internet connection (all APIs require internet)
- Try using a smaller Gemini model: `gemini-2.0-flash-exp`
- Reduce `max_output_tokens` in streaming config
- Consider local TTS engines (pyttsx3 fallback is available)

### Audio Issues
- Ensure USB microphone is connected
- Check Bluetooth speaker connection
- Test with: `python test_setup.py`

---

## Technical Details

### New File: `wake_word_detector.py`
- Implements `WakeWordDetector` class
- Uses Vosk for offline speech recognition
- Falls back to energy-based detection
- Configurable wake word phrase

### Modified Files

#### `main.py`
- Added wake word detection loop
- Implemented streaming response handling
- Updated greeting message for teacher bot

#### `llm_client.py`
- Added `get_response_stream()` method
- Updated system prompt for teacher persona
- Streaming yields chunks as they arrive

#### `speech_to_text.py`
- Increased duration from 3 to 4 seconds
- Better for complete questions

#### `requirements.txt`
- Added `vosk>=0.3.45` for wake word detection

---

## Future Improvements

Potential optimizations for even better performance:

1. **Local TTS**: Use pyttsx3 for instant speech (no API call)
   - Trade-off: Lower voice quality

2. **Edge LLM**: Run smaller LLM locally
   - Trade-off: Lower response quality

3. **Parallel Processing**: Process wake word and ambient sound simultaneously
   - Requires more CPU/memory

4. **Caching**: Cache common educational explanations
   - Instant responses for repeated questions

5. **Voice Activity Detection**: Dynamic recording duration
   - Stops recording when user finishes speaking
   - Could save 1-2 seconds

---

## Credits

- **Vosk**: Offline speech recognition (https://alphacephei.com/vosk/)
- **Google Gemini**: LLM and STT
- **Google Cloud TTS**: Text-to-Speech

---

## License

Same as main project.
