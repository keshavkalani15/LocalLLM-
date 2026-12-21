import asyncio
import json
import time
from uuid import uuid4
import httpx
from .model_catalog import CATALOG_NAMES
from .storage import now

ACTIVE = {'queued', 'downloading'}

class ModelDownloads:
    def __init__(self, store, base_url, transport=None):
        self.store, self.base_url, self.transport = store, base_url.rstrip('/'), transport
        self.tasks = {}
        self.store.execute('CREATE TABLE IF NOT EXISTS model_downloads(id TEXT PRIMARY KEY, payload TEXT NOT NULL, created_at TEXT NOT NULL)')
        self.store.execute('INSERT OR IGNORE INTO schema_version VALUES(2)')
        for job in self.list():
            if job['status'] in ACTIVE:
                self.save({**job, 'status': 'interrupted', 'phase': 'Application restarted. Retry to resume cached layers.'})

    def list(self):
        return [json.loads(r['payload']) for r in self.store.rows('SELECT payload FROM model_downloads ORDER BY created_at DESC LIMIT 20')]

    def save(self, job):
        self.store.execute('UPDATE model_downloads SET payload=? WHERE id=?', (json.dumps(job), job['id']))

    def start(self, name):
        if name not in CATALOG_NAMES:
            raise ValueError('Choose a reviewed local model from the model catalog.')
        if any(not task.done() for task in self.tasks.values()):
            raise RuntimeError('A model download is already active.')
        identifier = str(uuid4())
        job = {'id': identifier, 'model': name, 'status': 'queued', 'phase': 'Preparing download',
               'total': 0, 'completed': 0, 'error': None}
        self.store.execute('INSERT INTO model_downloads VALUES(?,?,?)', (identifier, json.dumps(job), now()))
        self.store.audit(None, name, 'model_download_requested', 'User requested local model download')
        task = asyncio.create_task(self.run(job))
        self.tasks[identifier] = task
        task.add_done_callback(lambda finished: self.tasks.pop(identifier, None))
        return job.copy()

    async def run(self, job):
        try:
            job.update(status='downloading', phase='Contacting model registry')
            self.save(job)
            timeout = httpx.Timeout(connect=10, read=180, write=15, pool=10)
            last_saved = 0
            async with httpx.AsyncClient(timeout=timeout, trust_env=False, transport=self.transport) as client:
                async with client.stream('POST', self.base_url + '/api/pull', json={'model': job['model'], 'stream': True}) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line: continue
                        if len(line) > 65536: raise ValueError('Unexpected progress response.')
                        piece = json.loads(line)
                        if piece.get('error'): raise ValueError('Ollama could not download the model. Check internet access, free disk and the runtime log.')
                        job['phase'] = str(piece.get('status', 'Downloading'))[:160]
                        if 'total' in piece:
                            job['total'] = max(0, int(piece['total']))
                            job['completed'] = min(job['total'], max(0, int(piece.get('completed', 0))))
                        if piece.get('status') == 'success':
                            job.update(status='complete', phase='Download complete')
                            self.save(job)
                            self.store.audit(None, job['model'], 'model_download_complete', 'Ollama reported successful model download')
                            return
                        if time.monotonic() - last_saved > .4:
                            self.save(job)
                            last_saved = time.monotonic()
            raise ValueError('Download connection ended before completion. Retry to resume cached layers.')
        except asyncio.CancelledError:
            job.update(status='cancelled', phase='Download request cancelled; cached layers may remain.')
            self.save(job)
        except Exception as exc:
            message = str(exc) if isinstance(exc, ValueError) else 'Could not download. Check Ollama, your internet connection and model-drive space.'
            job.update(status='failed', error=message[:240], phase='Download failed')
            self.save(job)
            self.store.audit(None, job['model'], 'model_download_failed', message[:240])

    async def cancel(self, identifier):
        job = next((j for j in self.list() if j['id'] == identifier), None)
        if not job: raise KeyError(identifier)
        task = self.tasks.get(identifier)
        if task:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            # Also covers cancellation before the coroutine's try block starts.
            latest = next(j for j in self.list() if j['id'] == identifier)
            if latest['status'] in ACTIVE:
                self.save({**latest, 'status': 'cancelled', 'phase': 'Download request cancelled; cached layers may remain.'})
        return next(j for j in self.list() if j['id'] == identifier)

    async def close(self):
        for identifier in list(self.tasks):
            await self.cancel(identifier)
