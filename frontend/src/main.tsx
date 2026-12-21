import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { ArrowUp, Square, Plus, MessageSquare, SlidersHorizontal, Activity, Cpu, ShieldCheck, ChevronDown, Calculator, RefreshCw, Terminal, ArrowRight, AlertCircle } from 'lucide-react';
import './style.css';
import ModelsPage from './ModelsPage';

type Conversation = { id: string; title: string };
type Message = { role: string; content: string; tool_name?: string; tool_calls?: unknown[] };
type Tool = { name: string; description: string; enabled: boolean; available: boolean; access: string };
type Audit = { id: number; tool: string; decision: string; summary: string; created_at: string };
type Health = { backend: string; runtime: { available: boolean; models: { name: string; size: number }[]; error: string | null }; tools: { ready: boolean; error: string | null } };

function App() {
  const [csrf, setCsrf] = useState('');
  const [ready, setReady] = useState(false);
  const [bootError, setBootError] = useState('');
  const [error, setError] = useState('');
  const [page, setPage] = useState<'chat' | 'tools' | 'audit' | 'models'>('chat');
  const [health, setHealth] = useState<Health | null>(null);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [selected, setSelected] = useState('');
  const [messages, setMessages] = useState<Message[]>([]);
  const [model, setModel] = useState(localStorage.getItem('local-model') || '');
  const [input, setInput] = useState('');
  const [run, setRun] = useState('');
  const [busy, setBusy] = useState(false);
  const [live, setLive] = useState('');
  const [status, setStatus] = useState('');
  const [tools, setTools] = useState<Tool[]>([]);
  const [audit, setAudit] = useState<Audit[]>([]);
  const source = useRef<EventSource | null>(null);
  const bottom = useRef<HTMLDivElement>(null);

  async function api<T = unknown>(path: string, options: RequestInit = {}, token = csrf): Promise<T> {
    const response = await fetch('/api' + path, { ...options, headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': token, ...options.headers } });
    if (!response.ok) {
      const body = await response.json().catch(() => ({ detail: `Request failed (${response.status})` }));
      throw new Error(typeof body.detail === 'string' ? body.detail : 'Request data was invalid.');
    }
    return response.json();
  }

  async function refresh(token = csrf) {
    const [h, c, t] = await Promise.all([api<Health>('/health', {}, token), api<Conversation[]>('/conversations', {}, token), api<Tool[]>('/tools', {}, token)]);
    setHealth(h); setConversations(c); setTools(t);
    setModel(current => h.runtime.models.some(m => m.name === current) ? current : h.runtime.models[0]?.name || '');
  }

  useEffect(() => {
    const key = new URLSearchParams(location.hash.slice(1)).get('key');
    const login = async () => {
      const session = key
        ? await api<{ csrf: string }>('/session', { method: 'POST', headers: { 'X-Local-Key': key } })
        : await api<{ csrf: string }>('/session');
      if (key) history.replaceState(null, '', location.pathname);
      setCsrf(session.csrf);
      await refresh(session.csrf);
      setReady(true);
    };
    login().catch(e => setBootError(e.message));
    return () => source.current?.close();
  }, []);
  useEffect(() => { if (model) localStorage.setItem('local-model', model); }, [model]);
  useEffect(() => { bottom.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages, live, status]);

  async function openConversation(id: string) {
    if (busy) return;
    try { setMessages(await api<Message[]>(`/conversations/${id}/messages`)); setSelected(id); setPage('chat'); setError(''); }
    catch (e) { setError((e as Error).message); }
  }

  async function send(event?: React.FormEvent, example?: string) {
    event?.preventDefault();
    const text = (example || input).trim();
    if (!text || busy || !model || !health?.runtime.available) return;
    setBusy(true); setError(''); setLive(''); setStatus('Starting request');
    try {
      let id = selected;
      if (!id) { id = (await api<{ id: string }>('/conversations', { method: 'POST', body: JSON.stringify({ title: text.slice(0, 70) }) })).id; setSelected(id); }
      const response = await api<{ run_id: string }>(`/conversations/${id}/runs`, { method: 'POST', body: JSON.stringify({ model, content: text }) });
      setRun(response.run_id); setInput(''); setMessages(old => [...old, { role: 'user', content: text }]);
      const events = new EventSource(`/api/runs/${response.run_id}/events`);
      source.current = events;
      events.onmessage = async evt => {
        const value = JSON.parse(evt.data);
        if (value.kind === 'delta') setLive(old => old + value.text);
        if (value.kind === 'status') setStatus(value.text);
        if (value.kind === 'tool_start') setStatus('Using calculator');
        if (value.kind === 'tool_result') setStatus(value.ok ? 'Calculator returned a result' : 'Tool call was rejected or failed');
        if (value.kind === 'error') setError(value.text);
        if (['complete', 'cancelled', 'error', 'end'].includes(value.kind)) {
          events.close(); source.current = null; setBusy(false); setRun(''); setLive(''); setStatus('');
          try { setMessages(await api<Message[]>(`/conversations/${id}/messages`)); await refresh(); }
          catch (e) { setError((e as Error).message); }
        }
      };
      events.onerror = () => setStatus('Connection interrupted. Reconnecting…');
    } catch (e) { setError((e as Error).message); setBusy(false); setStatus(''); }
  }

  async function stop() { try { if (run) await api(`/runs/${run}/cancel`, { method: 'POST' }); } catch (e) { setError((e as Error).message); } }
  async function showAudit() { try { setAudit(await api<Audit[]>('/audit')); setPage('audit'); } catch (e) { setError((e as Error).message); } }
  async function toggle(tool: Tool) { try { await api(`/tools/${tool.name}`, { method: 'PATCH', body: JSON.stringify({ enabled: !tool.enabled }) }); await refresh(); } catch (e) { setError((e as Error).message); } }

  if (!ready) return <div className="boot"><div className="brand-icon"><Terminal size={26}/></div><h1>Local AI Workspace</h1><p>{bootError || 'Connecting to your local workspace…'}</p>{bootError && <><p className="muted">Open the application using <code>start.ps1</code> in the project folder. It creates your local session.</p><button onClick={() => location.reload()}>Try again</button></>}</div>;

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-icon"><Terminal size={21}/></div><div><strong>Local AI</strong><span>YOUR OWN WORKSPACE</span></div></div>
      <button className="new-chat" disabled={busy} onClick={() => {setSelected(''); setMessages([]); setPage('chat'); setError('');}}><Plus size={17}/> New conversation <span>+</span></button>
      <div className="section-label">WORKSPACE</div>
      <button className={`nav ${page === 'chat' ? 'active' : ''}`} onClick={() => setPage('chat')}><MessageSquare size={17}/> Conversations</button>
      <button className={`nav ${page === 'models' ? 'active' : ''}`} onClick={() => setPage('models')}><Cpu size={17}/> Models</button>
      <button className={`nav ${page === 'tools' ? 'active' : ''}`} onClick={() => setPage('tools')}><SlidersHorizontal size={17}/> Tools <span className="count">{tools.filter(t => t.enabled).length}</span></button>
      <button className={`nav ${page === 'audit' ? 'active' : ''}`} onClick={showAudit}><Activity size={17}/> Activity</button>
      <div className="section-label recent">RECENT CONVERSATIONS</div>
      <div className="history">{conversations.length ? conversations.map(c => <button disabled={busy} key={c.id} className={`history-item ${selected === c.id ? 'chosen' : ''}`} onClick={() => openConversation(c.id)}><MessageSquare size={14}/><span>{c.title}</span></button>) : <p className="muted small">Your conversations will appear here.</p>}</div>
      <div className="device"><span className={`dot ${health?.runtime.available ? '' : 'amber'}`}/><div><strong>{health?.runtime.available ? 'Local runtime connected' : 'Runtime needs setup'}</strong><small>Stored on this device</small></div><Cpu size={17}/></div>
      <div className="owner"><span>K</span><div><strong>Local owner</strong><small>Personal workspace</small></div></div>
    </aside>
    <main>
      <header><div className="breadcrumb">Workspace <span>/</span> <strong>{({chat: 'Conversation', tools: 'Tool settings', audit: 'Activity', models: 'Local models'})[page]}</strong></div><span className="private-pill"><ShieldCheck size={14}/> Local inference</span></header>
      {error && <div className="error" role="alert"><AlertCircle size={17}/><span>{error}</span><button onClick={() => setError('')}>Dismiss</button></div>}
      {page === 'chat' && <>
        <div className="chat-body">
          {!messages.length && !busy ? <section className="welcome"><div className="welcome-mark"><Terminal size={30}/></div><div className="eyebrow">YOUR MODELS. YOUR WORKSPACE.</div><h1>What would you like<br/>to work on?</h1><p>Think through an idea, ask a question, or let your<br className="desktop-break"/> local model work with connected tools.</p>
            <div className="suggestions"><button disabled={!health?.runtime.available || !model} onClick={() => send(undefined, 'Calculate (1250 * 3) - 275 using the calculator.')}><Calculator size={18}/><strong>Calculate precisely</strong><span>Let the calculator do the arithmetic.</span><ArrowRight size={16}/></button><button disabled={!health?.runtime.available || !model} onClick={() => send(undefined, 'Explain the difference between a local model and a connected tool in simple terms.')}><MessageSquare size={18}/><strong>Explore an idea</strong><span>Start a conversation with your model.</span><ArrowRight size={16}/></button></div>
          </section> : <div className="transcript">{messages.map((m, i) => m.role === 'tool' ? <div className="tool-result" key={i}><Calculator size={15}/><span>Calculator result</span><code>{m.content}</code></div> : m.content && <article className={`message ${m.role}`} key={i}><div className="message-label">{m.role === 'user' ? 'You' : 'Local AI'}</div><div className="message-text">{m.content}</div></article>)}{busy && <article className="message assistant"><div className="message-label">Local AI <span className="working"/></div><div className="message-text">{live}</div><div className="run-status">{status}</div></article>}<div ref={bottom}/></div>}
        </div>
        <div className="composer-area">
          {(!health?.runtime.available || !health.runtime.models.length) && <div className="setup-notice"><AlertCircle size={18}/><div><strong>Choose a local model to get started</strong><p>Check your PC and download a suggested model in Models.</p></div><button className="setup-model-link" onClick={() => setPage('models')}>Set up model <ArrowRight size={14}/></button></div>}
          <form className="composer" onSubmit={send}><textarea aria-label="Message" placeholder="Ask your local AI anything…" value={input} disabled={busy} onChange={e => setInput(e.target.value)} onKeyDown={e => {if (e.key === 'Enter' && !e.shiftKey) {e.preventDefault(); void send();}}} maxLength={6000}/><div className="composer-bottom"><div className="composer-model-controls"><label className="model-select"><Cpu size={15}/><select aria-label="Local model" value={model} disabled={busy} onChange={e => setModel(e.target.value)}>{!health?.runtime.models.length && <option value="">No local model found</option>}{health?.runtime.models.map(m => <option key={m.name} value={m.name}>{m.name}</option>)}</select><ChevronDown size={13}/></label><button type="button" className="manage-models" onClick={() => setPage('models')}>Models</button></div>{busy ? <button type="button" className="send" aria-label="Stop response" onClick={stop}><Square size={15}/></button> : <button className="send" aria-label="Send message" disabled={!input.trim() || !model || !health?.runtime.available}><ArrowUp size={19}/></button>}</div></form>
          <p className="composer-note">Local models can make mistakes. Check important answers. <span>Enter to send · Shift + Enter for a new line</span></p>
        </div>
      </>}
      {page === 'models' && <ModelsPage api={api} onChanged={() => refresh()} onSelect={name => {setModel(name); setPage('chat');}}/>}
      {page === 'tools' && <section className="settings"><div className="eyebrow">CONNECTED CAPABILITIES</div><h1>Your tools</h1><p className="muted">Enable a tool to make it available to your local model. Every call is checked before execution.</p>{health?.tools.error && <p className="error">{health.tools.error}</p>}{tools.map(t => <div className="tool-card" key={t.name}><div className="tool-icon"><Calculator size={24}/></div><div><h3>Calculator</h3><p>{t.description}</p><span className="tool-badge">MCP · Local</span><span className="access">{t.access}</span></div><button role="switch" aria-checked={t.enabled} aria-label="Enable calculator" className={`toggle ${t.enabled ? 'on' : ''}`} onClick={() => toggle(t)}><span/></button></div>)}<p className="build-note">Initial build: the reviewed calculator provider is connected. Additional server registration, documents and other required tools are tracked in the implementation checklist.</p></section>}
      {page === 'audit' && <section className="settings"><div className="eyebrow">OBSERVABLE EXECUTION</div><h1>Activity</h1><p className="muted">Local records of tool decisions, outcomes and settings changes.</p>{!audit.length && <div className="empty-state"><Activity size={28}/><h3>No activity yet</h3><p>Tool calls and configuration changes will appear here.</p></div>}{audit.map(a => <div className="audit-row" key={a.id}><span className={`audit-dot ${a.decision === 'denied_or_failed' ? 'bad' : ''}`}/><div><strong>{a.tool || 'Application'} <small>{a.decision.replaceAll('_', ' ')}</small></strong><p>{a.summary}</p><time>{new Date(a.created_at).toLocaleString()}</time></div></div>)}</section>}
    </main>
  </div>;
}

createRoot(document.getElementById('root')!).render(<App/>);
