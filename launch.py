"""Open the packaged dashboard and run the API on loopback."""
import importlib.util
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
import webbrowser

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
if not (ROOT / 'frontend/out/index.html').exists():
    sys.exit('Build frontend with npm ci and npm run build before starting.')
modules = ['fastapi', 'uvicorn', 'pandas', 'numpy', 'openpyxl', 'httpx']
if os.environ.get('DATABASE_URL'):
    modules.append('psycopg')
if any(importlib.util.find_spec(m) is None for m in modules):
    env = ROOT / '.venv'
    interpreter = env / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    if Path(sys.executable).resolve() == interpreter.resolve():
        sys.exit('Missing packages in the virtual environment. Reinstall requirements.txt.')
    if not interpreter.exists():
        subprocess.check_call([sys.executable, '-m', 'venv', str(env)])
    subprocess.check_call([str(interpreter), '-m', 'pip', 'install', '-r', 'requirements.txt'])
    sys.exit(subprocess.call([str(interpreter), __file__]))

import uvicorn
from api.main import app

with socket.socket() as sock:
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
url = f'http://127.0.0.1:{port}'
server = uvicorn.Server(uvicorn.Config(app, host='127.0.0.1', port=port))
def open_dashboard():
    while not server.started:
        time.sleep(.1)
    print(f'Open {url} to view LoomLens. Press Ctrl+C here to stop.', flush=True)
    webbrowser.open(url)
threading.Thread(target=open_dashboard, daemon=True).start()
server.run()

