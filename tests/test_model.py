import json
import httpx
import pytest
from backend.app import model as module
from backend.app.model import ModelError, OllamaAdapter

def mock_client(monkeypatch, handler):
    real = httpx.AsyncClient
    monkeypatch.setattr(module.httpx, 'AsyncClient', lambda **kwargs: real(transport=httpx.MockTransport(handler), **kwargs))

async def noop(text): pass

@pytest.mark.asyncio
async def test_remote_model_rejected_before_conversation_is_sent(monkeypatch):
    requests = []
    def handler(request):
        requests.append(request)
        assert request.url.path == '/api/show'
        assert 'private example' not in request.content.decode()
        return httpx.Response(200, json={'remote_host': 'https://remote.invalid', 'model_info': {'anything': 1}})
    mock_client(monkeypatch, handler)
    with pytest.raises(ModelError, match='local model'):
        await OllamaAdapter('http://127.0.0.1:11434').chat('renamed', [{'role': 'user', 'content': 'private example'}], [], noop)
    assert len(requests) == 1

@pytest.mark.asyncio
async def test_stream_assembly(monkeypatch):
    def handler(request):
        if request.url.path == '/api/show':
            return httpx.Response(200, json={'model_info': {'general.architecture': 'test'}, 'capabilities': ['completion', 'tools']})
        body = json.loads(request.content)
        assert body['stream'] and body['think'] is False
        parts = [{'message': {'content': 'Hello '}}, {'message': {'content': 'there'}, 'done': True}]
        return httpx.Response(200, text='\n'.join(json.dumps(p) for p in parts))
    mock_client(monkeypatch, handler)
    deltas = []
    async def record(text): deltas.append(text)
    result = await OllamaAdapter('http://127.0.0.1:11434').chat('test-local', [], [], record)
    assert result['content'] == 'Hello there' and deltas == ['Hello ', 'there']

@pytest.mark.asyncio
async def test_cloud_entries_not_offered_as_local_models(monkeypatch):
    mock_client(monkeypatch, lambda request: httpx.Response(200, json={'models': [
        {'name': 'good', 'size': 100}, {'name': 'large:cloud', 'size': 100},
        {'name': 'remote-alias', 'size': 100, 'remote_model': 'remote'}, {'name': 'empty', 'size': 0}]}))
    assert [m['name'] for m in (await OllamaAdapter('http://127.0.0.1:11434').models())['models']] == ['good']

@pytest.mark.asyncio
async def test_incomplete_stream_is_not_claimed_as_finished(monkeypatch):
    def handler(request):
        if request.url.path == '/api/show':
            return httpx.Response(200, json={'model_info': {'architecture': 'test'}, 'capabilities': ['completion']})
        return httpx.Response(200, text=json.dumps({'message': {'content': 'Partial answer'}}))
    mock_client(monkeypatch, handler)
    with pytest.raises(ModelError, match='ended early'):
        await OllamaAdapter('http://127.0.0.1:11434').chat('local', [], [], noop)
