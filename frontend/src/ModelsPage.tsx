import { useEffect, useRef, useState } from 'react';
import { Cpu, HardDrive, MemoryStick, Monitor, Download, Check, RefreshCw, ArrowRight, ExternalLink, X, AlertCircle } from 'lucide-react';
import './models.css';

type Api = <T = unknown>(path: string, options?: RequestInit) => Promise<T>;
type Job = { id: string; model: string; status: string; phase: string; total: number; completed: number; error: string | null };
type Entry = { name: string; title: string; download_gb: number; description: string; recommended: boolean; rating: string; reasons: string[]; source_url: string };
type Setup = {
  hardware: { os: string; cpu: string; logical_cores: number | null; ram_total_gb: number | null; ram_available_gb: number | null; disk_free_gb: number | null; disk_scope: string; warnings: string[]; gpus: { name: string; vram_gb: number | null; free_vram_gb: number | null }[] };
  runtime: { available: boolean; models: { name: string; size: number }[]; error: string | null };
  runtime_installed: boolean; installer_url: string; catalog: Entry[]; recommended_model: string | null; notice: string; downloads: Job[];
};
const active = (job: Job) => ['queued', 'downloading'].includes(job.status);
const gb = (n: number | null) => n == null ? 'Not detected' : n.toFixed(1) + ' GB';
const bytes = (n: number) => n >= 1e9 ? (n / 1e9).toFixed(2) + ' GB' : (n / 1e6).toFixed(0) + ' MB';

export default function ModelsPage({ api, onChanged, onSelect }: { api: Api; onChanged: () => Promise<void>; onSelect: (name: string) => void }) {
  const [setup, setSetup] = useState<Setup | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [error, setError] = useState('');
  const [working, setWorking] = useState('');
  const hadActiveDownload = useRef(false);

  async function load(refresh = false) {
    const next = await api<Setup>('/model-setup' + (refresh ? '?refresh=true' : ''));
    setSetup(next); setJobs(next.downloads); hadActiveDownload.current = next.downloads.some(active);
    return next;
  }
  useEffect(() => { load().catch(e => setError(e.message)); }, []);
  useEffect(() => {
    let stopped = false;
    const timer = setInterval(async () => {
      try {
        const next = await api<Job[]>('/model-downloads');
        if (stopped) return;
        if (hadActiveDownload.current && !next.some(active)) {
          void load().then(onChanged).catch(e => setError(e.message));
        }
        hadActiveDownload.current = next.some(active);
        setJobs(next);
      } catch (e) { if (!stopped) setError((e as Error).message); }
    }, 1800);
    return () => { stopped = true; clearInterval(timer); };
  }, []);

  async function download(entry: Entry) {
    setWorking(entry.name); setError('');
    try {
      const job = await api<Job>('/model-downloads', { method: 'POST', body: JSON.stringify({ model: entry.name, confirmed: true }) });
      hadActiveDownload.current = true;
      setJobs(previous => [job, ...previous]);
    } catch (e) { setError((e as Error).message); }
    finally { setWorking(''); }
  }
  async function startRuntime() {
    setWorking('runtime'); setError('');
    try {
      await api('/runtime/start', { method: 'POST' });
      let connected = false;
      for (let attempt = 0; attempt < 12; attempt++) {
        await new Promise(resolve => setTimeout(resolve, 1000));
        if ((await load()).runtime.available) { connected = true; break; }
      }
      await onChanged();
      if (!connected) setError('Ollama is still starting. Wait a moment and click Refresh.');
    } catch (e) { setError((e as Error).message); }
    finally { setWorking(''); }
  }
  async function cancel(job: Job) {
    try { await api(`/model-downloads/${job.id}/cancel`, { method: 'POST' }); setJobs(await api<Job[]>('/model-downloads')); }
    catch (e) { setError((e as Error).message); }
  }
  if (!setup) return <section className="models-page"><h1>Your local models</h1><p>{error || 'Checking your system…'}</p><button onClick={() => load().catch(e => setError(e.message))}>Try again</button></section>;
  const h = setup.hardware;
  const downloading = jobs.find(active);
  return <section className="models-page">
    <div className="models-heading"><div><div className="eyebrow">CHOOSE WHAT RUNS ON YOUR PC</div><h1>Your local models</h1><p className="muted">Check your hardware, choose a model, and download it here.</p></div><button className="outline-button" disabled={!!working} onClick={() => {setWorking('refresh'); load(true).then(onChanged).catch(e => setError(e.message)).finally(() => setWorking(''));}}><RefreshCw size={14}/> Refresh</button></div>
    {error && <div className="model-error" role="alert"><AlertCircle size={16}/>{error}</div>}
    <div className="hardware-grid" aria-label="System configuration">
      <div><Cpu size={18}/><small>PROCESSOR</small><strong>{h.cpu}</strong><span>{h.logical_cores || '?'} logical cores · {h.os}</span></div>
      <div><MemoryStick size={18}/><small>MEMORY</small><strong>{gb(h.ram_total_gb)} RAM</strong><span>{gb(h.ram_available_gb)} currently available</span></div>
      <div><Monitor size={18}/><small>GRAPHICS</small><strong>{h.gpus.length ? h.gpus.map(g => g.name).join(', ') : 'Not detected'}</strong><span>{h.gpus[0]?.vram_gb != null ? gb(h.gpus[0].vram_gb) + ' VRAM · ' + gb(h.gpus[0].free_vram_gb) + ' free' : 'Shared / unknown GPU memory; CPU estimates used'}</span></div>
      <div><HardDrive size={18}/><small>DISK SPACE</small><strong>{gb(h.disk_free_gb)} free</strong><span>{h.disk_scope}</span></div>
    </div>
    <div className={`runtime-card ${setup.runtime.available ? 'connected' : ''}`}><span className={`dot ${setup.runtime.available ? '' : 'amber'}`}/><div><strong>{setup.runtime.available ? 'Ollama is connected' : setup.runtime_installed ? 'Ollama is installed, but not running' : 'Install the local runtime once'}</strong><p>{setup.runtime.available ? 'Downloads are stored by Ollama on this PC. Select an installed model to start chatting.' : 'Ollama runs the models. After installation, return here to download and select them.'}</p></div>{!setup.runtime.available && (setup.runtime_installed ? <button className="primary-button" disabled={!!working} onClick={startRuntime}>{working === 'runtime' ? 'Starting…' : 'Start Ollama'}</button> : <a className="primary-button" href={setup.installer_url} target="_blank" rel="noreferrer">Install Ollama <ExternalLink size={13}/></a>)}</div>
    <div className="library-guide"><div><h3>Choose from Ollama's model library</h3><p>Want another model? Look for a local chat model with tool support, and check its size against your available memory. Download it using Ollama, then return here and click Refresh. Installed local models appear below.</p></div><a className="outline-button" href="https://ollama.com/library" target="_blank" rel="noreferrer">Browse Ollama models <ExternalLink size={13}/></a></div>
    <div className="catalog-heading"><h2>Suggested for your system</h2><span>Local text + tool models · Q4_K_M</span></div>
    <p className="estimate-note">{setup.notice}</p>
    {!setup.recommended_model && <p className="estimate-note">No model meets every conservative estimate right now. Check free RAM and disk space or close other applications.</p>}
    <div className="model-grid">{setup.catalog.map(entry => {
      const installed = setup.runtime.models.some(m => m.name === entry.name);
      const job = jobs.find(j => j.model === entry.name);
      const inProgress = job && active(job);
      return <article className={`model-card ${entry.recommended ? 'recommended' : ''}`} key={entry.name}>
        <div className="model-card-top"><div className="model-symbol"><Cpu size={21}/></div>{entry.recommended ? <span className="recommend-badge">Suggested starting point</span> : <span className="fit-label">{({ candidate: 'Estimated fit', close_apps: 'Free memory first', not_advised: 'Higher requirements', unknown: 'Check hardware' } as Record<string,string>)[entry.rating]}</span>}</div>
        <h3>{entry.title}</h3><p className="model-description">{entry.description}</p><div className="model-meta"><span>~{entry.download_gb < 1 ? Math.round(entry.download_gb * 1000) + ' MB' : entry.download_gb + ' GB'} download</span><a href={entry.source_url} target="_blank" rel="noreferrer">Model details <ExternalLink size={10}/></a></div>
        <p className="model-fit-reason">{entry.reasons.join(' ')}</p>
        {inProgress && <div className="download-progress"><div><span>{job.phase.startsWith('pulling ') ? 'Downloading model file' : job.phase}</span><button aria-label={`Cancel download ${entry.title}`} onClick={() => cancel(job)}><X size={13}/></button></div><progress max={job.total || 1} value={job.completed}/><small>{job.total ? `Current file: ${bytes(job.completed)} / ${bytes(job.total)}` : 'Preparing model files…'}</small></div>}
        {job?.status === 'failed' && <p className="download-failed">{job.error}</p>}
        {job && ['cancelled', 'interrupted'].includes(job.status) && <p className="estimate-note">{job.phase}</p>}
        {installed ? <button className="model-action installed" onClick={() => onSelect(entry.name)}><Check size={15}/> Use model <ArrowRight size={14}/></button> : <button className="model-action" disabled={!setup.runtime.available || !!downloading || !!working} onClick={() => download(entry)}><Download size={15}/>{inProgress ? 'Downloading…' : 'Download'}<span>{entry.download_gb < 1 ? Math.round(entry.download_gb * 1000) + ' MB' : entry.download_gb + ' GB'}</span></button>}
      </article>;
    })}</div>
    <p className="download-notice">Download uses your internet connection and disk space. Sizes are approximate; runtime memory is higher. Cached partial files may be retained for resume. GPU acceleration must be checked with a running model.</p>
    {setup.runtime.models.length > 0 && <><h2 className="installed-heading">Installed on this PC</h2><div className="installed-models">{setup.runtime.models.map(model => <div key={model.name}><Cpu size={16}/><div><strong>{model.name}</strong><small>{bytes(model.size)} on disk</small></div><button onClick={() => onSelect(model.name)}>Use model <ArrowRight size={13}/></button></div>)}</div></>}
    {h.warnings.map(warning => <p className="estimate-note" key={warning}>{warning}</p>)}
  </section>;
}
