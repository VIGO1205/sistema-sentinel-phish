import { useId } from 'react';
import { useT, type TKey } from './i18n';
import './difficulty.css';

export const difficultyLevels: { value: number; label: TKey; title: TKey; description: TKey }[] = [
  { value: 1, label: 'diff.1.label', title: 'diff.1.title', description: 'diff.1.desc' },
  { value: 2, label: 'diff.2.label', title: 'diff.2.title', description: 'diff.2.desc' },
  { value: 3, label: 'diff.3.label', title: 'diff.3.title', description: 'diff.3.desc' },
];

export const getDifficulty = (level: number) => difficultyLevels.find(item => item.value === Number(level)) || difficultyLevels[0];

export function DifficultyBadge({ level }: { level: number | null }) {
  const t = useT();
  if(level==null)return <span className="difficulty-badge difficulty-mixed">{t('diff.mixed')}</span>;
  const item = getDifficulty(level);
  return <span className={`difficulty-badge difficulty-${item.value}`}>
    <span className="difficulty-bars" aria-hidden="true">{[1, 2, 3].map(bar => <i key={bar} className={bar <= item.value ? 'filled' : ''} />)}</span>
    <span>{t('tpl.level_option', { n: item.value, label: t(item.label) })}</span>
  </span>;
}

export function DifficultySelector({ value, onChange }: { value: number; onChange: (level: number) => void }) {
  const t = useT();
  const name = useId();
  return <div className="difficulty-options" role="radiogroup" aria-label={t('diff.aria')}>
    {difficultyLevels.map(item => <label key={item.value} className={`difficulty-option ${value === item.value ? 'selected' : ''}`}>
      <input type="radio" name={name} value={item.value} checked={value === item.value} onChange={() => onChange(item.value)} />
      <DifficultyBadge level={item.value} />
      <strong>{t(item.title)}</strong>
      <small>{t(item.description)}</small>
    </label>)}
  </div>;
}

export function DifficultySummary({ level, inherited = false }: { level: number; inherited?: boolean }) {
  const t = useT();
  const item = getDifficulty(level);
  return <div className="difficulty-summary" aria-live="polite">
    <div className="difficulty-summary-heading"><span>{inherited ? t('diff.summary_inherited') : t('diff.summary')}</span><DifficultyBadge level={level} /></div>
    <p>{t(item.description)}</p>
    {inherited && <small>{t('diff.inherited_note')}</small>}
  </div>;
}
