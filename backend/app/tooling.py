import asyncio
from contextlib import AsyncExitStack
import json
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError
from .config import ROOT
from .contracts import ToolOutcome, ToolProposal

class Tools:
    def __init__(self, store):
        self.store = store
        self.stack = AsyncExitStack()
        self.session = None
        self.definitions = {}
        self.error = None

    async def start(self):
        try:
            transport = StdioServerParameters(command=sys.executable,
                args=['-m', 'tool_servers.calculator'], cwd=str(ROOT))
            reader, writer = await self.stack.enter_async_context(stdio_client(transport))
            self.session = await self.stack.enter_async_context(ClientSession(reader, writer))
            await self.session.initialize()
            discovered = await self.session.list_tools()
            for tool in discovered.tools:
                Draft202012Validator.check_schema(tool.inputSchema)
                self.definitions[tool.name] = {'type': 'function', 'function': {
                    'name': tool.name, 'description': tool.description or '', 'parameters': tool.inputSchema}}
                self.store.execute('INSERT OR IGNORE INTO tools(name) VALUES(?)', (tool.name,))
        except Exception:
            self.error = 'Calculator MCP connection failed. Restart the app after checking setup.'
            self.session = None

    def catalog(self):
        return [schema for name, schema in self.definitions.items() if self.session and self.store.enabled(name)]

    async def invoke(self, run_id, proposal):
        try:
            call = ToolProposal.model_validate(proposal)
            if call.name not in self.definitions or not self.session:
                raise ValueError('Tool is unknown or unavailable.')
            if not self.store.enabled(call.name):
                raise ValueError('Tool is disabled.')
            # The sole reviewed provider in this slice is arithmetic, with no write/network permission.
            if call.name != 'calculator_compute':
                raise ValueError('No application policy permits this operation.')
            Draft202012Validator(self.definitions[call.name]['function']['parameters']).validate(call.arguments)
            self.store.audit(run_id, call.name, 'allowed', 'Validated arithmetic call')
            async with asyncio.timeout(15):
                result = await self.session.call_tool(call.name, call.arguments)
            if result.isError:
                raise ValueError('Calculator rejected the expression or exceeded its limits.')
            value = getattr(result, 'structuredContent', None)
            if not value:
                text = '\n'.join(c.text for c in result.content if getattr(c, 'type', None) == 'text')
                value = json.loads(text)
            if not isinstance(value, dict) or len(json.dumps(value)) > 8000:
                raise ValueError('Tool returned an invalid result.')
            self.store.audit(run_id, call.name, 'success', json.dumps(value))
            return ToolOutcome(ok=True, value=value).model_dump()
        except (ValueError, ValidationError, TimeoutError) as exc:
            error = str(exc).splitlines()[0][:180]
        except Exception:
            error = 'Tool connection failed or returned an invalid response.'
        self.store.audit(run_id, str(proposal.get('name', 'unknown'))[:100], 'denied_or_failed', error)
        return ToolOutcome(ok=False, error=error).model_dump()

    async def close(self):
        await self.stack.aclose()
