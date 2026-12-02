import { ArrowUpRight, Play, Square } from 'lucide-react';
import { date, type Item } from './api';
import { Badge } from './components';
import { DifficultyBadge } from './Difficulty';
import { MessageType } from './ExerciseResults';
import './campaign-table.css';

type Props = {
  campaigns: Item[];
  canWrite: boolean;
  canReadResults: boolean;
  onResults: (id: string) => void;
  onAction: (row: Item, action: string) => void;
};

export function CampaignTable({ campaigns, canWrite, canReadResults, onResults, onAction }: Props) {
  return <div className="table-scroll surface campaign-table-wrap" role="region" aria-label="Campañas y resultados" tabIndex={0}>
    <table className="campaign-table"><colgroup><col className="campaign-col-name"/><col className="campaign-col-state"/><col className="campaign-col-activity"/><col className="campaign-col-evaluation"/><col className="campaign-col-actions"/></colgroup>
      <thead><tr><th scope="col">Campaña</th><th scope="col">Estado y nivel</th><th scope="col">Actividad</th><th scope="col">Evaluación</th><th scope="col">Acciones</th></tr></thead>
      <tbody>{campaigns.map(campaign => {
        const control = campaign.message_type === 'legitimate';
        const closed = ['completed', 'cancelled'].includes(campaign.status);
        return <tr key={campaign.id}>
          <td><div className="campaign-identity"><strong>{campaign.name}</strong><MessageType type={campaign.message_type}/><small>{campaign.scheduled_at ? `Programada: ${date(campaign.scheduled_at)}` : 'Sin programación'}</small></div></td>
          <td><div className="campaign-state"><Badge status={campaign.status}/><DifficultyBadge level={campaign.difficulty}/><small>{campaign.scenario_label} · {campaign.template_ids?.length||1} variantes</small></div></td>
          <td><div className="campaign-activity"><div className="campaign-deliveries"><strong>{campaign.delivered}<span> / {campaign.participants}</span></strong><span>entregas</span></div>{control ? <p className="campaign-control-note">Control legítimo.<br/>Consulta los aciertos y falsas alarmas.</p> : <dl><div><dt>Clics confirmados</dt><dd>{campaign.clicks}<small>{campaign.click_rate}%</small></dd></div><div><dt>Reportes</dt><dd>{campaign.reports}<small>{campaign.report_rate}%</small></dd></div></dl>}</div></td>
          <td><dl className="campaign-evaluation"><div><dt>Aciertos</dt><dd>{campaign.correct}</dd></div><div><dt>No identificados</dt><dd>{campaign.missed}</dd></div><div><dt>Falsas alarmas</dt><dd>{campaign.false_positives}</dd></div><div><dt>Sin decisión</dt><dd>{campaign.pending}</dd></div></dl><p className="campaign-submissions">Intentos de envío: <strong>{campaign.submissions}</strong></p></td>
          <td><div className="campaign-actions">{canReadResults && <button className="button small secondary campaign-results-button" aria-label={`Ver resultados de ${campaign.name}`} onClick={() => onResults(campaign.id)}>Resultados<ArrowUpRight size={14}/></button>}{canWrite && !closed && <div className="campaign-run-actions"><button className="button small secondary" onClick={() => onAction(campaign, 'run')}><Play size={12}/>{campaign.status === 'active' ? 'Reintentar' : 'Ejecutar'}</button><button className="icon-button" aria-label={`Cerrar ${campaign.name}`} title="Cerrar campaña" onClick={() => onAction(campaign, 'close')}><Square size={14}/></button></div>}{closed && <span className="campaign-closed">Campaña cerrada</span>}</div></td>
        </tr>;
      })}</tbody>
    </table>
  </div>;
}
