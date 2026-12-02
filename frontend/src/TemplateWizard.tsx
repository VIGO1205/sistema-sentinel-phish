import { useState } from 'react';
import { ArrowLeft, ArrowRight, Check, LoaderCircle, WandSparkles } from 'lucide-react';
import { Item, post } from './api';
import { Modal, LoadState, useLoad } from './components';
import { DifficultySelector } from './Difficulty';
import { scenarioIcons, terminalAction } from './Scenario';
import { useT, type TKey } from './i18n';
import './scenario-editor.css';

type Props = { mode: string; departments: Item[]; onClose: () => void; onSaved: (template: Item) => void };
const payload = (values: Item) => Object.fromEntries(['name', 'subject', 'body', 'difficulty', 'message_type', 'scenario', 'variant_key', 'department_id', 'sender_name', 'signature'].map(key => [key, key === 'department_id' ? values[key] || null : values[key]]));

export function TemplateWizard({ mode, departments, onClose, onSaved }: Props) {
  const t = useT();
  const { data: catalog, loading, error: catalogError } = useLoad<Item>('/scenarios');
  const [step, setStep] = useState(1);
  const [values, setValues] = useState<Item>({ scenario: 'document', message_type: 'phishing', difficulty: 1, variant_key: 'auto', department_id: departments[0]?.id || '', provider: 'local', name: '', subject: '', body: '', sender_name: '', signature: '' });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [previewHtml, setPreviewHtml] = useState('');
  const [previewScreen, setPreviewScreen] = useState('landing');
  const [previewKind, setPreviewKind] = useState('email');
  const scenario = catalog?.items.find((item: Item) => item.id === values.scenario);
  const set = (key: string, value: unknown) => setValues(current => ({ ...current, [key]: value }));
  async function showScreen(screen: string) {
    setBusy(true); setError('');
    try {
      const decision = screen === 'feedback-action' ? terminalAction(values) : 'report';
      const response = await post(`/templates/preview?step=${screen.startsWith('feedback') ? 'feedback' : screen}&decision=${decision}`, payload(values));
      setPreviewHtml(response.html); setPreviewScreen(screen); setPreviewKind('page');
    } catch (error) { setError((error as Error).message); }
    finally { setBusy(false); }
  }
  async function next() {
    setBusy(true); setError('');
    try {
      if (step === 1) {
        if (mode === 'generate') {
          const response = await post('/templates/draft', { scenario: values.scenario, variant_key: values.variant_key, message_type: values.message_type, difficulty: values.difficulty, department_id: values.department_id, provider: values.provider });
          setValues(current => ({ ...current, ...response.template }));
        }
        setStep(2);
      } else if (step === 2) {
        const response = await post('/templates/preview', payload(values));
        setValues(current => ({ ...current, ...response.template })); setPreviewHtml(response.html); setPreviewScreen('landing'); setPreviewKind('email'); setStep(3);
      } else {
        onSaved(await post('/templates', payload(values)));
      }
    } catch (error) { setError((error as Error).message); }
    finally { setBusy(false); }
  }
  return <Modal title={mode === 'generate' ? t('tw.title_generate') : t('tw.title_create')} wide className="template-wizard" onClose={onClose} onSubmit={event => { event.preventDefault(); void next(); }} footer={catalog ? <>{step === 1 ? <button type="button" className="button secondary" disabled={busy} onClick={onClose}>{t('common.cancel')}</button> : <button type="button" className="button secondary" disabled={busy} onClick={() => { setError(''); setStep(step - 1); }}><ArrowLeft size={15}/>{t('tw.back')}</button>}<button className="button primary" disabled={busy}>{busy ? <LoaderCircle size={16} className="spin"/> : step === 3 ? <Check size={16}/> : step === 1 && mode === 'generate' ? <WandSparkles size={16}/> : <ArrowRight size={16}/>} {step === 1 ? mode === 'generate' ? t('tw.btn_draft') : t('tw.btn_write') : step === 2 ? t('tw.btn_review') : t('tw.btn_save')}</button></> : undefined}>
    <LoadState loading={loading} error={catalogError}/>
    {catalog && <>
      <ol className="wizard-steps" aria-label={t('tw.steps_aria')}>{(['tw.step1', 'tw.step2', 'tw.step3'] as TKey[]).map((key, index) => <li key={key} aria-current={step === index + 1 ? 'step' : undefined} className={step > index + 1 ? 'complete' : ''}><span>{step > index + 1 ? <Check size={13}/> : index + 1}</span>{t(key)}</li>)}</ol>
      <div className="wizard-body"><fieldset disabled={busy} className="wizard-fieldset">
        {step === 1 && <>
          <div className="wizard-section-heading"><h3>{t('tw.s1_title')}</h3><p>{t('tw.s1_hint')}</p></div>
          <div className="scenario-options" role="radiogroup" aria-label={t('tw.scenario_aria')}>{catalog.items.map((item: Item) => { const Icon = scenarioIcons[item.id]; return <label className={`scenario-option ${values.scenario === item.id ? 'selected' : ''}`} key={item.id}><input type="radio" name="scenario" value={item.id} checked={values.scenario === item.id} onChange={() => setValues(current => ({ ...current, scenario: item.id, variant_key: 'auto' }))}/><Icon size={20}/><span><strong>{item.label}</strong><small>{item.description}</small></span></label>; })}</div>
          <div className="wizard-field-grid"><label className="field"><span>{t('tw.msg_type')}</span><select aria-label={t('tw.msg_type')} value={values.message_type} onChange={event => set('message_type', event.target.value)}><option value="phishing">{t('tpl.type_phishing')}</option><option value="legitimate">{t('cf.legit')}</option></select><small>{t('tw.control_hint')}</small></label><label className="field"><span>{t('tw.variant')}</span><select aria-label={t('tw.variant')} value={values.variant_key} onChange={event => set('variant_key', event.target.value)}><option value="auto">{t('tw.variant_auto')}</option>{scenario?.variants.map((item: Item) => <option key={item.id} value={item.id}>{item.label}</option>)}</select><small>{t('tw.variant_hint')}</small></label></div>
          <div className="field"><span>{t('tw.level')}</span><DifficultySelector value={values.difficulty} onChange={level => set('difficulty', level)}/></div>
          <div className="wizard-field-grid"><label className="field"><span>{t('tw.area')}</span><select aria-label={t('tw.area')} required={mode === 'generate'} value={values.department_id} onChange={event => set('department_id', event.target.value)}><option value="">{t('tw.select_area')}</option>{departments.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>{mode === 'generate' && <label className="field"><span>{t('tw.engine')}</span><select aria-label={t('tw.engine')} value={values.provider} onChange={event => set('provider', event.target.value)}><option value="local">{t('tw.engine_local')}</option><option value="langflow">{t('tw.engine_langflow')}</option><option value="llm">{t('tw.engine_llm')}</option></select></label>}</div>
          <div className="scenario-rule"><strong>{t('tw.eval_title')}</strong><p>{scenario?.action_label}. {t('tw.eval_rule')}</p><small>{t('tw.eval_note')}</small></div>
        </>}
        {step === 2 && <><div className="wizard-section-heading"><h3>{t('tw.s2_title')}</h3><p>{t('tw.s2_hint')}</p></div>
          <label className="field"><span>{t('tw.name')}</span><input required minLength={3} maxLength={150} value={values.name} onChange={event => set('name', event.target.value)}/></label>
          <div className="wizard-field-grid"><label className="field"><span>{t('tw.subject')}</span><input required minLength={3} maxLength={200} value={values.subject} onChange={event => set('subject', event.target.value)}/></label><label className="field"><span>{t('tw.sender')}</span><input maxLength={80} value={values.sender_name} onChange={event => set('sender_name', event.target.value)} placeholder={t('tw.sender_ph')}/><small>{t('tw.sender_hint')}</small></label></div>
          <label className="field"><span>{t('tw.body')}</span><textarea required rows={8} minLength={20} maxLength={6000} value={values.body} onChange={event => set('body', event.target.value)}/><small>{t('tw.body_help', { name: '{{nombre}}', area: '{{area}}' })}</small></label>
          <label className="field"><span>{t('tw.signature')}</span><input maxLength={200} value={values.signature} onChange={event => set('signature', event.target.value)} placeholder={t('tw.signature_ph')}/></label>
        </>}
        {step === 3 && <><div className="wizard-section-heading"><h3>{t('tw.s3_title')}</h3><p>{t('tw.s3_hint')}</p></div>
          <div className="wizard-preview-tabs" role="tablist" aria-label={t('tw.tabs_aria')}><button type="button" role="tab" aria-selected={previewKind === 'email'} onClick={() => setPreviewKind('email')}>{t('tw.tab_email')}</button><button type="button" role="tab" aria-selected={previewKind === 'page'} onClick={() => setPreviewKind('page')}>{t('tw.tab_page')}</button></div>
          {previewKind === 'email' ? <div className="email-sample"><div className="email-sample-header"><strong>{values.design?.brand}</strong><span>{scenario?.label}</span></div><small className="muted">{t('tpl.from', { sender: values.sender_name || t('tw.sender_default') })}</small><h3>{values.subject}</h3><div className="mail-body">{values.body}{values.signature && `\n\n${values.signature}`}</div><span className="sample-email-button">{values.design?.cta}</span><small>{t('tw.not_recognize')}</small></div> : <><label className="field"><span>{t('tw.screen')}</span><select aria-label={t('tw.screen')} value={previewScreen} onChange={event => { void showScreen(event.target.value); }}><option value="landing">{t('tw.scr_landing')}</option>{values.scenario === 'document' && values.message_type === 'phishing' && <option value="login">{t('tw.scr_login')}</option>}<option value="feedback">{t('tw.scr_feedback')}</option><option value="feedback-action">{t('tw.scr_action')}</option></select></label><iframe title={t('tw.frame_title')} className="scenario-preview-frame" srcDoc={previewHtml} sandbox=""/><p className="wizard-preview-note">{t('tw.preview_note')}</p></>}
          <details className="scenario-criteria"><summary>{t('tw.criteria')}</summary><p>{values.message_type === 'phishing' ? scenario?.criteria.phishing : scenario?.criteria.legitimate}</p><ul>{values.design?.clues?.map((clue: string) => <li key={clue}>{clue}</li>)}</ul></details>
        </>}
      </fieldset>{error && <p className="form-error" role="alert">{error}</p>}</div>
      
    </>}
  </Modal>;
}
