import { useState } from 'react';
import { AlertCircle, Send } from 'lucide-react';
import { Item, post } from './api';
import { LoadState, Modal, SearchBox, useLoad } from './components';
import { DifficultyBadge } from './Difficulty';
import { MessageType } from './ExerciseResults';
import { ScenarioTag } from './Scenario';
import './scenario-editor.css';

type Props = { departments: Item[]; onClose: () => void; onSaved: () => void };

export function CampaignForm(props: Props) {
  const { data, error, loading } = useLoad<Item[]>('/templates');
  if (loading || error) return <Modal title="Nueva campaña" onClose={props.onClose}><LoadState loading={loading} error={error}/></Modal>;
  return <CampaignEditor {...props} templates={data || []}/>;
}

function CampaignEditor({ departments, templates, onClose, onSaved }: Props & { templates: Item[] }) {
  const [name, setName] = useState('');
  const [departmentId, setDepartmentId] = useState('');
  const [selected, setSelected] = useState<string[]>(templates[0] ? [templates[0].id] : []);
  const [q, setQ] = useState('');
  const [scheduledAt, setScheduledAt] = useState('');
  const [authorized, setAuthorized] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const pool = templates.filter(item => selected.includes(item.id));
  const levels = [...new Set(pool.map(item => item.difficulty))].sort();
  const scenarios = [...new Set(pool.map(item => item.scenario))];
  const controls = pool.filter(item => item.message_type === 'legitimate').length;
  const visible = templates.filter(item => `${item.name} ${item.scenario_label} ${item.subject}`.toLowerCase().includes(q.toLowerCase()));
  return <Modal title="Nueva campaña" wide onClose={onClose} onSubmit={async event => {
      event.preventDefault(); if (!pool.length) return;
      setBusy(true); setError('');
      try { await post('/campaigns', { name, department_id: departmentId || null, template_id: pool[0].id, template_ids: pool.map(item => item.id), scheduled_at: scheduledAt ? new Date(scheduledAt).toISOString() : null, authorized }); onSaved(); onClose(); }
      catch (error) { setError((error as Error).message); } finally { setBusy(false); }
    }} footer={<> <button className="button secondary" type="button" disabled={busy} onClick={onClose}>Cancelar</button><button className="button primary" disabled={busy || !pool.length}><Send size={16}/>{busy ? 'Creando…' : 'Crear campaña'}</button></>}>
    
      <p className="form-description">Selecciona una o varias experiencias. Cada participante recibe una variante fija, con el nivel y tipo de su plantilla.</p>
      <div className="campaign-editor-fields">
        <label className="field"><span>Nombre de la campaña *</span><input required minLength={3} maxLength={150} placeholder="Ej. Reconocimiento de solicitudes · Finanzas" value={name} onChange={event => setName(event.target.value)}/></label>
        <label className="field"><span>Área destinataria</span><select value={departmentId} onChange={event => setDepartmentId(event.target.value)}><option value="">Todas las áreas</option>{departments.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
        <div className="campaign-composition"><div className="wizard-section-heading"><h3>Composición de la campaña</h3><p>Hasta 20 plantillas. Combina escenarios, variantes y controles legítimos para evaluar decisiones diferentes.</p></div>
          <SearchBox value={q} onChange={setQ} placeholder="Buscar experiencia para la campaña…"/>
          <div className="composition-list" role="group" aria-label="Experiencias de la campaña">{visible.map(item => <label key={item.id} className={`composition-option ${selected.includes(item.id) ? 'selected' : ''}`}><input type="checkbox" aria-label={`Incluir ${item.name}`} checked={selected.includes(item.id)} disabled={!selected.includes(item.id) && selected.length >= 20} onChange={event => setSelected(current => event.target.checked ? [...current, item.id] : current.filter(id => id !== item.id))}/><span><strong>{item.name}</strong><small>{item.scenario_label} · Variante {item.variant_key?.toUpperCase()} · Nivel {item.difficulty} · {item.message_type === 'legitimate' ? 'Control legítimo' : 'Phishing'}</small></span></label>)}</div>
          {!visible.length && <p className="description">No hay experiencias con esa búsqueda.</p>}
          <div className="composition-summary" aria-live="polite"><strong>{pool.length} plantillas · {scenarios.length} escenarios · {controls} controles legítimos</strong><p>Niveles heredados: {levels.length ? levels.join(', ') : 'Selecciona una plantilla'}. No existe un nivel adicional de campaña.</p><p>La asignación equilibra las variantes y prioriza experiencias que la persona no haya recibido. Si todas se han utilizado, se registra la repetición. Cada entrega conserva su asignación al reintentar.</p>{pool.length === 1 && <small>Con una sola plantilla todos recibirán esa experiencia. Selecciona más variantes para alternar.</small>}</div>
          {!!pool.length && <details className="campaign-message-preview"><summary>Ver las experiencias seleccionadas</summary>{pool.map(item => <div key={item.id} className="composition-preview"><ScenarioTag scenario={item.scenario} label={item.scenario_label} variant={item.variant_key}/><DifficultyBadge level={item.difficulty}/><MessageType type={item.message_type}/><strong>{item.subject}</strong><pre>{item.body}{item.signature && `\n\n${item.signature}`}</pre></div>)}</details>}
        </div>
        <label className="field"><span>Programar para (hora local)</span><input type="datetime-local" value={scheduledAt} onChange={event => setScheduledAt(event.target.value)}/><small>Opcional. n8n ejecutará la campaña cuando llegue su fecha.</small></label>
        <label className="field check-field"><input type="checkbox" checked={authorized} onChange={event => setAuthorized(event.target.checked)} required/><span>Confirmo la autorización de esta simulación y el consentimiento de los destinatarios.</span></label>
      </div>
      {error && <p className="form-error" role="alert"><AlertCircle size={16}/>{error}</p>}
      
    
  </Modal>;
}
