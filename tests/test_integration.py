import asyncio
import json
import pytest
from fastapi.testclient import TestClient
from backend.app.config import Settings
from backend.app.main import create_app
from backend.app.orchestration import Runner
from backend.app.storage import Store, now
from backend.app.tooling import Tools

class ModelFixture:
    """Deterministic test double; never configured in the actual application."""
    def __init__(self): self.calls = 0
    async def models(self):
        return {'available': True, 'models': [{'name': 'test-fixture', 'size': 0}], 'error': None}
    async def chat(self, model, messages, tools, on_delta):
        self.calls += 1
        if self.calls == 1:
            return {'role': 'assistant', 'content': '', 'tool_calls': [{'function': {'name': 'calculator_compute', 'arguments': {'expression': '0.1 + 0.2'}}}]}
        result = json.loads(messages[-1]['content'])
        text = json.dumps(result)
        await on_delta(text)
        return {'role': 'assistant', 'content': text}

@pytest.mark.asyncio
async def test_actual_mcp_gate_and_langgraph_loop(tmp_path):
    store = Store(tmp_path / 'test.db')
    tools = Tools(store)
    await tools.start()
    try:
        assert tools.error is None, tools.error
        assert 'calculator_compute' in tools.definitions
        result = await tools.invoke(None, {'name': 'calculator_compute', 'arguments': {'expression': '12 * 4'}})
        assert result['ok']
        assert '48' in json.dumps(result['value'])
        denied = await tools.invoke(None, {'name': 'unknown', 'arguments': {}})
        assert not denied['ok']
        invalid = await tools.invoke(None, {'name': 'calculator_compute', 'arguments': {'expression': 42}})
        assert not invalid['ok']
        store.execute('UPDATE tools SET enabled=0')
        disabled = await tools.invoke(None, {'name': 'calculator_compute', 'arguments': {'expression': '1+1'}})
        assert not disabled['ok'] and 'disabled' in disabled['error']
        assert tools.catalog() == []
        store.execute('UPDATE tools SET enabled=1')
        cid = store.conversation('Arithmetic')
        store.message(cid, {'role': 'user', 'content': 'What is 0.1 + 0.2?'})
        store.execute('INSERT INTO runs VALUES(?,?,?,?,?,?)', ('test-run', cid, 'test-fixture', 'running', None, now()))
        model = ModelFixture()
        await Runner(store, model, tools).run('test-run', cid, 'test-fixture')
        assert store.rows('SELECT status FROM runs')[0]['status'] == 'complete'
        assert model.calls == 2
        messages = store.messages(cid)
        assert any(m['role'] == 'tool' and '0.3' in m['content'] for m in messages)
        assert messages[-1]['role'] == 'assistant'
        assert store.rows("SELECT id FROM audit WHERE decision='success'")
    finally:
        await tools.close()
        store.close()

def login(client, settings):
    key = (settings.data_dir / 'owner.key').read_text()
    response = client.post('/api/session', headers={'X-Local-Key': key, 'Origin': 'http://127.0.0.1:8765'})
    assert response.status_code == 200
    return {'X-CSRF-Token': response.json()['csrf']}

def test_api_auth_csrf_real_tool_flow_and_persistence(tmp_path):
    settings = Settings(data_dir=tmp_path)
    with TestClient(create_app(settings, ModelFixture()), base_url='http://127.0.0.1:8765') as client:
        assert client.get('/api/conversations').status_code == 401
        assert client.post('/api/session', headers={'X-Local-Key': 'bad'}).status_code == 401
        headers = login(client, settings)
        assert client.post('/api/conversations', json={}).status_code == 403
        assert client.get('/api/conversations', headers={'Origin': 'https://untrusted.example'}).status_code == 403
        cid = client.post('/api/conversations', json={'title': 'Test'}, headers=headers).json()['id']
        assert client.get('/api/conversations/missing/messages').status_code == 404
        assert client.post(f'/api/conversations/{cid}/runs', json={'model': 'not-installed', 'content': 'hello'}, headers=headers).status_code == 400
        response = client.post(f'/api/conversations/{cid}/runs', json={'model': 'test-fixture', 'content': 'Calculate 0.1+0.2'}, headers=headers)
        assert response.status_code == 200
        run = response.json()['run_id']
        events = client.get(f'/api/runs/{run}/events').text
        assert '"kind": "tool_result"' in events
        assert '"kind": "complete"' in events
        history = client.get(f'/api/conversations/{cid}/messages').json()
        assert history[-1]['role'] == 'assistant' and '0.3' in history[-1]['content']
        changed = client.patch('/api/tools/calculator_compute', json={'enabled': False}, headers=headers)
        assert changed.status_code == 200
        assert client.get('/api/tools').json()[0]['enabled'] is False
    with TestClient(create_app(settings, ModelFixture()), base_url='http://127.0.0.1:8765') as client:
        login(client, settings)
        assert client.get(f'/api/conversations/{cid}/messages').json() == history
        assert client.get('/api/tools').json()[0]['enabled'] is False

@pytest.mark.asyncio
async def test_tool_budget_stops_unbounded_model(tmp_path):
    class Repeating(ModelFixture):
        async def chat(self, model, messages, tools, on_delta):
            return {'role': 'assistant', 'content': '', 'tool_calls': [{'function': {'name': 'calculator_compute', 'arguments': {'expression': '1+1'}}}]}
    store = Store(tmp_path / 'limit.db')
    tools = Tools(store)
    await tools.start()
    try:
        cid = store.conversation('Budget')
        store.message(cid, {'role': 'user', 'content': 'Loop'})
        store.execute('INSERT INTO runs VALUES(?,?,?,?,?,?)', ('limit', cid, 'test-fixture', 'running', None, now()))
        await Runner(store, Repeating(), tools, max_steps=1).run('limit', cid, 'test-fixture')
        row = store.rows('SELECT status,error FROM runs')[0]
        assert row['status'] == 'failed' and 'limit' in row['error']
        assert len(store.rows("SELECT * FROM audit WHERE decision='success'")) == 1
    finally:
        await tools.close(); store.close()

def test_missing_ollama_is_explicit(tmp_path):
    class Unavailable(ModelFixture):
        async def models(self):
            return {'available': False, 'models': [], 'error': 'Ollama is unavailable.'}
    settings = Settings(data_dir=tmp_path)
    with TestClient(create_app(settings, Unavailable()), base_url='http://127.0.0.1:8765') as client:
        assert client.get('/api/ready').json() == {'backend': 'ready', 'application': 'local-ai-workspace'}
        headers = login(client, settings)
        cid = client.post('/api/conversations', json={}, headers=headers).json()['id']
        response = client.post(f'/api/conversations/{cid}/runs', json={'model': 'local', 'content': 'Hello'}, headers=headers)
        assert response.status_code == 503
        assert client.get(f'/api/conversations/{cid}/messages').json() == []

@pytest.mark.asyncio
async def test_cancellation_is_persisted(tmp_path):
    started = asyncio.Event()
    class Waiting(ModelFixture):
        async def chat(self, model, messages, tools, on_delta):
            started.set()
            await asyncio.sleep(30)
    store = Store(tmp_path / 'cancel.db')
    tools = Tools(store)
    cid = store.conversation('Cancel')
    store.message(cid, {'role': 'user', 'content': 'Hello'})
    store.execute('INSERT INTO runs VALUES(?,?,?,?,?,?)', ('cancel', cid, 'fixture', 'running', None, now()))
    task = asyncio.create_task(Runner(store, Waiting(), tools).run('cancel', cid, 'fixture'))
    try:
        await asyncio.wait_for(started.wait(), timeout=2)
        task.cancel()
        await task
        assert store.rows('SELECT status FROM runs')[0]['status'] == 'cancelled'
        assert len(store.messages(cid)) == 1
    finally:
        if not task.done(): task.cancel()
        store.close()

@pytest.mark.asyncio
async def test_direct_answer_does_not_force_a_tool(tmp_path):
    class Direct(ModelFixture):
        async def chat(self, model, messages, tools, on_delta):
            return {'role': 'assistant', 'content': 'Hello.'}
    store = Store(tmp_path / 'direct.db')
    cid = store.conversation('Direct')
    store.message(cid, {'role': 'user', 'content': 'Hi'})
    store.execute('INSERT INTO runs VALUES(?,?,?,?,?,?)', ('direct', cid, 'fixture', 'running', None, now()))
    try:
        await Runner(store, Direct(), Tools(store)).run('direct', cid, 'fixture')
        assert store.messages(cid)[-1]['content'] == 'Hello.'
        assert store.rows('SELECT * FROM audit') == []
    finally:
        store.close()
