import { useState } from 'react';
import { Item } from './api';
import { useT } from './i18n';

export function ScenarioComparisons({ data }: { data: Item }) {
  const t = useT();
  const [group, setGroup] = useState('scenario');
  const rows: Item[] = data[`${group}_stats`] || [];
  return <section className="scenario-comparisons"><div className="section-heading"><div><h2>{t('sc.title')}</h2><p>{t('sc.hint')}</p></div></div>
    <div className="wizard-preview-tabs" role="tablist" aria-label={t('sc.group_aria')}>{[{ id: 'scenario', label: t('sc.by_scenario') }, { id: 'level', label: t('sc.by_level') }, { id: 'variant', label: t('sc.by_variant') }].map(item => <button key={item.id} role="tab" type="button" aria-selected={group === item.id} onClick={() => setGroup(item.id)}>{item.label}</button>)}</div>
    <div className="table-scroll"><table><thead><tr><th>{group === 'scenario' ? t('sc.col_scenario') : group === 'level' ? t('sc.col_level') : t('sc.col_variant')}</th><th>{t('sc.deliveries')}</th><th>{t('ct.correct')}</th><th>{t('ct.missed')}</th><th>{t('ct.false_pos')}</th><th>{t('sc.pending')}</th></tr></thead><tbody>{rows.map(row => <tr key={row.id}><td>{row.label}{group === 'variant' && <small className="cell-sub">{t('sc.variant_meta', { variant: row.variant_key?.toUpperCase() || '', level: row.difficulty })}</small>}</td><td>{row.delivered}</td><td>{row.correct}</td><td>{row.missed}</td><td>{row.false_positives}</td><td>{row.pending}</td></tr>)}</tbody></table>{!rows.length && <p className="state">{t('sc.empty')}</p>}</div>
  </section>;
}
