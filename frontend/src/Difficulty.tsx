import { useId } from 'react';
import './difficulty.css';

export const difficultyLevels = [
  { value: 1, label: 'Inicial', title: 'Señales evidentes', description: 'Urgencia exagerada, saludo genérico e inconsistencias visibles.' },
  { value: 2, label: 'Intermedio', title: 'Solicitud contextualizada', description: 'Contexto del área y una acción que requiere contrastar la solicitud.' },
  { value: 3, label: 'Avanzado', title: 'Verificación de contexto', description: 'Contexto laboral coherente, tono profesional y señales sutiles que exigen verificar por otro canal.' },
];

export const getDifficulty = (level: number) => difficultyLevels.find(item => item.value === Number(level)) || difficultyLevels[0];

export function DifficultyBadge({ level }: { level: number | null }) {
  if(level==null)return <span className="difficulty-badge difficulty-mixed">Niveles mixtos</span>;
  const item = getDifficulty(level);
  return <span className={`difficulty-badge difficulty-${item.value}`}>
    <span className="difficulty-bars" aria-hidden="true">{[1, 2, 3].map(bar => <i key={bar} className={bar <= item.value ? 'filled' : ''} />)}</span>
    <span>Nivel {item.value} · {item.label}</span>
  </span>;
}

export function DifficultySelector({ value, onChange }: { value: number; onChange: (level: number) => void }) {
  const name = useId();
  return <div className="difficulty-options" role="radiogroup" aria-label="Nivel de dificultad">
    {difficultyLevels.map(item => <label key={item.value} className={`difficulty-option ${value === item.value ? 'selected' : ''}`}>
      <input type="radio" name={name} value={item.value} checked={value === item.value} onChange={() => onChange(item.value)} />
      <DifficultyBadge level={item.value} />
      <strong>{item.title}</strong>
      <small>{item.description}</small>
    </label>)}
  </div>;
}

export function DifficultySummary({ level, inherited = false }: { level: number; inherited?: boolean }) {
  const item = getDifficulty(level);
  return <div className="difficulty-summary" aria-live="polite">
    <div className="difficulty-summary-heading"><span>{inherited ? 'Dificultad de la plantilla seleccionada' : 'Dificultad de la plantilla'}</span><DifficultyBadge level={level} /></div>
    <p>{item.description}</p>
    {inherited && <small>La campaña hereda este nivel. No existe una segunda dificultad independiente.</small>}
  </div>;
}
