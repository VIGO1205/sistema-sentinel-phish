import { useEffect, useState } from 'react';
import { ArrowUpRight, FlaskConical, LoaderCircle, Sparkles, RefreshCw } from 'lucide-react';
import { Item, post } from './api';
import { LoadState, PageTitle, useLoad } from './components';
import { DifficultyBadge } from './Difficulty';
import './lab.css';

export function LabPage() {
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
    <PageTitle eyebrow="INVESTIGACIÓN REPRODUCIBLE" title="Laboratorio CRISP-DM" description="Explora datos sintéticos, compara cinco modelos y prueba las recomendaciones del motor adaptativo."><button className="button secondary" onClick={()=>setRevision(value=>value+1)} disabled={loading}><RefreshCw size={15}/>Actualizar</button><a className="button primary" href={labUrl.href} target="_blank" rel="noreferrer"><FlaskConical size={17}/>Abrir laboratorio<ArrowUpRight size={16}/></a></PageTitle>
    <LoadState loading={loading} error={error}/>
    {data&&<>
      <div className="lab-scope"><FlaskConical size={19}/><div><strong>Evaluación con datos sintéticos</strong><p>Los resultados describen experimentos computacionales. No representan una mejora demostrada en personas reales.</p></div></div>
      <div className="summary-line"><span><strong>{data.datasets.length}</strong> datasets</span><span><strong>{data.runs.filter((r:Item)=>r.status==='completed').length}</strong> entrenamientos completados</span><span><strong>3 + 2</strong> modelos clásicos e híbridos</span></div>
      <section className="lab-workspace"><div className="section-heading"><div><h2>Modelo en uso</h2><p>La versión se selecciona en Streamlit y se consulta mediante FastAPI.</p></div><span className="lab-source-tag">SINTÉTICO</span></div>
        {data.active?<><div className="lab-active-model"><span className="live-dot"/><strong>{data.active.label}</strong><code>{data.active.run_id.slice(0,8)}</code></div><p className="description">Recomendaciones basadas en el historial sintético. La estrategia cubre los escenarios pendientes, refuerza dificultades y ajusta el nivel según respuestas anteriores. Los riesgos del modelo ayudan a priorizar las prácticas.</p></>:<div className="lab-empty"><FlaskConical size={30}/><h3>Todavía no hay un modelo activo</h3><p>Genera un dataset, completa el entrenamiento y activa el ganador por validación desde el laboratorio.</p></div>}
        <div className="lab-recommendation-fields"><label className="field"><span>Dataset de trabajo</span><select value={datasetId} disabled={!data.datasets.length} onChange={event=>{setDataset(event.target.value);setParticipant('');setResult(null);}}>{!data.datasets.length&&<option value="">Genera el primer dataset</option>}{data.datasets.map((item:Item)=><option key={item.id} value={item.id}>{item.name} · {item.rows} interacciones</option>)}</select></label><label className="field"><span>Participante sintético</span><select value={personId} disabled={peopleLoading||!people?.length} onChange={event=>{setParticipant(event.target.value);setResult(null);}}>{people?.map((person:Item)=><option key={person.participant_id} value={person.participant_id}>{person.participant_id} · {person.practices} prácticas · {person.errors} errores</option>)}</select></label><button className="button primary" disabled={busy||peopleLoading||!data.active||!datasetId||!personId} onClick={async()=>{setBusy(true);setActionError('');try{setResult(await post('/lab/recommend',{dataset_id:datasetId,participant_id:personId,target_error:0.35}));}catch(error){setActionError((error as Error).message);}finally{setBusy(false);}}}>{busy?<LoaderCircle className="spin" size={16}/>:<Sparkles size={16}/>}Recomendar práctica</button></div>
        {actionError&&<p className="form-error" role="alert">{actionError}</p>}
        {result&&<div className="lab-recommendations" aria-live="polite"><div className="section-heading"><div><h2>Siguiente práctica para {result.participant_id}</h2><p>{result.model} · {result.prior_count} decisiones previas</p></div></div><div className="table-scroll"><table><thead><tr><th>Escenario</th><th>Variante</th><th>Nivel</th><th>Tipo</th><th>Riesgo del participante</th><th>Repeticiones</th></tr></thead><tbody>{result.recommendations.map((item:Item,index:number)=><tr key={index}><td><strong>{item.scenario_label}</strong><small className="cell-sub">{item.brand} · {item.topic}</small>{item.selection_reason&&<small className="cell-sub" title={item.reason}>{item.selection_reason}</small>}</td><td>{item.variant.toUpperCase()}</td><td><DifficultyBadge level={item.difficulty}/></td><td>{item.is_legitimate?'Control legítimo':'Phishing simulado'}</td><td>{(item.probability_error*100).toFixed(1)}%</td><td>{item.repeat_count}</td></tr>)}</tbody></table></div><p className="small-note">{result.note}</p></div>}
      </section>
      <section className="lab-runs"><div className="section-heading"><div><h2>Últimas ejecuciones</h2><p>Configuración y resultados persistidos en el laboratorio.</p></div></div>{data.runs.length?<div className="table-scroll surface"><table><thead><tr><th>Experimento</th><th>Estado</th><th>Progreso</th><th>Modelo seleccionado</th></tr></thead><tbody>{data.runs.slice(0,8).map((run:Item)=><tr key={run.id}><td><strong>{run.name}</strong><small className="cell-sub mono">{run.id.slice(0,8)}</small></td><td>{({completed:'Completado',running:'En ejecución',queued:'En cola',failed:'Falló',cancelled:'Cancelado',interrupted:'Interrumpido'} as Item)[run.status]}</td><td>{Math.round(run.progress*100)}%</td><td>{run.champion_label||'Pendiente'}</td></tr>)}</tbody></table></div>:<p className="description">Los entrenamientos aparecerán aquí cuando inicies el primero desde Streamlit.</p>}</section>
    </>}
  </>;
}
