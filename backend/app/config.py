from dataclasses import dataclass
import os
from pathlib import Path
import secrets
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]

@dataclass
class Settings:
    data_dir: Path = ROOT / '.data'
    ollama_url: str = 'http://127.0.0.1:11434'
    max_steps: int = 6

    @classmethod
    def load(cls):
        return cls(Path(os.environ.get('LOCAL_AI_DATA_DIR', ROOT / '.data')),
                   os.environ.get('OLLAMA_BASE_URL', 'http://127.0.0.1:11434'))

    def prepare(self):
        parsed = urlparse(self.ollama_url)
        if parsed.scheme != 'http' or parsed.hostname not in {'127.0.0.1', 'localhost', '::1'} or parsed.username or parsed.password:
            raise ValueError('Core model endpoint must be an HTTP loopback address.')
        self.data_dir.mkdir(parents=True, exist_ok=True)
        keyfile = self.data_dir / 'owner.key'
        if not keyfile.exists():
            keyfile.write_text(secrets.token_urlsafe(32), encoding='utf-8')
            keyfile.chmod(0o600)
        return keyfile.read_text(encoding='utf-8').strip()
