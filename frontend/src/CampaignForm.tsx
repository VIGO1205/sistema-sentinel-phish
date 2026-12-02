import { useState } from 'react';
import { AlertCircle, Send } from 'lucide-react';
import { Item, post } from './api';
import { LoadState, Modal, SearchBox, useLoad } from './components';
import { DifficultyBadge } from './Difficulty';
import { MessageType } from './ExerciseResults';
import { ScenarioTag } from './Scenario';
import { useT } from './i18n';
import './scenario-editor.css';

type Props = { departments: Item[]; onClose: () => void; onSaved: () => void };

export function CampaignForm(props: Props) {
  const t = useT();
  const { data, error, loading } = useLoad<Item[]>('/templates');
  if (loading || error) return <Modal title={t('campaign.new')} onClose={props.onClose}><LoadState loading={loading} error={error}/></Modal>;
  return <CampaignEditor {...props} templates={data || []}/>;
}

function CampaignEditor({ departments, templates, onClose, onSaved }: Props & { templates: Item[] }) {
  const t = useT();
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
  return <Modal title={t('campaign.new')} wide onClose={onClose} onSubmit={async event => {
      event.preventDefault(); if (!pool.length) return;
      setBusy(true); setError('');
      try { await post('/campaigns', { name, department_id: departmentId || null, template_id: pool[0].id, template_ids: pool.map(item => item.id), scheduled_at: scheduledAt ? new Date(scheduledAt).toISOString() : null, authorized }); onSaved(); onClose(); }
      catch (error) { setError((error as Error).message); } finally { setBusy(false); }
    }} footer={<> <button className="button secondary" type="button" disabled={busy} onClick={onClose}>{t('common.cancel')}</button><button className="button primary" disabled={busy || !pool.length}><Send size={16}/>{busy ? t('cf.creating') : t('cf.create')}</button></>}>
    
      <p className="form-description">{t('cf.description')}</p>
      <div className="campaign-editor-fields">
        <label className="field"><span>{t('cf.name')}</span><input required minLength={3} maxLength={150} placeholder={t('cf.name_ph')} value={name} onChange={event => setName(event.target.value)}/></label>
        <label className="field"><span>{t('cf.target')}</span><select value={departmentId} onChange={event => setDepartmentId(event.target.value)}><option value="">{t('common.all_areas')}</option>{departments.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
        <div className="campaign-composition"><div className="wizard-section-heading"><h3>{t('cf.composition')}</h3><p>{t('cf.composition_hint')}</p></div>
          <SearchBox value={q} onChange={setQ} placeholder={t('cf.search')}/>
          <div className="composition-list" role="group" aria-label={t('cf.group_aria')}>{visible.map(item => <label key={item.id} className={`composition-option ${selected.includes(item.id) ? 'selected' : ''}`}><input type="checkbox" aria-label={t('cf.include', { name: item.name })} checked={selected.includes(item.id)} disabled={!selected.includes(item.id) && selected.length >= 20} onChange={event => setSelected(current => event.target.checked ? [...current, item.id] : current.filter(id => id !== item.id))}/><span><strong>{item.name}</strong><small>{t('cf.option_meta', { scenario: item.scenario_label, variant: item.variant_key?.toUpperCase() || '', level: item.difficulty, type: item.message_type === 'legitimate' ? t('cf.legit') : t('cf.phishing') })}</small></span></label>)}</div>
          {!visible.length && <p className="description">{t('cf.none')}</p>}
          <div className="composition-summary" aria-live="polite"><strong>{t('cf.summary', { templates: pool.length, scenarios: scenarios.length, controls })}</strong><p>{t('cf.levels', { levels: levels.length ? levels.join(', ') : t('cf.select_template') })}</p><p>{t('cf.assignment')}</p>{pool.length === 1 && <small>{t('cf.single')}</small>}</div>
          {!!pool.length && <details className="campaign-message-preview"><summary>{t('cf.preview')}</summary>{pool.map(item => <div key={item.id} className="composition-preview"><ScenarioTag scenario={item.scenario} label={item.scenario_label} variant={item.variant_key}/><DifficultyBadge level={item.difficulty}/><MessageType type={item.message_type}/><strong>{item.subject}</strong><pre>{item.body}{item.signature && `\n\n${item.signature}`}</pre></div>)}</details>}
        </div>
        <label className="field"><span>{t('cf.schedule')}</span><input type="datetime-local" value={scheduledAt} onChange={event => setScheduledAt(event.target.value)}/><small>{t('cf.schedule_hint')}</small></label>
        <label className="field check-field"><input type="checkbox" checked={authorized} onChange={event => setAuthorized(event.target.checked)} required/><span>{t('cf.authorize')}</span></label>
      </div>
      {error && <p className="form-error" role="alert"><AlertCircle size={16}/>{error}</p>}
      
    
  </Modal>;
}
