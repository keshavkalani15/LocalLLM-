import asyncio
import json
import httpx
import pytest
from fastapi.testclient import TestClient
from backend.app.config import Settings
from backend.app.downloads import ModelDownloads
from backend.app.hardware import inspect_hardware
from backend.app.main import create_app
from backend.app.model_catalog import recommend
from backend.app.storage import Store

def hardware(ram=16, available=8, disk=50, gpus=None):
    return {'ram_total_gb': ram, 'ram_available_gb': available, 'disk_free_gb': disk, 'gpus': gpus or []}

@pytest.mark.parametrize('ram,available,expected', [(4, 2.5, 'qwen3:0.6b'), (7.8, 4, 'qwen3:1.7b'),
    (15.8, 8, 'qwen3:4b'), (31.5, 16, 'qwen3:8b'), (8, 1, None), (None, None, None)])
def test_memory_recommendations(ram, available, expected):
    assert recommend(hardware(ram, available))['recommended_model'] == expected

def test_gpu_memory_is_not_summed_and_unknowns_are_not_fabricated():
    assert recommend(hardware(gpus=[{'free_vram_gb': 12}]))['recommended_model'] == 'qwen3:8b'
    assert recommend(hardware(8, 4, gpus=[{'free_vram_gb': 12}]))['recommended_model'] == 'qwen3:4b'
    assert recommend(hardware(gpus=[{'free_vram_gb': 6}, {'free_vram_gb': 6}]))['recommended_model'] == 'qwen3:4b'
    assert recommend(hardware(8, 4, gpus=[{'vram_gb': None}]))['recommended_model'] == 'qwen3:1.7b'
    assert recommend(hardware(disk=.1))['recommended_model'] is None

def test_actual_hardware_probe_is_read_only_and_handles_missing_fields(tmp_path):
    data = inspect_hardware(tmp_path)
    assert data['cpu'] and data['os']
    if data['ram_total_gb'] is not None:
        assert data['ram_total_gb'] >= data['ram_available_gb'] >= 0
    assert all(gpu['acceleration_verified'] is False for gpu in data['gpus'])
    assert 'serial_number' not in data and 'username' not in data

@pytest.mark.asyncio
async def test_download_success_validation_and_history(tmp_path):
    requests = []
    def transport(request):
        requests.append(request)
        assert request.url.path == '/api/pull'
        assert json.loads(request.content) == {'model': 'qwen3:1.7b', 'stream': True}
        return httpx.Response(200, text='\n'.join(json.dumps(p) for p in [
            {'status': 'pulling layer', 'total': 100, 'completed': 50}, {'status': 'success'}]))
    store = Store(tmp_path/'download.db')
    manager = ModelDownloads(store, 'http://127.0.0.1:11434', httpx.MockTransport(transport))
    try:
        with pytest.raises(ValueError): manager.start('anything:cloud')
        job = manager.start('qwen3:1.7b')
        with pytest.raises(RuntimeError): manager.start('qwen3:4b')
        await asyncio.gather(*list(manager.tasks.values()))
        result = manager.list()[0]
        assert result['id'] == job['id'] and result['status'] == 'complete'
        assert result['completed'] == 50 and result['total'] == 100
        assert len(requests) == 1
        assert store.rows("SELECT id FROM audit WHERE decision='model_download_complete'")
    finally:
        await manager.close(); store.close()

@pytest.mark.asyncio
async def test_failed_stream_and_early_cancel_are_not_completed(tmp_path):
    store = Store(tmp_path/'errors.db')
    transport = httpx.MockTransport(lambda req: httpx.Response(200, text='{"status":"pulling manifest"}\n'))
    manager = ModelDownloads(store, 'http://127.0.0.1:11434', transport)
    try:
        manager.start('qwen3:1.7b')
        await asyncio.gather(*list(manager.tasks.values()))
        assert manager.list()[0]['status'] == 'failed'
        job = manager.start('qwen3:4b')
        assert (await manager.cancel(job['id']))['status'] == 'cancelled'
        assert not store.rows("SELECT id FROM audit WHERE decision='model_download_complete'")
    finally:
        await manager.close(); store.close()

def test_model_setup_api_session_consent_and_allowlist(tmp_path):
    class RuntimeFixture:
        async def models(self): return {'available': True, 'models': [], 'error': None}
    transport = httpx.MockTransport(lambda req: httpx.Response(200, text='{"status":"success"}\n'))
    settings = Settings(data_dir=tmp_path)
    with TestClient(create_app(settings, RuntimeFixture(), transport), base_url='http://127.0.0.1:8765') as client:
        assert client.get('/api/model-setup').status_code == 401
        key = (tmp_path/'owner.key').read_text()
        session = client.post('/api/session', headers={'X-Local-Key': key}).json()
        headers = {'X-CSRF-Token': session['csrf']}
        data = client.get('/api/model-setup').json()
        assert 'hardware' in data and len(data['catalog']) == 4
        assert data['installer_url'] == 'https://ollama.com/download/windows'
        assert client.post('/api/model-downloads', json={'model':'qwen3:1.7b','confirmed':True}).status_code == 403
        assert client.post('/api/model-downloads', json={'model':'qwen3:1.7b','confirmed':False}, headers=headers).status_code == 422
        assert client.post('/api/model-downloads', json={'model':'remote:cloud','confirmed':True}, headers=headers).status_code == 400
        result = client.post('/api/model-downloads', json={'model':'qwen3:1.7b','confirmed':True}, headers=headers)
        assert result.status_code == 200
        assert result.json()['model'] == 'qwen3:1.7b'
        for _ in range(20):
            jobs = client.get('/api/model-downloads').json()
            if jobs[0]['status'] == 'complete': break
        assert jobs[0]['status'] == 'complete'
        assert client.post('/api/runtime/start', headers=headers).json()['status'] == 'already_running'
