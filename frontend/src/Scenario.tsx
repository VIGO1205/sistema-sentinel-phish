import { FileText, ClipboardCheck, UserRound, ListChecks, Bell } from 'lucide-react';
import { Item } from './api';

export const scenarioIcons: Item = { document: FileText, approval: ClipboardCheck, account: UserRound, survey: ListChecks, notice: Bell };
export function ScenarioTag({ scenario, label, variant }: { scenario: string; label: string; variant?: string }) {
  const Icon = scenarioIcons[scenario] || FileText;
  return <span className="scenario-tag"><Icon size={13}/>{label}{variant && <small>· {variant.toUpperCase()}</small>}</span>;
}
export function terminalAction(template: Item) {
  if (template.scenario === 'approval') return 'approve';
  if (template.scenario === 'notice' || (template.message_type === 'legitimate' && ['account', 'document'].includes(template.scenario))) return 'acknowledge';
  return 'submit';
}
