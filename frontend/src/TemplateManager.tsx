import { useState } from 'react';
import { Plus, WandSparkles, FileText, ArrowUpRight, RefreshCw } from 'lucide-react';
import { Item, User, post } from './api';
import { LoadState, Modal, PageTitle, SearchBox, useLoad } from './components';
import { DifficultyBadge, DifficultySummary, difficultyLevels } from './Difficulty';
import { MessageType } from './ExerciseResults';
import { TemplateWizard } from './TemplateWizard';
import { ScenarioTag } from './Scenario';
import { useT } from './i18n';

export function Templates({ user, departments, notify }: { user: User; departments: Item[]; notify: (message: string) => void }) {
  const t = useT();
  const [revision, setRevision] = useState(0);
  const { data: catalog } = useLoad<Item>('/scenarios');
  const [scenarioFilter, setScenarioFilter] = useState('');
  const { data, loading, error } = useLoad<Item[]>('/templates', revision);
  const [mode, setMode] = useState('');
  const [preview, setPreview] = useState<Item | null>(null);
  const [q, setQ] = useState('');
  const [level, setLevel] = useState('');
  const [type, setType] = useState('');
  const [refreshing, setRefreshing] = useState(false);
  const canWrite = user.permissions.includes('templates:write');
  const visible = (data || []).filter(item => `${item.name} ${item.subject}`.toLowerCase().includes(q.toLowerCase()) && (!level || Number(item.difficulty) === Number(level)) && (!type || item.message_type === type) && (!scenarioFilter || item.scenario === scenarioFilter));
  const types = [{ value: 'phishing', label: t('tpl.type_phishing') }, { value: 'legitimate', label: t('tpl.type_control') }];
  return <><PageTitle title={t('tpl.title')} description={t('tpl.description')}>{canWrite && <><button className="button secondary" onClick={() => setMode('manual')}><Plus size={16}/>{t('tpl.create')}</button><button className="button primary" onClick={() => setMode('generate')}><WandSparkles size={16}/>{t('tpl.generate')}</button></>}</PageTitle>
    <div className="exercise-guide"><strong>{t('tpl.guide_title')}</strong><p>{t('tpl.guide_body')}</p><small>{t('tpl.guide_note')}</small></div>
    <div className="template-filterbar"><SearchBox value={q} onChange={setQ} placeholder={t('tpl.search')}/><select aria-label={t('tpl.filter_scenario')} value={scenarioFilter} onChange={event=>setScenarioFilter(event.target.value)}><option value="">{t('tpl.all_scenarios')}</option>{catalog?.items.map((item:Item)=><option key={item.id} value={item.id}>{item.label}</option>)}</select><select aria-label={t('tpl.filter_level')} value={level} onChange={event => setLevel(event.target.value)}><option value="">{t('tpl.all_levels')}</option>{difficultyLevels.map(item => <option key={item.value} value={item.value}>{t('tpl.level_option', { n: item.value, label: t(item.label) })}</option>)}</select><select aria-label={t('tpl.filter_type')} value={type} onChange={event => setType(event.target.value)}><option value="">{t('tpl.all_types')}</option>{types.map(item => <option key={item.value} value={item.value}>{item.label}</option>)}</select><span className="toolbar-total">{t('tpl.total', { n: visible.length })}</span></div>
    <LoadState loading={loading} error={error} empty={!visible.length}/>
    <div className="template-list">{visible.map(item => <button className="template-row" key={item.id} onClick={() => setPreview(item)}><span className="template-symbol"><FileText size={23}/></span><div><div className="template-meta"><DifficultyBadge level={item.difficulty}/><MessageType type={item.message_type}/><ScenarioTag scenario={item.scenario} label={item.scenario_label} variant={item.experience_version>=3?item.variant_key:undefined}/><span className="template-source">{item.experience_version >= 3 ? t('tpl.src_v3') : item.experience_version >= 2 ? t('tpl.src_v2') : t('tpl.src_v1')}</span></div><h3>{item.name}</h3><p>{item.subject}</p></div><ArrowUpRight size={20}/></button>)}</div>
    {preview && <Modal title={preview.name} wide onClose={() => setPreview(null)} footer={<><button type="button" className="button secondary" onClick={() => setPreview(null)}>{t('common.close')}</button>{canWrite && preview.department_id && <button className="button secondary" disabled={refreshing} onClick={async () => { setRefreshing(true); try { const response = await post('/templates/generate', { department_id: preview.department_id, difficulty: Number(preview.difficulty), message_type: preview.message_type, scenario:preview.scenario,variant_key:'auto', provider: 'local' }); setPreview(response.template); setRevision(value => value + 1); notify(t('tpl.variant_created')); } catch (error) { notify((error as Error).message); } finally { setRefreshing(false); } }}><RefreshCw size={15}/>{refreshing ? t('reports.generating') : t('tpl.new_variant')}</button>}</>}><div className="mail-preview"><div className="template-preview-actions"><MessageType type={preview.message_type}/><a className="button secondary" href={`/api/templates/${preview.id}/preview`} target="_blank" rel="noreferrer">{t('tpl.participant_view')}<ArrowUpRight size={15}/></a></div><ScenarioTag scenario={preview.scenario} label={preview.scenario_label} variant={preview.variant_key}/><DifficultySummary level={preview.difficulty}/><div className="email-sample"><div className="email-sample-header"><strong>{preview.design?.brand||'nexo'}</strong><span>{preview.scenario_label}</span></div><span className="eyebrow">{t('tpl.subject_label')}</span><small className="muted">{t('tpl.from', { sender: preview.sender_name || t('tw.sender_default') })}</small><h3>{preview.subject}</h3><div className="mail-body">{preview.body}{preview.signature&&`\n\n${preview.signature}`}</div><span className="sample-email-button">{preview.design?.cta||t('tpl.cta_default')}</span><small>{t('tpl.not_recognize')}</small></div><p className="muted">{t('tpl.placeholders_note')}</p>{preview.experience_version < 2 && <p className="form-description">{t('tpl.legacy_note')}</p>}{canWrite && preview.department_id && <div className="template-version-action"><p className="muted">{t('tpl.versions_note')}</p></div>}</div></Modal>}
    {mode && <TemplateWizard mode={mode} departments={departments} onClose={()=>setMode('')} onSaved={template=>{setMode('');setRevision(value=>value+1);setPreview(template);notify(t('tpl.saved'));}}/>}
  </>;
}
