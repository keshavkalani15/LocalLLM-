import asyncio
from contextlib import asynccontextmanager
import json
from pathlib import Path
import secrets
import time
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .config import ROOT, Settings
from .contracts import ChatRequest, NewConversation, ToolUpdate, ModelDownloadRequest
from .downloads import ModelDownloads
from .hardware import inspect_hardware
from .model_catalog import CATALOG_NAMES, recommend
from .runtime import RuntimeProcess
from .model import OllamaAdapter
from .orchestration import Runner
from .storage import Store, now
from .tooling import Tools

ORIGINS = {'http://127.0.0.1:8765', 'http://localhost:8765', 'http://127.0.0.1:5173', 'http://localhost:5173'}

def create_app(settings=None, model=None, download_transport=None):
    settings = settings or Settings.load()
    key = settings.prepare()
    sessions = {}
    tasks = {}
    hardware_cache = {'value': None, 'time': 0}
    hardware_lock = asyncio.Lock()

    @asynccontextmanager
    async def lifespan(app):
        store = Store(settings.data_dir / 'assistant.db')
        store.execute("UPDATE runs SET status='interrupted',error='Application restarted before completion.' WHERE status='running'")
        app.state.store = store
        app.state.model = model or OllamaAdapter(settings.ollama_url)
        app.state.downloads = ModelDownloads(store, settings.ollama_url, download_transport)
        app.state.runtime = RuntimeProcess(settings.data_dir, settings.ollama_url)
        tools = Tools(store)
        app.state.tools = tools
        await tools.start()
        app.state.runner = Runner(store, app.state.model, tools, settings.max_steps)
        try:
            yield
        finally:
            pending = list(tasks.values())
            for task in pending:
                task.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
            await app.state.downloads.close()
            await tools.close()
            await asyncio.to_thread(app.state.runtime.close)
            store.close()

    app = FastAPI(title='Local AI Workspace', version='0.1.0', lifespan=lifespan,
                  docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=['127.0.0.1', 'localhost'])

    @app.middleware('http')
    async def local_boundary(request, call_next):
        from starlette.responses import JSONResponse
        if request.headers.get('origin') and request.headers['origin'] not in ORIGINS:
            return JSONResponse({'detail': 'Untrusted origin.'}, status_code=403)
        if request.url.path.startswith('/api/') and request.url.path not in {'/api/session', '/api/health', '/api/ready'}:
            session = sessions.get(request.cookies.get('local_session', ''))
            if not session or session['expires'] < time.time():
                return JSONResponse({'detail': 'Open the application using its local launcher.'}, status_code=401)
            if request.method not in {'GET', 'HEAD'} and not secrets.compare_digest(request.headers.get('x-csrf-token', ''), session['csrf']):
                return JSONResponse({'detail': 'Invalid session action token.'}, status_code=403)
        response = await call_next(request)
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' ws://127.0.0.1:5173; frame-ancestors 'none'"
        return response

    @app.post('/api/session')
    async def login(request: Request, response: Response):
        if not secrets.compare_digest(request.headers.get('x-local-key', ''), key):
            raise HTTPException(401, 'Use the local launcher to open this application.')
        for identifier in list(sessions):
            if sessions[identifier]['expires'] < time.time():
                sessions.pop(identifier)
        if len(sessions) >= 100:
            raise HTTPException(429, 'Too many active sessions; restart the application.')
        identifier, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        sessions[identifier] = {'csrf': csrf, 'expires': time.time() + 28800}
        response.set_cookie('local_session', identifier, httponly=True, samesite='strict', max_age=28800)
        return {'csrf': csrf, 'profile': 'Local owner'}

    @app.get('/api/session')
    async def current_session(request: Request):
        session = sessions.get(request.cookies.get('local_session', ''))
        if not session or session['expires'] < time.time():
            raise HTTPException(401, 'Open the application using its local launcher.')
        return {'csrf': session['csrf'], 'profile': 'Local owner'}

    @app.get('/api/ready')
    async def ready():
        return {'backend': 'ready', 'application': 'local-ai-workspace'}

    @app.get('/api/health')
    async def health():
        availability = await app.state.model.models()
        return {'backend': 'ready', 'runtime': availability,
                'tools': {'ready': bool(app.state.tools.session), 'error': app.state.tools.error},
                'scope': 'Initial chat, calculator and orchestration build'}

    @app.get('/api/models')
    async def models():
        return await app.state.model.models()

    @app.get('/api/model-setup')
    async def model_setup(refresh: bool = False):
        async with hardware_lock:
            if refresh or hardware_cache['value'] is None or time.monotonic() - hardware_cache['time'] > 60:
                hardware_cache['value'] = await asyncio.to_thread(inspect_hardware, settings.data_dir)
                hardware_cache['time'] = time.monotonic()
        hardware = hardware_cache['value']
        runtime = await app.state.model.models()
        return {'hardware': hardware, **recommend(hardware), 'runtime': runtime,
                'runtime_installed': bool(app.state.runtime.binary()),
                'installer_url': 'https://ollama.com/download/windows',
                'downloads': app.state.downloads.list()}

    @app.post('/api/runtime/start')
    async def start_runtime():
        if (await app.state.model.models())['available']:
            return {'status': 'already_running'}
        try:
            await asyncio.to_thread(app.state.runtime.start)
        except ValueError as exc:
            raise HTTPException(409, str(exc))
        app.state.store.audit(None, 'ollama', 'runtime_start', 'Started installed loopback runtime with cloud features disabled')
        return {'status': 'starting'}

    @app.get('/api/model-downloads')
    async def download_history():
        return app.state.downloads.list()

    @app.post('/api/model-downloads')
    async def download_model(body: ModelDownloadRequest):
        if body.model not in CATALOG_NAMES:
            raise HTTPException(400, 'Choose a reviewed local model from the model catalog.')
        runtime = await app.state.model.models()
        if not runtime['available']:
            raise HTTPException(503, runtime['error'])
        if body.model in {m.get('name') for m in runtime['models']}:
            raise HTTPException(409, 'This model is already installed. Select Use model instead.')
        try:
            return app.state.downloads.start(body.model)
        except RuntimeError as exc:
            raise HTTPException(409, str(exc))

    @app.post('/api/model-downloads/{identifier}/cancel')
    async def cancel_download(identifier: str):
        try:
            return await app.state.downloads.cancel(identifier)
        except KeyError:
            raise HTTPException(404, 'Download not found.')

    @app.get('/api/conversations')
    async def conversations():
        return app.state.store.rows('SELECT * FROM conversations ORDER BY created_at DESC LIMIT 100')

    @app.post('/api/conversations')
    async def new_conversation(body: NewConversation):
        return {'id': app.state.store.conversation(body.title)}

    def require_conversation(identifier):
        if not app.state.store.rows('SELECT id FROM conversations WHERE id=?', (identifier,)):
            raise HTTPException(404, 'Conversation does not exist.')

    @app.get('/api/conversations/{identifier}/messages')
    async def history(identifier: str):
        require_conversation(identifier)
        return app.state.store.messages(identifier)

    @app.post('/api/conversations/{identifier}/runs')
    async def send(identifier: str, body: ChatRequest):
        require_conversation(identifier)
        if any(not task.done() for task in tasks.values()):
            raise HTTPException(409, 'Wait for the current response or stop it first.')
        availability = await app.state.model.models()
        if not availability['available']:
            raise HTTPException(503, availability['error'])
        if body.model not in {m.get('name') for m in availability['models']}:
            raise HTTPException(400, 'Select a model installed on this PC.')
        store = app.state.store
        run_id = str(uuid4())
        store.message(identifier, {'role': 'user', 'content': body.content})
        store.execute('INSERT INTO runs VALUES(?,?,?,?,?,?)', (run_id, identifier, body.model, 'running', None, now()))
        if len(store.messages(identifier)) == 1:
            store.execute('UPDATE conversations SET title=? WHERE id=?', (body.content[:70], identifier))
        task = asyncio.create_task(app.state.runner.run(run_id, identifier, body.model))
        tasks[run_id] = task
        task.add_done_callback(lambda completed: tasks.pop(run_id, None))
        return {'run_id': run_id}

    @app.post('/api/runs/{identifier}/cancel')
    async def cancel(identifier: str):
        if not app.state.store.rows('SELECT id FROM runs WHERE id=?', (identifier,)):
            raise HTTPException(404, 'Run not found.')
        task = tasks.get(identifier)
        if task:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        return {'status': 'cancel_requested' if task else 'already_finished'}

    @app.get('/api/runs/{identifier}/events')
    async def events(identifier: str, request: Request):
        if not app.state.store.rows('SELECT id FROM runs WHERE id=?', (identifier,)):
            raise HTTPException(404, 'Run not found.')
        try:
            cursor = max(0, int(request.headers.get('last-event-id', '0')))
        except ValueError:
            raise HTTPException(400, 'Invalid event cursor.')
        async def stream():
            nonlocal cursor
            while not await request.is_disconnected():
                rows = app.state.store.rows('SELECT * FROM events WHERE run_id=? AND id>? ORDER BY id LIMIT 100', (identifier, cursor))
                for row in rows:
                    cursor = row['id']
                    payload = json.dumps({'kind': row['kind'], **json.loads(row['payload'])})
                    yield f'id: {cursor}\ndata: {payload}\n\n'
                status = app.state.store.rows('SELECT status FROM runs WHERE id=?', (identifier,))[0]['status']
                # A model can finish while the generator yields an earlier batch.
                # Drain newly committed terminal events before closing the stream.
                pending = app.state.store.rows('SELECT id FROM events WHERE run_id=? AND id>? LIMIT 1', (identifier, cursor))
                if status != 'running' and not pending:
                    yield 'data: {"kind":"end"}\n\n'
                    break
                if not rows:
                    yield ': heartbeat\n\n'
                await asyncio.sleep(0.15)
        return StreamingResponse(stream(), media_type='text/event-stream', headers={'X-Accel-Buffering': 'no'})

    @app.get('/api/tools')
    async def tools():
        return [{'name': name, 'description': schema['function']['description'],
                 'enabled': app.state.store.enabled(name), 'available': bool(app.state.tools.session),
                 'access': 'Compute only; no files or network'} for name, schema in app.state.tools.definitions.items()]

    @app.patch('/api/tools/{name}')
    async def update_tool(name: str, body: ToolUpdate):
        if name not in app.state.tools.definitions:
            raise HTTPException(404, 'Tool does not exist.')
        app.state.store.execute('UPDATE tools SET enabled=? WHERE name=?', (int(body.enabled), name))
        app.state.store.audit(None, name, 'configuration', 'Enabled' if body.enabled else 'Disabled')
        return {'enabled': body.enabled}

    @app.get('/api/audit')
    async def audit():
        return app.state.store.rows('SELECT * FROM audit ORDER BY id DESC LIMIT 100')

    dist = ROOT / 'frontend' / 'dist'
    if dist.exists():
        app.mount('/', StaticFiles(directory=dist, html=True), name='frontend')
    return app

app = create_app()
