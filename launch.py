"""Start the local application or reopen its authenticated browser session."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from urllib.parse import quote

from backend.app.config import ROOT, Settings

BASE_URL = 'http://127.0.0.1:8765'

def workspace_ready(*, legacy=False):
    # Do not make browser launch depend on Ollama or on system web proxies.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    routes = [('/api/ready', 2)]
    if legacy:
        routes.append(('/api/health', 8))
    for route, timeout in routes:
        try:
            with opener.open(BASE_URL + route, timeout=timeout) as response:
                body = json.loads(response.read(65536))
                if body.get('backend') == 'ready' and (
                    body.get('application') == 'local-ai-workspace' or (route == '/api/health' and 'tools' in body)
                ):
                    return True
        except (OSError, urllib.error.URLError, ValueError):
            continue
    return False

def port_in_use():
    try:
        with socket.create_connection(('127.0.0.1', 8765), timeout=.5):
            return True
    except OSError:
        return False

def open_workspace(url):
    try:
        if webbrowser.open(url, new=2):
            return True
    except (OSError, webbrowser.Error):
        pass
    if os.name == 'nt':
        candidates = []
        for root in (os.environ.get('ProgramFiles'), os.environ.get('ProgramFiles(x86)'), os.environ.get('LOCALAPPDATA')):
            if root:
                candidates.extend([Path(root)/'Google/Chrome/Application/chrome.exe', Path(root)/'Microsoft/Edge/Application/msedge.exe'])
        for browser in candidates:
            if not browser.is_file():
                continue
            try:
                subprocess.Popen([str(browser), '--new-window', url],
                    creationflags=subprocess.CREATE_NO_WINDOW, stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
            except OSError:
                continue
    return False

def open_when_ready(url, timeout=45):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if workspace_ready():
            if open_workspace(url):
                print('Workspace opened in your browser.', flush=True)
            else:
                print('Browser could not open. Check your default browser, then run open-browser.cmd.', flush=True)
            return
        time.sleep(.4)
    print('Browser startup timed out. Keep this window open and run open-browser.cmd to retry.', flush=True)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--open-only', action='store_true', help='Reopen the running workspace without starting another server')
    parser.add_argument('--dev', action='store_true', help='Open Vite on port 5173 while the API runs on 8765')
    args = parser.parse_args()
    if not args.dev and not args.open_only and not (ROOT / 'frontend/dist/index.html').exists():
        raise SystemExit('Build the frontend first: cd frontend, then npm run build. Or run setup.ps1.')
    settings = Settings.load()
    key = settings.prepare()
    url = ('http://127.0.0.1:5173' if args.dev else BASE_URL) + '/#key=' + quote(key)
    if args.open_only or port_in_use():
        if not workspace_ready(legacy=True):
            raise SystemExit('The workspace is not ready on port 8765. Start it using start.cmd, or check the existing server window.')
        if not args.no_browser:
            if not open_workspace(url):
                raise SystemExit('Could not open a browser. Check your Windows default browser and retry open-browser.cmd.')
            print('Opened the existing workspace. No second server was started.', flush=True)
        return
    if not args.no_browser:
        threading.Thread(target=open_when_ready, args=(url,), daemon=True).start()
    import uvicorn
    uvicorn.run('backend.app.main:app', host='127.0.0.1', port=8765, access_log=False)

if __name__ == '__main__':
    main()
