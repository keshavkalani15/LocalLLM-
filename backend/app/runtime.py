import os
from pathlib import Path
import shutil
import subprocess
from urllib.parse import urlsplit

class RuntimeProcess:
    """Only starts a locally installed Ollama executable; never installs remote scripts."""
    def __init__(self, data_dir, base_url='http://127.0.0.1:11434'):
        self.data_dir, self.process, self.log = data_dir, None, None
        self.listen = urlsplit(base_url).netloc

    def binary(self):
        found = shutil.which('ollama')
        if found:
            return found
        if os.name == 'nt':
            for base in [os.environ.get('LOCALAPPDATA'), os.environ.get('ProgramFiles')]:
                if not base:
                    continue
                candidates = [Path(base) / 'Programs/Ollama/ollama.exe', Path(base) / 'Ollama/ollama.exe']
                for path in candidates:
                    if path.is_file(): return str(path)
        return None

    def start(self):
        binary = self.binary()
        if not binary:
            raise ValueError('Install Ollama once using the official download link, then refresh this page.')
        if self.process and self.process.poll() is None:
            return
        env = {**os.environ, 'OLLAMA_HOST': self.listen, 'OLLAMA_NO_CLOUD': '1'}
        self.log = (self.data_dir / 'ollama-runtime.log').open('ab')
        try:
            self.process = subprocess.Popen([binary, 'serve'], stdin=subprocess.DEVNULL,
                stdout=self.log, stderr=self.log, env=env,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        except OSError:
            self.log.close()
            self.log = None
            raise ValueError('Ollama could not start. Check its installation and try again.')

    def close(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try: self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=3)
        if self.log:
            self.log.close()
