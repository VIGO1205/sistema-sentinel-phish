import { Item } from './api';
import { LoadState, Modal, useLoad } from './components';
import './exercises.css';
import { ScenarioTag } from './Scenario';
import { ScenarioComparisons } from './ScenarioComparisons';
import { dateLocale, translate, useT, type TKey } from './i18n';

const assessKeys: Record<string, TKey> = { 'Identificación correcta': 'er.assess.correct', 'Phishing no identificado': 'er.assess.missed', 'Falsa alarma': 'er.assess.false_positive', 'Sin decisión': 'er.assess.pending', 'Histórico sin clasificación': 'er.assess.legacy' };
const decisionKeys: Record<string, TKey> = { report: 'er.dec.report', trust: 'er.dec.trust', submit: 'er.dec.submit', approve: 'er.dec.approve', acknowledge: 'er.dec.acknowledge', reject: 'er.dec.reject' };
/* El backend envía la etiqueta en español; se traduce por coincidencia exacta y, si no se reconoce, se muestra tal cual. */
export const assessmentLabel = (text: string) => assessKeys[text] ? translate(assessKeys[text]) : text;

export function MessageType({ type }: { type: string }) {
  const t = useT();
  return <span className={`message-type ${type === 'legitimate' ? 'is-control' : ''}`}>{type === 'mixed' ? t('er.mixed') : type === 'legitimate' ? t('cf.legit') : t('tpl.type_phishing')}</span>;
}

export function EvaluationSummary({ data }: { data: Item }) {
  const t = useT();
  return <section className="evaluation-summary" aria-label={t('er.eval_aria')}><div className="evaluation-title"><strong>{t('er.eval_title')}</strong><small>{t('er.eval_hint')}</small></div><dl>
    <div><dt>{t('ct.correct')}</dt><dd>{data.correct}</dd></div><div><dt>{t('er.missed_phishing')}</dt><dd>{data.missed}</dd></div><div><dt>{t('ct.false_pos')}</dt><dd>{data.false_positives}</dd></div><div><dt>{t('er.submissions')}</dt><dd>{data.submissions}</dd></div><div><dt>{t('ct.pending')}</dt><dd>{data.pending}</dd></div>
  </dl><p>{data.evaluated_decisions ? t('er.accuracy', { pct: data.accuracy, n: data.evaluated_decisions }) : t('er.no_decisions')} {data.legacy > 0 && t('er.legacy', { n: data.legacy })}</p><p>{t('er.counts', { a: data.approvals||0, c: data.acknowledgements||0, d: data.declines||0 })}</p></section>;
}

export function CampaignResults({ id, onClose }: { id: string; onClose: () => void }) {
  const t = useT();
  const { data, loading, error } = useLoad<Item>(`/campaigns/${id}/results`);
  return <Modal title={data ? t('er.title_named', { name: data.campaign.name }) : t('er.title')} wide className="results-modal" onClose={onClose}>
    <LoadState loading={loading} error={error}/>
    {data && <div className="exercise-results">
      <div className="results-context"><MessageType type={data.campaign.message_type}/><span>{t('er.context', { n: data.campaign.delivered, levels: data.campaign.difficulty_levels?.join(', ') || '' })}</span></div>
      <EvaluationSummary data={data.campaign}/>
      <div className="table-scroll"><table className="results-table"><colgroup><col style={{width:'26%'}}/><col style={{width:'26%'}}/><col style={{width:'16%'}}/><col style={{width:'16%'}}/><col style={{width:'16%'}}/></colgroup><thead><tr><th scope="col">{t('participants.col.participant')}</th><th scope="col">{t('participants.h.result')}</th><th scope="col">{t('er.col_decision')}</th><th scope="col">{t('er.col_action')}</th><th scope="col">{t('participants.h.reported')}</th></tr></thead><tbody>{data.items.map((item: Item) => <tr key={item.id}>
        <td><strong className="results-person">{item.participant}</strong><small className="cell-sub">{item.email}</small><ScenarioTag scenario={item.scenario} label={item.scenario_label} variant={item.variant_key}/><small className="cell-sub">{t('er.row_meta', { level: item.difficulty, type: item.message_type==='legitimate' ? t('cf.legit') : t('cf.phishing') })}{item.repeated_experience ? ` · ${t('er.repeated')}` : ''}</small></td>
        <td><span className={`result-assessment ${item.assessment === 'Identificación correcta' ? 'correct' : item.assessment === 'Sin decisión' || item.assessment === 'Histórico sin clasificación' ? 'pending' : 'review'}`}>{assessmentLabel(item.assessment)}</span></td>
        <td><span className="result-assessment">{item.decision ? (decisionKeys[item.decision] ? t(decisionKeys[item.decision]) : item.decision_label) : t('ct.pending')}</span></td><td><EventDate value={item.submitted_at||item.approved_at||item.acknowledged_at||item.declined_at||item.clicked_at}/></td><td><EventDate value={item.reported_at}/></td>
      </tr>)}</tbody></table>{!data.items.length && <p className="state">{t('er.empty')}</p>}</div><ScenarioComparisons data={data.campaign}/><p className="wizard-preview-note">{t('er.repeated_note', { n: data.campaign.repeated_experiences })}</p>
    </div>}
  </Modal>;
}

function EventDate({ value }: { value: string | null }) {
  const t = useT();
  if (!value) return <span className="results-no-event" aria-label={t('er.no_event')}>—</span>;
  const iso = value.endsWith('Z') ? value : value + 'Z';
  const when = new Date(iso);
  return <time className="results-event" dateTime={iso}><span>{when.toLocaleDateString(dateLocale(), { dateStyle: 'medium' })}</span><small>{when.toLocaleTimeString(dateLocale(), { timeStyle: 'short' })}</small></time>;
}
