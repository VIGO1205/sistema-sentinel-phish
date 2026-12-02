import { ArrowUpRight, Play, Square } from 'lucide-react';
import { date, type Item } from './api';
import { Badge } from './components';
import { useT } from './i18n';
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
  const t = useT();
  return <div className="table-scroll surface campaign-table-wrap" role="region" aria-label={t('ct.region')} tabIndex={0}>
    <table className="campaign-table"><colgroup><col className="campaign-col-name"/><col className="campaign-col-state"/><col className="campaign-col-activity"/><col className="campaign-col-evaluation"/><col className="campaign-col-actions"/></colgroup>
      <thead><tr><th scope="col">{t('common.campaign')}</th><th scope="col">{t('ct.col.state')}</th><th scope="col">{t('ct.col.activity')}</th><th scope="col">{t('ct.col.evaluation')}</th><th scope="col">{t('common.actions')}</th></tr></thead>
      <tbody>{campaigns.map(campaign => {
        const control = campaign.message_type === 'legitimate';
        const closed = ['completed', 'cancelled'].includes(campaign.status);
        return <tr key={campaign.id}>
          <td><div className="campaign-identity"><strong>{campaign.name}</strong><MessageType type={campaign.message_type}/><small>{campaign.scheduled_at ? t('ct.scheduled', { date: date(campaign.scheduled_at) }) : t('ct.unscheduled')}</small></div></td>
          <td><div className="campaign-state"><Badge status={campaign.status}/><DifficultyBadge level={campaign.difficulty}/><small>{campaign.scenario_label} · {t('ct.variants', { n: campaign.template_ids?.length||1 })}</small></div></td>
          <td><div className="campaign-activity"><div className="campaign-deliveries"><strong>{campaign.delivered}<span> / {campaign.participants}</span></strong><span>{t('ct.deliveries')}</span></div>{control ? <p className="campaign-control-note">{t('ct.control_1')}<br/>{t('ct.control_2')}</p> : <dl><div><dt>{t('ct.clicks')}</dt><dd>{campaign.clicks}<small>{campaign.click_rate}%</small></dd></div><div><dt>{t('nav.reports')}</dt><dd>{campaign.reports}<small>{campaign.report_rate}%</small></dd></div></dl>}</div></td>
          <td><dl className="campaign-evaluation"><div><dt>{t('ct.correct')}</dt><dd>{campaign.correct}</dd></div><div><dt>{t('ct.missed')}</dt><dd>{campaign.missed}</dd></div><div><dt>{t('ct.false_pos')}</dt><dd>{campaign.false_positives}</dd></div><div><dt>{t('ct.pending')}</dt><dd>{campaign.pending}</dd></div></dl><p className="campaign-submissions">{t('ct.submissions')} <strong>{campaign.submissions}</strong></p></td>
          <td><div className="campaign-actions">{canReadResults && <button className="button small secondary campaign-results-button" aria-label={t('ct.results_of', { name: campaign.name })} onClick={() => onResults(campaign.id)}>{t('ct.results')}<ArrowUpRight size={14}/></button>}{canWrite && !closed && <div className="campaign-run-actions"><button className="button small secondary" onClick={() => onAction(campaign, 'run')}><Play size={12}/>{campaign.status === 'active' ? t('ct.retry') : t('ct.run')}</button><button className="icon-button" aria-label={t('ct.close_of', { name: campaign.name })} title={t('campaigns.close_title')} onClick={() => onAction(campaign, 'close')}><Square size={14}/></button></div>}{closed && <span className="campaign-closed">{t('ct.closed')}</span>}</div></td>
        </tr>;
      })}</tbody>
    </table>
  </div>;
}
