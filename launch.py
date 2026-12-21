"""Start the locally built application and open an authenticated browser session."""
import argparse
import threading
import time
import urllib.request
import webbrowser
from urllib.parse import quote

from backend.app.config import ROOT, Settings

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--dev', action='store_true', help='Open Vite on port 5173 while the API runs on 8765')
    args = parser.parse_args()
    if not args.dev and not (ROOT / 'frontend/dist/index.html').exists():
        raise SystemExit('Build the frontend first: cd frontend, then npm run build. Or run setup.ps1.')
    settings = Settings.load()
    key = settings.prepare()
    if not args.no_browser:
        def open_ready():
            for _ in range(40):
                try:
                    with urllib.request.urlopen('http://127.0.0.1:8765/api/health', timeout=2):
                        url = 'http://127.0.0.1:' + ('5173' if args.dev else '8765')
                        webbrowser.open(url + '/#key=' + quote(key))
                        return
                except Exception:
                    time.sleep(.5)
        threading.Thread(target=open_ready, daemon=True).start()
    import uvicorn
    uvicorn.run('backend.app.main:app', host='127.0.0.1', port=8765, access_log=False)

if __name__ == '__main__':
    main()
