# 🤖 JARVIS — Desktop AI Assistant

A modular, voice-controlled desktop AI assistant with local+cloud hybrid intelligence, full desktop control, and a sleek floating UI.

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![Platform](https://img.shields.io/badge/Platform-Windows-green)
![AI](https://img.shields.io/badge/AI-Ollama%20%2B%20Gemini-orange)

---

## ✨ Features

- **🧠 Hybrid AI** — Local LLM (Ollama/Mistral) + Cloud fallback (Gemini 2.5 Flash)
- **🎤 Voice Control** — Speech-to-text + text-to-speech + optional wake word
- **💻 Desktop Control** — Open/close apps, manage files, control volume, shutdown, screenshots
- **🌐 Web Automation** — Google search, open URLs, YouTube playback
- **🎨 Floating UI** — Always-on-top PyQt6 widget with JARVIS-themed dark design
- **⌨️ Global Hotkey** — `Ctrl+Shift+J` to toggle from anywhere
- **🧩 Plugin System** — Extensible with custom plugins
- **💾 Memory** — SQLite conversation history with context awareness
- **🔒 Safety** — Confirmation for critical commands, input validation, blocked patterns

---

## 📁 Project Structure

```
JARVIS/
├── main.py                 # Entry point
├── config.py               # Configuration
├── requirements.txt        # Dependencies
├── .env.example            # Environment template
├── core/                   # Command routing & validation
│   ├── event_bus.py
│   ├── command_schema.py
│   ├── command_router.py
│   └── command_validator.py
├── ai/                     # AI processing (local + cloud)
│   ├── ai_engine.py
│   ├── local_llm.py
│   ├── cloud_llm.py
│   └── classifier.py
├── voice/                  # Voice I/O
│   ├── speech_to_text.py
│   ├── text_to_speech.py
│   └── wake_word.py
├── execution/              # Desktop control
│   ├── executor.py
│   ├── app_control.py
│   ├── file_manager.py
│   ├── system_control.py
│   └── web_automation.py
├── memory/                 # Persistence
│   ├── database.py
│   └── context.py
├── ui/                     # PyQt6 interface
│   ├── main_window.py
│   ├── tray_icon.py
│   ├── styles.py
│   └── resources/
├── plugins/                # Extensible plugins
│   ├── plugin_loader.py
│   └── sample_plugin.py
└── utils/
    ├── logger.py
    └── helpers.py
```

---

## 🚀 Quick Setup

### 1. Prerequisites

- **Python 3.11+**
- **Ollama** (for local AI): [Install Ollama](https://ollama.com/)

### 2. Install Dependencies

```bash
cd JARVIS
pip install -r requirements.txt
```

> **Note:** PyAudio on Windows may need: `pip install pipwin && pipwin install pyaudio`

### 3. Configure Environment

```bash
# Copy the template
copy .env.example .env

# Edit .env and add your keys:
# - GEMINI_API_KEY (optional, for cloud AI fallback)
# - PORCUPINE_ACCESS_KEY (optional, for wake word detection)
```

### 4. Set Up Ollama (Local AI)

```bash
# Pull the model
ollama pull mistral

# Verify it's running
ollama list
```

### 5. Run JARVIS

```bash
python main.py
```

---

## 🎮 Usage

| Action | Method |
|---|---|
| **Toggle assistant** | `Ctrl+Shift+J` or click floating button |
| **Text command** | Type in the chat input |
| **Voice command** | Click 🎤 microphone button |
| **Wake word** | Say "Hey Jarvis" (requires Porcupine) |

### Example Commands

| Say / Type | Action |
|---|---|
| "Open Chrome" | Launches Google Chrome |
| "Close Notepad" | Closes Notepad |
| "What time is it?" | Shows current time |
| "Take a screenshot" | Saves screenshot to Desktop |
| "Set volume to 50" | Sets system volume to 50% |
| "Search for Python tutorials" | Opens Google search |
| "Play lo-fi music on YouTube" | Opens YouTube search |
| "Shutdown computer" | Asks for confirmation, then shuts down |
| "Tell me a joke" | Tells a random joke (plugin) |

---

## 🔌 Creating Plugins

Create a `.py` file in the `plugins/` directory:

```python
from core.command_schema import Command, CommandResult

def my_custom_action(command: Command) -> CommandResult:
    return CommandResult(True, "Custom action executed!")

def register(registry):
    registry.register("my_action", my_custom_action, "My custom action")
```

---

## ⚙️ Configuration

Edit `config.py` or `.env` to customize:

| Setting | Default | Description |
|---|---|---|
| `OLLAMA_MODEL` | `mistral` | Local LLM model |
| `GLOBAL_HOTKEY` | `ctrl+shift+j` | Activation shortcut |
| `TTS_RATE` | `175` | Speech speed |
| `TTS_VOLUME` | `0.9` | Speech volume |

---

## 🔒 Security

- **Confirmation required** for: shutdown, restart, delete, kill process
- **Blocked actions**: format drive, edit registry, disable firewall
- **Path validation**: File operations restricted to user directories
- **Pattern detection**: Dangerous command patterns are blocked

---

## 📄 License

MIT License — See [LICENSE](LICENSE) for details.
