import { useEffect, useState } from 'react';
import { ArrowUpRight, FlaskConical, LoaderCircle, Sparkles, RefreshCw } from 'lucide-react';
import { Item, post } from './api';
import { LoadState, PageTitle, useLoad } from './components';
import { DifficultyBadge } from './Difficulty';
import { useT } from './i18n';
import './lab.css';

export function LabPage() {
  const t = useT();
  const [revision, setRevision] = useState(0);
  const {data, loading, error} = useLoad<Item>('/lab/overview', revision);
  useEffect(()=>{const refresh=()=>setRevision(value=>value+1);window.addEventListener('focus',refresh);return()=>window.removeEventListener('focus',refresh);},[]);
  const [dataset, setDataset] = useState('');
  const [participant, setParticipant] = useState('');
  const [result, setResult] = useState<Item|null>(null);
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState('');
  const datasetId = dataset || data?.active?.dataset_id || data?.datasets[0]?.id || '';
  const {data: people, loading:peopleLoading} = useLoad<Item[]>(datasetId ? `/lab/datasets/${datasetId}/participants` : null);
  const personId = participant || people?.[0]?.participant_id || '';
  const labUrl = new URL(data?.lab_url || 'http://localhost:8501');
  if (['localhost','127.0.0.1'].includes(location.hostname)) labUrl.hostname = location.hostname;
  return <>
    <PageTitle eyebrow={t('lab.eyebrow')} title={t('nav.lab')} description={t('lab.description')}><button className="button secondary" onClick={()=>setRevision(value=>value+1)} disabled={loading}><RefreshCw size={15}/>{t('lab.refresh')}</button><a className="button primary" href={labUrl.href} target="_blank" rel="noreferrer"><FlaskConical size={17}/>{t('lab.open')}<ArrowUpRight size={16}/></a></PageTitle>
    <LoadState loading={loading} error={error}/>
    {data&&<>
      <div className="lab-scope"><FlaskConical size={19}/><div><strong>{t('lab.scope_title')}</strong><p>{t('lab.scope_body')}</p></div></div>
      <div className="summary-line"><span><strong>{data.datasets.length}</strong> {t('lab.datasets')}</span><span><strong>{data.runs.filter((r:Item)=>r.status==='completed').length}</strong> {t('lab.runs_done')}</span><span><strong>3 + 2</strong> {t('lab.models')}</span></div>
      <section className="lab-workspace"><div className="section-heading"><div><h2>{t('lab.model_title')}</h2><p>{t('lab.model_hint')}</p></div><span className="lab-source-tag">{t('lab.synthetic')}</span></div>
        {data.active?<><div className="lab-active-model"><span className="live-dot"/><strong>{data.active.label}</strong><code>{data.active.run_id.slice(0,8)}</code></div><p className="description">{t('lab.active_desc')}</p></>:<div className="lab-empty"><FlaskConical size={30}/><h3>{t('lab.no_model')}</h3><p>{t('lab.no_model_hint')}</p></div>}
        <div className="lab-recommendation-fields"><label className="field"><span>{t('lab.dataset')}</span><select value={datasetId} disabled={!data.datasets.length} onChange={event=>{setDataset(event.target.value);setParticipant('');setResult(null);}}>{!data.datasets.length&&<option value="">{t('lab.first_dataset')}</option>}{data.datasets.map((item:Item)=><option key={item.id} value={item.id}>{t('lab.dataset_option', { name: item.name, rows: item.rows })}</option>)}</select></label><label className="field"><span>{t('lab.person')}</span><select value={personId} disabled={peopleLoading||!people?.length} onChange={event=>{setParticipant(event.target.value);setResult(null);}}>{people?.map((person:Item)=><option key={person.participant_id} value={person.participant_id}>{t('lab.person_option', { id: person.participant_id, practices: person.practices, errors: person.errors })}</option>)}</select></label><button className="button primary" disabled={busy||peopleLoading||!data.active||!datasetId||!personId} onClick={async()=>{setBusy(true);setActionError('');try{setResult(await post('/lab/recommend',{dataset_id:datasetId,participant_id:personId,target_error:0.35}));}catch(error){setActionError((error as Error).message);}finally{setBusy(false);}}}>{busy?<LoaderCircle className="spin" size={16}/>:<Sparkles size={16}/>}{t('lab.recommend')}</button></div>
        {actionError&&<p className="form-error" role="alert">{actionError}</p>}
        {result&&<div className="lab-recommendations" aria-live="polite"><div className="section-heading"><div><h2>{t('lab.next_title', { id: result.participant_id })}</h2><p>{t('lab.next_meta', { model: result.model, n: result.prior_count })}</p></div></div><div className="table-scroll"><table><thead><tr><th>{t('sc.col_scenario')}</th><th>{t('lab.col_variant')}</th><th>{t('sc.col_level')}</th><th>{t('lab.col_type')}</th><th>{t('lab.col_risk')}</th><th>{t('lab.col_repeats')}</th></tr></thead><tbody>{result.recommendations.map((item:Item,index:number)=><tr key={index}><td><strong>{item.scenario_label}</strong><small className="cell-sub">{item.brand} · {item.topic}</small>{item.selection_reason&&<small className="cell-sub" title={item.reason}>{item.selection_reason}</small>}</td><td>{item.variant.toUpperCase()}</td><td><DifficultyBadge level={item.difficulty}/></td><td>{item.is_legitimate?t('cf.legit'):t('lab.simulated')}</td><td>{(item.probability_error*100).toFixed(1)}%</td><td>{item.repeat_count}</td></tr>)}</tbody></table></div><p className="small-note">{result.note}</p></div>}
      </section>
      <section className="lab-runs"><div className="section-heading"><div><h2>{t('lab.runs_title')}</h2><p>{t('lab.runs_hint')}</p></div></div>{data.runs.length?<div className="table-scroll surface"><table><thead><tr><th>{t('lab.col_experiment')}</th><th>{t('common.status')}</th><th>{t('lab.col_progress')}</th><th>{t('lab.col_champion')}</th></tr></thead><tbody>{data.runs.slice(0,8).map((run:Item)=><tr key={run.id}><td><strong>{run.name}</strong><small className="cell-sub mono">{run.id.slice(0,8)}</small></td><td>{({completed:t('lab.run.completed'),running:t('lab.run.running'),queued:t('lab.run.queued'),failed:t('lab.run.failed'),cancelled:t('lab.run.cancelled'),interrupted:t('lab.run.interrupted')} as Item)[run.status]}</td><td>{Math.round(run.progress*100)}%</td><td>{run.champion_label||t('status.pending')}</td></tr>)}</tbody></table></div>:<p className="description">{t('lab.runs_empty')}</p>}</section>
    </>}
  </>;
}
