import { useState } from 'react';
import { ArrowLeft, ArrowRight, Check, LoaderCircle, WandSparkles } from 'lucide-react';
import { Item, post } from './api';
import { Modal, LoadState, useLoad } from './components';
import { DifficultySelector } from './Difficulty';
import { scenarioIcons, terminalAction } from './Scenario';
import './scenario-editor.css';

type Props = { mode: string; departments: Item[]; onClose: () => void; onSaved: (template: Item) => void };
const payload = (values: Item) => Object.fromEntries(['name', 'subject', 'body', 'difficulty', 'message_type', 'scenario', 'variant_key', 'department_id', 'sender_name', 'signature'].map(key => [key, key === 'department_id' ? values[key] || null : values[key]]));

export function TemplateWizard({ mode, departments, onClose, onSaved }: Props) {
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
  return <Modal title={mode === 'generate' ? 'Generar experiencia de aprendizaje' : 'Crear experiencia de aprendizaje'} wide className="template-wizard" onClose={onClose} onSubmit={event => { event.preventDefault(); void next(); }} footer={catalog ? <>{step === 1 ? <button type="button" className="button secondary" disabled={busy} onClick={onClose}>Cancelar</button> : <button type="button" className="button secondary" disabled={busy} onClick={() => { setError(''); setStep(step - 1); }}><ArrowLeft size={15}/>Volver</button>}<button className="button primary" disabled={busy}>{busy ? <LoaderCircle size={16} className="spin"/> : step === 3 ? <Check size={16}/> : step === 1 && mode === 'generate' ? <WandSparkles size={16}/> : <ArrowRight size={16}/>} {step === 1 ? mode === 'generate' ? 'Generar borrador' : 'Redactar mensaje' : step === 2 ? 'Revisar experiencia' : 'Guardar plantilla'}</button></> : undefined}>
    <LoadState loading={loading} error={catalogError}/>
    {catalog && <>
      <ol className="wizard-steps" aria-label="Pasos de creación">{['Escenario y nivel', 'Mensaje', 'Revisión y guardado'].map((label, index) => <li key={label} aria-current={step === index + 1 ? 'step' : undefined} className={step > index + 1 ? 'complete' : ''}><span>{step > index + 1 ? <Check size={13}/> : index + 1}</span>{label}</li>)}</ol>
      <div className="wizard-body"><fieldset disabled={busy} className="wizard-fieldset">
        {step === 1 && <>
          <div className="wizard-section-heading"><h3>¿Qué situación quieres evaluar?</h3><p>El escenario define la experiencia; el nivel define la sutileza de las señales.</p></div>
          <div className="scenario-options" role="radiogroup" aria-label="Escenario de aprendizaje">{catalog.items.map((item: Item) => { const Icon = scenarioIcons[item.id]; return <label className={`scenario-option ${values.scenario === item.id ? 'selected' : ''}`} key={item.id}><input type="radio" name="scenario" value={item.id} checked={values.scenario === item.id} onChange={() => setValues(current => ({ ...current, scenario: item.id, variant_key: 'auto' }))}/><Icon size={20}/><span><strong>{item.label}</strong><small>{item.description}</small></span></label>; })}</div>
          <div className="wizard-field-grid"><label className="field"><span>Tipo de mensaje</span><select aria-label="Tipo de mensaje" value={values.message_type} onChange={event => set('message_type', event.target.value)}><option value="phishing">Simulación de phishing</option><option value="legitimate">Control legítimo</option></select><small>Los controles permiten medir falsas alarmas.</small></label><label className="field"><span>Variante de la experiencia</span><select aria-label="Variante de la experiencia" value={values.variant_key} onChange={event => set('variant_key', event.target.value)}><option value="auto">Automática · Alternar A, B y C</option>{scenario?.variants.map((item: Item) => <option key={item.id} value={item.id}>{item.label}</option>)}</select><small>Se fija antes del envío; no cambia al abrir el enlace.</small></label></div>
          <div className="field"><span>Nivel de la plantilla</span><DifficultySelector value={values.difficulty} onChange={level => set('difficulty', level)}/></div>
          <div className="wizard-field-grid"><label className="field"><span>Área de la práctica</span><select aria-label="Área de la práctica" required={mode === 'generate'} value={values.department_id} onChange={event => set('department_id', event.target.value)}><option value="">Seleccionar área</option>{departments.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>{mode === 'generate' && <label className="field"><span>Motor de generación</span><select aria-label="Motor de generación" value={values.provider} onChange={event => set('provider', event.target.value)}><option value="local">Reglas locales · Disponible</option><option value="langflow">LangFlow · Requiere configuración</option><option value="llm">LLM con LangChain · Requiere API key</option></select></label>}</div>
          <div className="scenario-rule"><strong>Qué se evalúa</strong><p>{scenario?.action_label}. Reportar una simulación es un acierto; reportar un control legítimo es una falsa alarma. Sin decisión queda pendiente.</p><small>Las aprobaciones también permiten rechazar la solicitud. No se realizan cambios reales en cuentas ni procesos.</small></div>
        </>}
        {step === 2 && <><div className="wizard-section-heading"><h3>Revisa el mensaje que recibirá el participante</h3><p>Puedes ajustar la redacción. La página y las acciones se mantienen dentro del escenario elegido.</p></div>
          <label className="field"><span>Nombre de la plantilla</span><input required minLength={3} maxLength={150} value={values.name} onChange={event => set('name', event.target.value)}/></label>
          <div className="wizard-field-grid"><label className="field"><span>Asunto del mensaje</span><input required minLength={3} maxLength={200} value={values.subject} onChange={event => set('subject', event.target.value)}/></label><label className="field"><span>Nombre visible del remitente</span><input maxLength={80} value={values.sender_name} onChange={event => set('sender_name', event.target.value)} placeholder="Ej. Coordinación del equipo"/><small>El correo de envío sigue siendo el configurado en el servidor.</small></label></div>
          <label className="field"><span>Contenido del mensaje</span><textarea required rows={8} minLength={20} maxLength={6000} value={values.body} onChange={event => set('body', event.target.value)}/><small>Usa {'{{nombre}}'} y {'{{area}}'}. El sistema incorpora el enlace local y el reporte.</small></label>
          <label className="field"><span>Firma</span><input maxLength={200} value={values.signature} onChange={event => set('signature', event.target.value)} placeholder="Ej. Coordinación de Finanzas"/></label>
        </>}
        {step === 3 && <><div className="wizard-section-heading"><h3>Comprueba el recorrido antes de guardar</h3><p>Vista previa sin registro de eventos. El borrador todavía no se ha guardado como plantilla.</p></div>
          <div className="wizard-preview-tabs" role="tablist" aria-label="Vistas de la experiencia"><button type="button" role="tab" aria-selected={previewKind === 'email'} onClick={() => setPreviewKind('email')}>Correo</button><button type="button" role="tab" aria-selected={previewKind === 'page'} onClick={() => setPreviewKind('page')}>Página del participante</button></div>
          {previewKind === 'email' ? <div className="email-sample"><div className="email-sample-header"><strong>{values.design?.brand}</strong><span>{scenario?.label}</span></div><small className="muted">De: {values.sender_name || 'Remitente configurado'}</small><h3>{values.subject}</h3><div className="mail-body">{values.body}{values.signature && `\n\n${values.signature}`}</div><span className="sample-email-button">{values.design?.cta}</span><small>¿No reconoces la solicitud? Reportar mensaje</small></div> : <><label className="field"><span>Pantalla de la vista previa</span><select aria-label="Pantalla de la vista previa" value={previewScreen} onChange={event => { void showScreen(event.target.value); }}><option value="landing">Página de entrada</option>{values.scenario === 'document' && values.message_type === 'phishing' && <option value="login">Formulario de acceso</option>}<option value="feedback">Resultado al reportar</option><option value="feedback-action">Resultado de la acción principal</option></select></label><iframe title="Vista previa de la experiencia" className="scenario-preview-frame" srcDoc={previewHtml} sandbox=""/><p className="wizard-preview-note">Usa el selector para cambiar de pantalla. Los controles de la vista previa no registran decisiones.</p></>}
          <details className="scenario-criteria"><summary>Criterios de evaluación y señales del ejercicio</summary><p>{values.message_type === 'phishing' ? scenario?.criteria.phishing : scenario?.criteria.legitimate}</p><ul>{values.design?.clues?.map((clue: string) => <li key={clue}>{clue}</li>)}</ul></details>
        </>}
      </fieldset>{error && <p className="form-error" role="alert">{error}</p>}</div>
      
    </>}
  </Modal>;
}
