import { useEffect, useRef, useState, type FormEvent } from 'react';
import { ArrowUp, AudioLines, CheckCircle2, ExternalLink, LoaderCircle, MessageCircle, Mic, Plus, Settings2, ShieldCheck, Square, Volume2, VolumeX, X } from 'lucide-react';
import { api, put, type User } from './api';
import { useI18n } from './i18n';
import { assistantCopy } from './assistant-copy';
import { createVoiceSession, type VoiceSession } from './voice-session';
import sentinelMark from './assets/brand/sentinel-mark.png';
import './assistant.css';

type Status = { configured: boolean; model: string; transcription_model: string; provider: string };
type Message = { role: 'user' | 'assistant'; content: string; id: number };

export function AssistantSettings({ notify }: { notify: (text: string) => void }) {
  const { lang } = useI18n(); const c = assistantCopy[lang];
  const [status, setStatus] = useState<Status | null>(null);
  const [key, setKey] = useState(''); const [model, setModel] = useState('llama-3.3-70b-versatile');
  const [busy, setBusy] = useState(false); const [error, setError] = useState('');
  useEffect(() => { let active = true; api<Status>('/assistant/status').then(s => { if (active) { setStatus(s); setModel(s.model); } }).catch(e => { if (active) setError(e.message); }); return () => { active = false; }; }, []);
  async function save(e: FormEvent) {
    e.preventDefault(); setBusy(true); setError('');
    try {
      const result = await put('/assistant/configuration', { api_key: key, model: model.trim() });
      setStatus(result); setKey(''); notify(c.saved); window.dispatchEvent(new Event('assistant-configured'));
    } catch (e) { setError((e as Error).message); } finally { setBusy(false); }
  }
  return <section className="assistant-settings" aria-labelledby="assistant-settings-title">
    <div className="assistant-settings-heading"><div><h2 id="assistant-settings-title"><MessageCircle size={19}/>{c.configTitle}</h2><p>{c.configIntro}</p></div><span className={'assistant-config-state ' + (status?.configured ? 'ready' : '')}>{status?.configured ? <CheckCircle2 size={14}/> : <Settings2 size={14}/>} {status?.configured ? c.ready : c.pending}</span></div>
    <form onSubmit={save}><div className="assistant-settings-fields">
      <label className="field"><span>{c.apiKey}</span><input type="password" value={key} onChange={e => setKey(e.target.value)} autoComplete="new-password" spellCheck={false} maxLength={512} placeholder={status?.configured ? c.keySaved : c.keyPlaceholder} required={!status?.configured} disabled={busy}/></label>
      <label className="field"><span>{c.model}</span><input value={model} onChange={e => setModel(e.target.value)} maxLength={120} required disabled={busy} placeholder="llama-3.3-70b-versatile"/><small>{c.modelHint}</small></label>
    </div><p className="assistant-settings-note"><ShieldCheck size={16}/>{c.configHint}</p>
    {error && <p className="form-error" role="alert">{error}</p>}
    <div className="assistant-settings-actions"><button className="button primary" disabled={busy}>{busy ? <LoaderCircle size={16} className="spin"/> : <CheckCircle2 size={16}/>} {busy ? c.saving : c.save}</button><a className="text-link" href="https://console.groq.com/keys" target="_blank" rel="noreferrer">{c.configLink}<ExternalLink size={14}/></a></div></form>
  </section>;
}

export function Assistant({ user, page, onSettings }: { user: User; page: string; onSettings: () => void }) {
  const { lang } = useI18n(); const c = assistantCopy[lang];
  const [open, setOpen] = useState(false); const [status, setStatus] = useState<Status | null>(null);
  const [messages, setMessages] = useState<Message[]>([]); const [draft, setDraft] = useState('');
  const [busy, setBusy] = useState<'chat' | 'transcribe' | 'starting' | ''>('');
  const [pending, setPending] = useState(''); const [error, setError] = useState(''); const [notice, setNotice] = useState('');
  const [recording, setRecording] = useState(false); const [seconds, setSeconds] = useState(0);
  const [autoRead, setAutoRead] = useState(false); const [speaking, setSpeaking] = useState<number | null>(null);
  const input = useRef<HTMLTextAreaElement>(null); const launcher = useRef<HTMLButtonElement>(null);
  const end = useRef<HTMLDivElement>(null); const panel = useRef<HTMLElement>(null);
  const recorder = useRef<MediaRecorder | null>(null); const stream = useRef<MediaStream | null>(null);
  const voice = useRef<VoiceSession | null>(null); const voiceTimer = useRef<number | null>(null);
  const voiceDraft = useRef<string | null>(null);
  const audioGeneration = useRef(0); const abort = useRef<AbortController | null>(null); const mounted = useRef(true);
  const isOpen = useRef(false);
  const readEnabled = typeof window.speechSynthesis !== 'undefined';
  const micEnabled = !!navigator.mediaDevices?.getUserMedia && typeof MediaRecorder !== 'undefined';

  function stopReading() { if (readEnabled) window.speechSynthesis.cancel(); setSpeaking(null); }
  function stopVoiceTimer() { if (voiceTimer.current !== null) window.clearInterval(voiceTimer.current); voiceTimer.current = null; }
  function releaseAudio() {
    stopVoiceTimer(); voice.current?.cancel(); voice.current = null;
    audioGeneration.current++; if (recorder.current?.state === 'recording') recorder.current.stop();
    stream.current?.getTracks().forEach(t => t.stop()); stream.current = null; recorder.current = null;
  }
  function discardVoice() { const original = voiceDraft.current; voiceDraft.current = null; releaseAudio(); setRecording(false); setSeconds(0); if (original !== null) setDraft(original); setBusy(v => v === 'chat' ? v : ''); }
  function close() { isOpen.current = false; discardVoice(); stopReading(); setOpen(false); requestAnimationFrame(() => launcher.current?.focus()); }
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; releaseAudio(); abort.current?.abort(); if (readEnabled) window.speechSynthesis.cancel(); }; }, []);
  useEffect(() => { if (!open) return; input.current?.focus(); const onEscape = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.stopPropagation(); close(); } }; const outside = (e: PointerEvent) => { if (panel.current && !panel.current.contains(e.target as Node) && !launcher.current?.contains(e.target as Node)) close(); }; document.addEventListener('keydown', onEscape); document.addEventListener('pointerdown', outside); return () => { document.removeEventListener('keydown', onEscape); document.removeEventListener('pointerdown', outside); }; }, [open]);
  useEffect(() => { let active = true; const refresh = () => api<Status>('/assistant/status').then(s => { if (active) { setStatus(s); setError(''); } }).catch(e => { if (active) setError(e.message); }); if (open) refresh(); window.addEventListener('assistant-configured', refresh); return () => { active = false; window.removeEventListener('assistant-configured', refresh); }; }, [open]);
  useEffect(() => { if (!messages.length && !pending) end.current?.parentElement?.scrollTo({ top: 0 }); else end.current?.scrollIntoView({ block: 'nearest', behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); }, [messages, pending, busy, open]);
  useEffect(() => {
    if (!recording) return;
    const start = Date.now(); const tick = window.setInterval(() => setSeconds(Math.floor((Date.now() - start) / 1000)), 500);
    const timer = window.setTimeout(() => recorder.current?.stop(), 60000);
    return () => { window.clearInterval(tick); window.clearTimeout(timer); };
  }, [recording]);
  useEffect(() => { if (readEnabled) window.speechSynthesis.cancel(); setSpeaking(null); }, [lang]);

  function speak(text: string, id: number) {
    if (!readEnabled) { setNotice(c.noVoice); return; }
    stopReading(); const speech = new SpeechSynthesisUtterance(text.replace(/[*#`]/g, ''));
    speech.lang = lang === 'es' ? 'es-PE' : 'en-US'; speech.rate = 1;
    const voice = window.speechSynthesis.getVoices().find(v => v.lang.toLowerCase().startsWith(lang)); if (voice) speech.voice = voice;
    speech.onend = speech.onerror = () => { if (mounted.current) setSpeaking(null); };
    setSpeaking(id); window.speechSynthesis.speak(speech);
  }

  async function send(question = draft) {
    const text = question.trim(); if (!text || busy || recording || !status?.configured) return;
    stopReading(); setError(''); setNotice(''); setBusy('chat'); setPending(text); setDraft('');
    let history = messages.slice(-18).map(({ role, content }) => ({ role, content: content.slice(0, 6000) }));
    while (history.reduce((n, m) => n + m.content.length, 0) > 18000) history = history.slice(2);
    const controller = new AbortController(); abort.current = controller;
    try {
      const result = await api<{ reply: string }>('/assistant/chat', { method: 'POST', signal: controller.signal, body: JSON.stringify({ messages: [...history, { role: 'user', content: text }], language: lang, page }) });
      if (!mounted.current) return;
      const id = Date.now(); setMessages(v => [...v, { role: 'user', content: text, id: id - 1 }, { role: 'assistant', content: result.reply, id }].slice(-50) as Message[]);
      if (autoRead && isOpen.current) speak(result.reply, id);
    } catch (e) { if (mounted.current && (e as Error).name !== 'AbortError') { setError((e as Error).message); setDraft(v => v || text); } }
    finally { if (mounted.current) { setBusy(''); setPending(''); } }
  }

  async function record() {
    if (recording) { stopVoiceTimer(); recorder.current?.stop(); return; }
    if (busy || !status?.configured) return;
    if (!micEnabled) { setError(c.noMic); return; }
    stopReading(); setError(''); setNotice(''); setBusy('starting');
    const generation = ++audioGeneration.current;
    const originalDraft = draft; voiceDraft.current = originalDraft;
    const showTranscript = (text: string) => {
      const combined = (originalDraft.trimEnd() ? originalDraft.trimEnd() + ' ' : '') + text;
      if (combined.length > 6000) throw new Error(c.length);
      setDraft(combined);
    };
    try {
      const media = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (!mounted.current || generation !== audioGeneration.current) { media.getTracks().forEach(t => t.stop()); return; }
      stream.current = media;
      const mime = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/ogg;codecs=opus'].find(t => MediaRecorder.isTypeSupported(t));
      const rec = new MediaRecorder(media, mime ? { mimeType: mime } : undefined); recorder.current = rec;
      let bytes = 0; let tooLarge = false;
      const type = rec.mimeType.split(';')[0];
      const session = createVoiceSession(type, async (audio, signal) => {
        const form = new FormData();
        form.append('audio', audio, type === 'audio/mp4' ? 'voice.m4a' : type === 'audio/ogg' ? 'voice.ogg' : 'voice.webm'); form.append('language', lang);
        const response = await fetch('/api/assistant/transcribe', { method: 'POST', body: form, credentials: 'same-origin', signal });
        if (response.status === 401) window.dispatchEvent(new Event('session-expired'));
        const result = await response.json();
        if (!response.ok) throw Object.assign(new Error(typeof result.detail === 'string' ? result.detail : c.error), { status: response.status });
        return result.text as string;
      }, text => {
        if (mounted.current && generation === audioGeneration.current) { showTranscript(text); setNotice(''); }
      }, () => { if (mounted.current && generation === audioGeneration.current) setNotice(c.liveFallback); });
      voice.current = session;
      rec.ondataavailable = e => { bytes += e.data.size; if (bytes > 10 * 1024 * 1024) { tooLarge = true; if (rec.state === 'recording') rec.stop(); } else session.append(e.data); };
      rec.onerror = () => { if (mounted.current && generation === audioGeneration.current) { discardVoice(); setError(c.deniedMic); } };
      rec.onstop = async () => {
        media.getTracks().forEach(t => t.stop());
        if (!mounted.current || generation !== audioGeneration.current) return;
        stopVoiceTimer();
        setRecording(false); setSeconds(0); recorder.current = null; stream.current = null;
        if (tooLarge || !bytes) { discardVoice(); setError(c.error); return; }
        setBusy('transcribe'); setNotice('');
        try {
          const text = await session.finish();
          if (mounted.current && generation === audioGeneration.current) { showTranscript(text); setNotice(c.review); }
        } catch (e) { if (mounted.current && generation === audioGeneration.current && (e as Error).name !== 'AbortError') setError((e as Error).message); }
        finally { if (mounted.current && generation === audioGeneration.current) { voice.current = null; voiceDraft.current = null; setBusy(''); requestAnimationFrame(() => input.current?.focus({ preventScroll: true })); } }
      };
      rec.start(1000); setRecording(true); setSeconds(0); setBusy('');
      voiceTimer.current = window.setInterval(() => { if (rec.state === 'recording') void session.preview(); }, 4000);
    } catch { if (generation !== audioGeneration.current) return; if (mounted.current) { discardVoice(); setError(c.deniedMic); } else releaseAudio(); }
  }

  return <>
    <button ref={launcher} className="assistant-launcher" hidden={open} aria-label={c.open} aria-expanded={open} aria-controls="sentinel-assistant" onClick={() => { isOpen.current = true; setOpen(true); }}><MessageCircle size={24}/><span>{c.title}</span></button>
    {open && <section ref={panel} id="sentinel-assistant" className="assistant-panel" role="dialog" aria-modal="false" aria-labelledby="assistant-title">
      <header className="assistant-header"><img src={sentinelMark} alt="" width={32} height={36}/><div><h2 id="assistant-title">{c.title}</h2><p><span className={status?.configured ? 'assistant-online' : ''}/>{c.subtitle}</p></div><button className="assistant-icon" title={c.clear} aria-label={c.clear} disabled={!!busy || recording || !messages.length} onClick={() => { setMessages([]); setDraft(''); setError(''); setNotice(''); stopReading(); }}><Plus size={19}/></button><button className="assistant-icon" title={c.close} aria-label={c.close} onClick={close}><X size={20}/></button></header>
      <div className="assistant-model-line"><span>GROQ</span><span>{status?.model || 'Sentinel AI'}</span><button className={'assistant-icon ' + (autoRead ? 'is-selected' : '')} title={c.autoRead} aria-label={c.autoRead} aria-pressed={autoRead} disabled={!readEnabled} onClick={() => { setAutoRead(v => !v); stopReading(); }}>{autoRead ? <Volume2 size={16}/> : <VolumeX size={16}/>}</button></div>
      <div className="assistant-conversation" role="log" aria-live="polite" aria-relevant="additions text" aria-busy={busy === 'chat'}>
        {!messages.length && !pending && <div className="assistant-welcome"><div className="assistant-welcome-mark"><AudioLines size={27}/></div><h3>{c.welcome}</h3><p>{c.intro}</p><div className="assistant-suggestions">{c.suggestions.map(text => <button key={text} disabled={!status?.configured || !!busy} onClick={() => send(text)}>{text}<ArrowUp size={15}/></button>)}</div></div>}
        {messages.map(m => <article key={m.id} className={'assistant-message ' + m.role}><span className="assistant-speaker">{m.role === 'user' ? c.you : c.assistant}</span><div>{m.content}</div>{m.role === 'assistant' && <button className="assistant-read" disabled={!readEnabled} title={speaking === m.id ? c.stopRead : c.read} aria-label={speaking === m.id ? c.stopRead : c.read} onClick={() => speaking === m.id ? stopReading() : speak(m.content, m.id)}>{speaking === m.id ? <Square size={13}/> : <Volume2 size={14}/>}</button>}</article>)}
        {pending && <article className="assistant-message user"><span className="assistant-speaker">{c.you}</span><div>{pending}</div></article>}
        {busy && <p className="assistant-progress" role="status"><LoaderCircle className="spin" size={16}/>{busy === 'chat' ? c.thinking : busy === 'transcribe' ? c.transcribing : c.starting}</p>}
        <div ref={end}/>
      </div>
      {status && !status.configured && <div className="assistant-setup"><p>{c.unavailable}</p>{user.permissions.includes('settings:manage') ? <button onClick={() => { close(); onSettings(); }}><Settings2 size={15}/>{c.adminSetup}</button> : <small>{c.contact}</small>}</div>}
      <div className="assistant-compose">
        {error && <p className="assistant-error" role="alert">{error}</p>}{notice && <p className="assistant-notice" role="status">{notice}</p>}
        {recording && <div className="assistant-recording"><span/>{c.recording} · 0:{String(seconds).padStart(2, '0')}<button className="assistant-icon" title={c.cancelAudio} aria-label={c.cancelAudio} onClick={discardVoice}><X size={16}/></button></div>}
        <form onSubmit={e => { e.preventDefault(); send(); }}><textarea ref={input} aria-label={c.placeholder} placeholder={recording ? c.livePlaceholder : c.placeholder} value={draft} maxLength={6000} rows={2} onChange={e => { setDraft(e.target.value); setNotice(''); }} readOnly={recording} disabled={busy === 'transcribe' || busy === 'starting'} onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); send(); } }}/><div className="assistant-composer-actions"><button type="button" className={'assistant-icon assistant-mic ' + (recording ? 'is-recording' : '')} aria-label={recording ? c.stop : c.record} title={!micEnabled ? c.noMic : recording ? c.stop : c.record} disabled={!!busy || !status?.configured || !micEnabled} onClick={record}>{recording ? <Square size={18}/> : <Mic size={19}/>}</button><button type="submit" className="assistant-send" aria-label={c.send} title={c.send} disabled={!!busy || recording || !draft.trim() || draft.length > 6000 || !status?.configured}><ArrowUp size={20}/></button></div></form>
        <p className="assistant-privacy">{recording ? c.voiceHint : c.privacy}</p><span className="assistant-sr-only">{c.memory}</span>
      </div>
    </section>}
  </>;
}
