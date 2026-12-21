import json
from collections.abc import Awaitable, Callable
import httpx

class ModelError(Exception):
    pass

class OllamaAdapter:
    def __init__(self, base_url):
        self.base_url = base_url.rstrip('/')

    async def models(self):
        try:
            async with httpx.AsyncClient(timeout=5, trust_env=False) as client:
                response = await client.get(self.base_url + '/api/tags')
                response.raise_for_status()
                models = [m for m in response.json().get('models', [])
                          if not m.get('remote_host') and not m.get('remote_model')
                          and ':cloud' not in m.get('name', '').lower() and m.get('size', 0) > 0]
                return {'available': True, 'models': models, 'error': None}
        except (httpx.HTTPError, ValueError) as exc:
            return {'available': False, 'models': [], 'error': 'Ollama is not reachable. Install/start Ollama on this PC, then download a local tool-capable model.'}

    async def chat(self, model, messages, tools, on_delta: Callable[[str], Awaitable[None]]):
        body = {'model': model, 'messages': messages, 'stream': True, 'think': False,
                'keep_alive': '5m', 'options': {'temperature': 0, 'num_ctx': 4096}}
        if tools:
            body['tools'] = tools
        message = {'role': 'assistant', 'content': ''}
        complete = False
        total = 0
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(180, connect=5), trust_env=False) as client:
                # A loopback Ollama API can also forward cloud models. Inspect the
                # selected model before sending any conversation content.
                details = await client.post(self.base_url + '/api/show', json={'model': model})
                details.raise_for_status()
                metadata = details.json()
                if ':cloud' in model.lower() or metadata.get('remote_host') or metadata.get('remote_model') or not metadata.get('model_info'):
                    raise ModelError('Only a verified local model is allowed. Cloud/remote models are disabled.')
                if tools and 'tools' not in metadata.get('capabilities', []):
                    raise ModelError('This model does not advertise tool calling. Select a local tool-capable model.')
                async with client.stream('POST', self.base_url + '/api/chat', json=body) as response:
                    if response.status_code != 200:
                        await response.aread()
                        raise ModelError('Local model rejected the request. Verify that the selected model is installed and supports tool calls.')
                    async for line in response.aiter_lines():
                        if not line:
                            continue
                        if len(line) > 262144:
                            raise ModelError('Local model response exceeds the per-chunk limit.')
                        part = json.loads(line)
                        if part.get('error'):
                            raise ModelError('Local inference failed. Inspect Ollama model availability and memory.')
                        delta = part.get('message', {})
                        content = delta.get('content', '')
                        if not isinstance(content, str):
                            raise ModelError('Unexpected local model response.')
                        total += len(content)
                        if total > 24000:
                            raise ModelError('Response exceeded this run\'s output limit.')
                        if content:
                            message['content'] += content
                            await on_delta(content)
                        if delta.get('tool_calls'):
                            message.setdefault('tool_calls', []).extend(delta['tool_calls'])
                        if part.get('done'):
                            complete = True
            if not complete:
                raise ModelError('Local model stream ended early. Retry the request.')
            return message
        except (httpx.HTTPError, json.JSONDecodeError) as exc:
            raise ModelError('Cannot complete local inference. Check Ollama, the model and available memory.') from exc
