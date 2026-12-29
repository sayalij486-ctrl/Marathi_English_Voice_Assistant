# बोल. — Marathi–English Voice to Action Assistant

A beginner-friendly Python + Streamlit prototype. It supports voice capture, speech-to-text, simple Marathi/English command rules, spoken responses, and local SQLite storage.

## Current features
- Responsive browser interface for laptop and mobile.
- Voice recording through the browser microphone.
- Marathi (`mr-IN`) or Indian English (`en-IN`) speech recognition.
- Type commands if microphone access is unavailable.
- Add and view tasks, notes, and expenses.
- Complete tasks from the task list.
- Local SQLite database (`data/bol_data.db`).

## Requirements
- Windows 10/11, macOS, or Linux
- Python 3.10 or newer
- Internet connection for package installation, Google speech recognition, and gTTS voice playback
- Microphone permission in your browser for voice recording

## Run on Windows (PowerShell)
Open this project folder in VS Code, then run one command at a time:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks activation, run this once in the same terminal:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```
Then activate the environment again:
```powershell
.\venv\Scripts\Activate.ps1
```

## Run on macOS / Linux
```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Streamlit will show a local URL, usually `http://localhost:8501`. To use on your phone, connect the phone and laptop to the same Wi-Fi and run:
```powershell
streamlit run app.py --server.address 0.0.0.0
```
Then open the Network URL shown by Streamlit on your phone. Some networks may block local access.

## Example commands
- `Add task finish my assignment`
- `Task add kar: उद्या पुस्तक आणायचं`
- `Note save कर: project idea voice assistant`
- `Expense add कर: 250 groceries`
- `Show my tasks`
- `आजचे खर्च दाखव`

## Important limitations of this first version
- Command understanding is rule-based, not a full conversational AI model yet.
- Marathi and English are selectable recognition modes. Natural mixed-language recognition may vary by accent and speech service.
- Speech recognition and text-to-speech require internet.
- Voice response currently uses a Marathi TTS voice; typed and recognized text responses are always displayed.
- This prototype does not send messages, open private files, or perform external actions. Add confirmation and permissions before connecting such actions.
- SQLite stores data on the machine running the app. For a public deployment, configure persistent storage and authentication before using real personal data.

## Project structure
```text
Marathi_English_Voice_Assistant/
├── app.py
├── assistant_core.py
├── voice_engine.py
├── requirements.txt
├── README.md
└── data/
```

## Next development stages
1. Improve mixed Marathi-English command understanding.
2. Add reminders with scheduled notifications.
3. Add a proper AI intent layer.
4. Add login and user-specific data.
5. Deploy to a cloud host with persistent database storage.
