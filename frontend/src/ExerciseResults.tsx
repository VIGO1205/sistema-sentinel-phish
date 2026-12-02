import { Item, date } from './api';
import { LoadState, Modal, useLoad } from './components';
import './exercises.css';
import { ScenarioTag } from './Scenario';
import { ScenarioComparisons } from './ScenarioComparisons';

export function MessageType({ type }: { type: string }) {
  return <span className={`message-type ${type === 'legitimate' ? 'is-control' : ''}`}>{type === 'mixed' ? 'Composición mixta' : type === 'legitimate' ? 'Control legítimo' : 'Simulación de phishing'}</span>;
}

export function EvaluationSummary({ data }: { data: Item }) {
  return <section className="evaluation-summary" aria-label="Evaluación de decisiones"><div className="evaluation-title"><strong>Decisiones del participante</strong><small>La primera decisión determina el resultado. Sin respuesta queda pendiente.</small></div><dl>
    <div><dt>Aciertos</dt><dd>{data.correct}</dd></div><div><dt>Phishing no identificado</dt><dd>{data.missed}</dd></div><div><dt>Falsas alarmas</dt><dd>{data.false_positives}</dd></div><div><dt>Intentos de envío</dt><dd>{data.submissions}</dd></div><div><dt>Sin decisión</dt><dd>{data.pending}</dd></div>
  </dl><p>{data.evaluated_decisions ? `${data.accuracy}% de aciertos sobre ${data.evaluated_decisions} decisiones.` : 'Todavía no hay decisiones clasificadas en este alcance.'} {data.legacy > 0 && `${data.legacy} entregas históricas conservan sus eventos sin clasificación retrospectiva.`}</p><p>Aprobaciones: {data.approvals||0} · Confirmaciones: {data.acknowledgements||0} · Rechazos: {data.declines||0}</p></section>;
}

export function CampaignResults({ id, onClose }: { id: string; onClose: () => void }) {
  const { data, loading, error } = useLoad<Item>(`/campaigns/${id}/results`);
  return <Modal title={data ? `Resultados · ${data.campaign.name}` : 'Resultados de la campaña'} wide className="results-modal" onClose={onClose}>
    <LoadState loading={loading} error={error}/>
    {data && <div className="exercise-results">
      <div className="results-context"><MessageType type={data.campaign.message_type}/><span>{data.campaign.delivered} entregas · Niveles {data.campaign.difficulty_levels?.join(', ')}</span></div>
      <EvaluationSummary data={data.campaign}/>
      <div className="table-scroll"><table className="results-table"><colgroup><col style={{width:'26%'}}/><col style={{width:'26%'}}/><col style={{width:'16%'}}/><col style={{width:'16%'}}/><col style={{width:'16%'}}/></colgroup><thead><tr><th scope="col">Participante</th><th scope="col">Resultado</th><th scope="col">Decisión</th><th scope="col">Acción</th><th scope="col">Reporte</th></tr></thead><tbody>{data.items.map((item: Item) => <tr key={item.id}>
        <td><strong className="results-person">{item.participant}</strong><small className="cell-sub">{item.email}</small><ScenarioTag scenario={item.scenario} label={item.scenario_label} variant={item.variant_key}/><small className="cell-sub">Nivel {item.difficulty} · {item.message_type==='legitimate'?'Control legítimo':'Phishing'}{item.repeated_experience?' · Repetida':''}</small></td>
        <td><span className={`result-assessment ${item.assessment === 'Identificación correcta' ? 'correct' : item.assessment === 'Sin decisión' || item.assessment === 'Histórico sin clasificación' ? 'pending' : 'review'}`}>{item.assessment}</span></td>
        <td><span className="result-assessment">{item.decision_label}</span></td><td><EventDate value={item.submitted_at||item.approved_at||item.acknowledged_at||item.declined_at||item.clicked_at}/></td><td><EventDate value={item.reported_at}/></td>
      </tr>)}</tbody></table>{!data.items.length && <p className="state">La campaña todavía no tiene entregas.</p>}</div><ScenarioComparisons data={data.campaign}/><p className="wizard-preview-note">Asignaciones repetidas: {data.campaign.repeated_experiences}. Las variantes y niveles se conservan por entrega.</p>
    </div>}
  </Modal>;
}

function EventDate({ value }: { value: string | null }) {
  if (!value) return <span className="results-no-event" aria-label="Sin evento">—</span>;
  const [day, ...clock] = date(value).split(',');
  return <time className="results-event" dateTime={value.endsWith('Z') ? value : value + 'Z'}><span>{day}</span><small>{clock.join(',').trim()}</small></time>;
}
