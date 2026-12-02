import { useState } from 'react';
import { Item } from './api';

export function ScenarioComparisons({ data }: { data: Item }) {
  const [group, setGroup] = useState('scenario');
  const rows: Item[] = data[`${group}_stats`] || [];
  return <section className="scenario-comparisons"><div className="section-heading"><div><h2>Comparar experiencias</h2><p>Aciertos y decisiones según lo que recibió cada participante.</p></div></div>
    <div className="wizard-preview-tabs" role="tablist" aria-label="Agrupar resultados">{[{ id: 'scenario', label: 'Por escenario' }, { id: 'level', label: 'Por nivel' }, { id: 'variant', label: 'Por variante' }].map(item => <button key={item.id} role="tab" type="button" aria-selected={group === item.id} onClick={() => setGroup(item.id)}>{item.label}</button>)}</div>
    <div className="table-scroll"><table><thead><tr><th>{group === 'scenario' ? 'Escenario' : group === 'level' ? 'Nivel' : 'Variante guardada'}</th><th>Entregas</th><th>Aciertos</th><th>No identificados</th><th>Falsas alarmas</th><th>Pendientes</th></tr></thead><tbody>{rows.map(row => <tr key={row.id}><td>{row.label}{group === 'variant' && <small className="cell-sub">Variante {row.variant_key?.toUpperCase()} · Nivel {row.difficulty}</small>}</td><td>{row.delivered}</td><td>{row.correct}</td><td>{row.missed}</td><td>{row.false_positives}</td><td>{row.pending}</td></tr>)}</tbody></table>{!rows.length && <p className="state">Todavía no hay entregas para comparar.</p>}</div>
  </section>;
}
