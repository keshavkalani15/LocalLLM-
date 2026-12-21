import io
import json
from unittest.mock import Mock
import launch

def test_readiness_never_calls_ollama_dependent_health(monkeypatch):
    opener = Mock()
    response = Mock()
    response.__enter__ = Mock(return_value=io.BytesIO(json.dumps({'backend':'ready','application':'local-ai-workspace'}).encode()))
    response.__exit__ = Mock(return_value=False)
    opener.open.return_value = response
    monkeypatch.setattr(launch.urllib.request, 'build_opener', lambda *args: opener)
    assert launch.workspace_ready()
    assert opener.open.call_count == 1
    assert opener.open.call_args.args[0].endswith('/api/ready')

def test_existing_old_server_gets_longer_health_timeout(monkeypatch):
    class Opener:
        def __init__(self): self.calls=[]
        def open(self, url, timeout):
            self.calls.append((url, timeout))
            if url.endswith('/api/ready'): raise OSError('Old server has no readiness route')
            return io.BytesIO(b'{"backend":"ready","tools":{}}')
    opener=Opener()
    monkeypatch.setattr(launch.urllib.request, 'build_opener', lambda *args: opener)
    assert launch.workspace_ready(legacy=True)
    assert opener.calls[-1][1] == 8

def test_browser_return_value_is_checked(monkeypatch):
    monkeypatch.setattr(launch.webbrowser, 'open', lambda *args, **kwargs: True)
    assert launch.open_workspace('http://127.0.0.1:8765/')

def test_missing_readiness_is_reported(monkeypatch, capsys):
    monkeypatch.setattr(launch, 'workspace_ready', lambda: False)
    launch.open_when_ready('http://127.0.0.1:8765/', timeout=0)
    assert 'timed out' in capsys.readouterr().out
