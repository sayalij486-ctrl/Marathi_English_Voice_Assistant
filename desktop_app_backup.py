
import sys
import time
import socket
import subprocess
from pathlib import Path

import webview

if getattr(sys, "frozen", False):
    EXE_DIR = Path(sys.executable).parent
    PROJECT_DIR = EXE_DIR.parent.parent
    PYTHON_EXE = PROJECT_DIR.parent / "venv" / "Scripts" / "python.exe"
else:
    PROJECT_DIR = Path(__file__).resolve().parent
    PYTHON_EXE = Path(sys.executable)

APP_FILE = PROJECT_DIR / "app.py"
PORT = 8501
server = None


def is_running():
    sock = socket.socket()
    try:
        return sock.connect_ex(("127.0.0.1", PORT)) == 0
    finally:
        sock.close()


def start_server():
    global server

    if not APP_FILE.exists():
        raise FileNotFoundError(
            f"app.py not found: {APP_FILE}"
        )

    if not PYTHON_EXE.exists():
        raise FileNotFoundError(
            f"Python not found: {PYTHON_EXE}"
        )

    if not is_running():
        server = subprocess.Popen(
            [
                str(PYTHON_EXE),
                "-m",
                "streamlit",
                "run",
                str(APP_FILE),
                "--server.port",
                str(PORT),
                "--server.headless",
                "true",
                "--browser.gatherUsageStats",
                "false",
            ],
            cwd=str(PROJECT_DIR),
        )

    for _ in range(60):
        if is_running():
            return
        time.sleep(1)

    raise RuntimeError("SAYUDA AI could not start!")


try:
    start_server()

    webview.create_window(
        "SAYUDA AI - Personal Assistant",
        f"http://127.0.0.1:{PORT}",
        width=1200,
        height=800,
        min_size=(900, 600),
        background_color="#0B0B0B",
    )

    webview.start()

finally:
    if server and server.poll() is None:
        server.terminate()
