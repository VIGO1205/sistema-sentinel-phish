import { createContext, useCallback, useContext, useLayoutEffect, useMemo, useState, type ReactNode } from 'react';
import { Languages } from 'lucide-react';
import { es } from './locales/es';
import { en } from './locales/en';

export type Lang = 'es' | 'en';
export type TKey = keyof typeof es;
type Vars = Record<string, string | number>;

const STORAGE_KEY = 'sentinel-lang';
const dictionaries: Record<Lang, Record<TKey, string>> = { es, en };
const dateLocales: Record<Lang, string> = { es: 'es-PE', en: 'en-US' };

function initialLang(): Lang {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === 'es' || saved === 'en') return saved;
  } catch { /* sin almacenamiento disponible */ }
  return navigator.language?.toLowerCase().startsWith('en') ? 'en' : 'es';
}

/* Idioma activo accesible fuera de React (api.ts, formateo de fechas). */
let currentLang: Lang = initialLang();
export const getLang = () => currentLang;
export const dateLocale = () => dateLocales[currentLang];

export function translate(key: TKey, vars?: Vars): string {
  let text = dictionaries[currentLang][key] ?? dictionaries.es[key] ?? key;
  if (vars) for (const [k, v] of Object.entries(vars)) text = text.replaceAll(`{${k}}`, String(v));
  return text;
}

const I18nContext = createContext<{ lang: Lang; setLang: (l: Lang) => void; t: typeof translate } | null>(null);

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(currentLang);

  useLayoutEffect(() => {
    currentLang = lang;
    document.documentElement.lang = lang;
  }, [lang]);

  const setLang = useCallback((next: Lang) => {
    currentLang = next;
    try { localStorage.setItem(STORAGE_KEY, next); } catch { /* el idioma sigue funcionando */ }
    setLangState(next);
  }, []);

  // t cambia de identidad con el idioma para que los componentes se vuelvan a renderizar.
  const value = useMemo(() => ({ lang, setLang, t: (k: TKey, v?: Vars) => translate(k, v) }), [lang, setLang]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n() {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error('useI18n requiere I18nProvider');
  return ctx;
}

export const useT = () => useI18n().t;

export function LanguageToggle({ className = '' }: { className?: string }) {
  const { lang, setLang, t } = useI18n();
  const next: Lang = lang === 'es' ? 'en' : 'es';
  return (
    <button type="button" className={`theme-toggle ${className}`} onClick={() => setLang(next)}
      aria-label={t('lang.toggle')} title={t('lang.toggle')}>
      <Languages size={17} aria-hidden="true" />
      <span style={{ marginLeft: 6, fontSize: 12, fontWeight: 600 }}>{lang.toUpperCase()}</span>
    </button>
  );
}
