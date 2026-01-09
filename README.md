# Talking Robot - Raspberry Pi Edition

A production-ready conversational AI robot for Raspberry Pi that listens through a USB microphone, thinks with OpenAI's GPT, and speaks through a Bluetooth speaker.

## Features

- 🎤 **Voice Input**: Captures audio from USB microphone
- 🧠 **AI Brain**: Uses OpenAI GPT-3.5/4 for intelligent responses
- 🔊 **Voice Output**: Text-to-speech via Bluetooth speaker
- 🔄 **Continuous Loop**: Runs until interrupted (Ctrl+C)
- 📝 **Conversation Logging**: Timestamps all interactions
- 🛡️ **Error Handling**: Gracefully handles disconnections and failures
- 🎯 **Modular Design**: Clean, maintainable code structure

## Hardware Requirements

- **Raspberry Pi** (3B+, 4, or 5 recommended)
- **USB Microphone** (any standard USB mic)
- **Bluetooth Speaker** (paired and connected)
- **Internet Connection** (for OpenAI API calls)

## Software Requirements

- **Raspberry Pi OS** (Bullseye or later)
- **Python 3.9+**
- **OpenAI API Key** ([Get one here](https://platform.openai.com/api-keys))

## Installation

### 1. System Dependencies

First, install required system packages:

```bash
sudo apt-get update
sudo apt-get install -y \
    python3-pip \
    python3-dev \
    portaudio19-dev \
    pulseaudio \
    pulseaudio-utils \
    espeak \
    ffmpeg \
    libespeak1 \
    alsa-utils \
    bluez \
    bluez-tools
```

### 2. Clone or Download Project

```bash
cd ~
mkdir -p talking-robot
cd talking-robot
# Copy all project files here
```

### 3. Python Virtual Environment

Create and activate a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Python Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Note**: Installing PyTorch and Whisper on Raspberry Pi can take 15-30 minutes. For faster performance, consider using only the OpenAI Whisper API (no local model needed).

### 5. Configure Environment Variables

Copy the example environment file and add your OpenAI API key:

```bash
cp .env.example .env
nano .env
```

Edit the file and add your API key:

```
OPENAI_API_KEY=sk-your-actual-api-key-here
```

Save and exit (Ctrl+X, Y, Enter).

## Bluetooth Speaker Setup

### Pairing Your Bluetooth Speaker

1. **Put speaker in pairing mode** (consult your speaker's manual)

2. **Open Bluetooth settings**:
   ```bash
   bluetoothctl
   ```

3. **Inside bluetoothctl, run**:
   ```
   power on
   agent on
   default-agent
   scan on
   ```

4. **Wait for your speaker to appear**, note its MAC address (e.g., `XX:XX:XX:XX:XX:XX`)

5. **Pair and connect**:
   ```
   pair XX:XX:XX:XX:XX:XX
   trust XX:XX:XX:XX:XX:XX
   connect XX:XX:XX:XX:XX:XX
   ```

6. **Exit bluetoothctl**:
   ```
   exit
   ```

### Setting Bluetooth Speaker as Default Audio Output

1. **List available audio sinks**:
   ```bash
   pactl list short sinks
   ```

2. **Find your Bluetooth sink** (usually contains "bluez" in the name)

3. **Set as default**:
   ```bash
   pactl set-default-sink <sink_name>
   ```

4. **Test audio output**:
   ```bash
   speaker-test -t wav -c 2
   ```
   Press Ctrl+C to stop.

### Make Bluetooth Default Permanent

To ensure Bluetooth audio persists after reboot:

```bash
nano ~/.config/pulse/default.pa
```

Add this line (replace with your sink name):
```
set-default-sink bluez_sink.XX_XX_XX_XX_XX_XX.a2dp_sink
```

## USB Microphone Setup

### Verify Microphone Detection

1. **List audio devices**:
   ```bash
   arecord -l
   ```

2. **Test recording**:
   ```bash
   arecord -d 5 -f cd test.wav
   aplay test.wav
   ```

### Set USB Mic as Default Input

If needed, set default input device:

```bash
# List input sources
pactl list short sources

# Set default (replace with your source name)
pactl set-default-source alsa_input.usb-XXXXX
```

## Usage

### Starting the Robot

```bash
# Activate virtual environment (if not already active)
source venv/bin/activate

# Run the robot
python3 main.py
```

### Interacting with the Robot

1. **Wait for the robot to say "Listening..."**
2. **Speak your question or command** (within 5 seconds)
3. **Wait for the robot to respond**
4. **Repeat or say "goodbye"/"exit" to quit**

### Stopping the Robot

Press **Ctrl+C** or say **"goodbye"**, **"exit"**, or **"quit"**

## Configuration Options

### Speech-to-Text Mode

Choose between OpenAI Whisper API (faster) or local model (offline):

**API Mode** (recommended for Raspberry Pi):
```bash
# In .env file
WHISPER_MODE=api
```

**Local Mode** (offline, but slower on Raspberry Pi):
```bash
# In .env file
WHISPER_MODE=local
```

**Auto Mode** (uses API if key available):
```bash
# In .env file (or leave unset)
# WHISPER_MODE=
```

### Adjusting Speech Parameters

Edit in `.env` file:

```bash
RECORDING_DURATION=5       # Recording time in seconds
SPEECH_RATE=150           # Words per minute
SPEECH_VOLUME=1.0         # 0.0 to 1.0
SILENCE_THRESHOLD=0.01    # Voice detection sensitivity
```

### Changing AI Model

Edit in `.env` file:

```bash
OPENAI_MODEL=gpt-4        # Use GPT-4 instead of GPT-3.5-turbo
OPENAI_TEMPERATURE=0.7    # Response creativity (0.0-2.0)
```

## Logs

All conversations and system events are logged:

- **Conversation logs**: `logs/conversation_YYYYMMDD_HHMMSS.log`
- **System logs**: `logs/robot.log`
- **Console output**: Real-time status in terminal

## Troubleshooting

### No Microphone Detected

```bash
# Check USB connections
lsusb

# Test microphone
arecord -l
arecord -d 3 -f cd test.wav
```

### Bluetooth Speaker Not Working

```bash
# Check Bluetooth connection
bluetoothctl info XX:XX:XX:XX:XX:XX

# Restart Bluetooth service
sudo systemctl restart bluetooth

# Check audio sinks
pactl list short sinks

# Test speaker
speaker-test -t wav -c 2
```

### No Audio Output

```bash
# Check default sink
pactl get-default-sink

# Set Bluetooth as default
pactl set-default-sink bluez_sink.XX_XX_XX_XX_XX_XX.a2dp_sink

# Restart PulseAudio
pulseaudio --kill
pulseaudio --start
```

### OpenAI API Errors

- **Check API key** in `.env` file
- **Verify internet connection**: `ping api.openai.com`
- **Check API credits**: Visit OpenAI dashboard
- **Review logs** in `logs/robot.log`

### Robot Not Responding

- **Check logs** for specific errors
- **Verify all services running**:
  ```bash
  systemctl status bluetooth
  pulseaudio --check
  ```
- **Test components individually** (see Testing section)

## Testing Components

### Test Speech-to-Text

```python
python3 -c "
from speech_to_text import SpeechToText
stt = SpeechToText()
print('Say something...')
text = stt.listen_and_transcribe()
print(f'You said: {text}')
"
```

### Test Text-to-Speech

```python
python3 -c "
from text_to_speech import TextToSpeech
tts = TextToSpeech()
tts.speak('Hello, I am your talking robot!')
"
```

### Test Audio Utils

```python
python3 -c "
from audio_utils import AudioUtils
audio = AudioUtils()
audio.print_audio_device_info()
"
```

### Test OpenAI Connection

```python
python3 -c "
from llm_client import LLMClient
llm = LLMClient()
response = llm.get_response('Hello, who are you?')
print(f'Response: {response}')
"
```

## Performance Optimization

### For Raspberry Pi 3/4

- **Use OpenAI Whisper API** instead of local model
- **Limit recording duration** to 5 seconds
- **Use GPT-3.5-turbo** instead of GPT-4
- **Consider faster-whisper** package for local STT

### Reduce Startup Time

Skip local Whisper model installation if using API:

```bash
# Install minimal requirements
pip install python-dotenv numpy sounddevice scipy openai pyttsx3
```

## Project Structure

```
talking-robot/
├── main.py                 # Main orchestration
├── speech_to_text.py       # Audio capture & STT
├── llm_client.py           # OpenAI API client
├── text_to_speech.py       # TTS engine
├── audio_utils.py          # Audio device utilities
├── requirements.txt        # Python dependencies
├── .env.example           # Environment template
├── .env                   # Your configuration (create this)
├── README.md              # This file
└── logs/                  # Auto-created log directory
    ├── robot.log
    └── conversation_*.log
```

## Auto-Start on Boot (Optional)

To run the robot automatically on Raspberry Pi boot:

1. **Create systemd service**:
   ```bash
   sudo nano /etc/systemd/system/talking-robot.service
   ```

2. **Add configuration** (adjust paths):
   ```ini
   [Unit]
   Description=Talking Robot
   After=network.target bluetooth.target pulseaudio.service

   [Service]
   Type=simple
   User=pi
   WorkingDirectory=/home/pi/talking-robot
   Environment="PATH=/home/pi/talking-robot/venv/bin"
   ExecStart=/home/pi/talking-robot/venv/bin/python3 /home/pi/talking-robot/main.py
   Restart=on-failure
   RestartSec=10

   [Install]
   WantedBy=multi-user.target
   ```

3. **Enable and start**:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable talking-robot.service
   sudo systemctl start talking-robot.service
   ```

4. **Check status**:
   ```bash
   sudo systemctl status talking-robot.service
   ```

## Security Notes

- **Never commit `.env` file** to version control
- **Protect your OpenAI API key**
- **Monitor API usage** to avoid unexpected charges
- **Use environment variables** for sensitive data

## Limitations

- **5-second recording limit** (configurable)
- **Internet required** for OpenAI API
- **English language only** (can be modified)
- **Single conversation thread** (no multi-user)

## Contributing

This is a production-ready template. Feel free to:

- Add more TTS engines (Google TTS, ElevenLabs, etc.)
- Implement wake word detection
- Add multilingual support
- Integrate with home automation
- Create custom voice commands

## License

This project is provided as-is for educational and personal use.

## Support

For issues or questions:
1. Check the **Troubleshooting** section
2. Review **logs/** directory
3. Test individual components
4. Verify hardware connections

## Credits

Built with:
- OpenAI GPT & Whisper
- pyttsx3 (offline TTS)
- sounddevice (audio I/O)
- PulseAudio/PipeWire (Raspberry Pi audio)

---

**Happy building! 🤖🎤🔊**
