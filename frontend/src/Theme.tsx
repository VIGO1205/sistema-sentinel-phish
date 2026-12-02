import { createContext, useCallback, useContext, useEffect, useLayoutEffect, useState, type ReactNode } from 'react';
import { Moon, Sun } from 'lucide-react';
import { useT } from './i18n';

type Theme = 'light' | 'dark';
const STORAGE_KEY = 'sentinel-theme';
const ThemeContext = createContext<{ theme: Theme; toggle: () => void } | null>(null);

function savedTheme(): Theme | null {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    return saved === 'dark' || saved === 'light' ? saved : null;
  } catch { return null; }
}

const systemTheme = (): Theme => window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<Theme>(() => savedTheme() || systemTheme());
  useLayoutEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.colorScheme = theme;
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', theme === 'dark' ? '#111a16' : '#f7f9f6');
  }, [theme]);

  useEffect(() => {
    const media = window.matchMedia('(prefers-color-scheme: dark)');
    const preferenceChanged = () => { if (!savedTheme()) setTheme(systemTheme()); };
    const anotherTabChanged = (event: StorageEvent) => {
      if (event.key === STORAGE_KEY || event.key === null) setTheme(savedTheme() || systemTheme());
    };
    media.addEventListener('change', preferenceChanged);
    window.addEventListener('storage', anotherTabChanged);
    return () => { media.removeEventListener('change', preferenceChanged); window.removeEventListener('storage', anotherTabChanged); };
  }, []);

  const toggle = useCallback(() => {
    setTheme(current => {
      const next = current === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem(STORAGE_KEY, next); } catch { /* Appearance still works when storage is unavailable. */ }
      return next;
    });
  }, []);
  return <ThemeContext.Provider value={{ theme, toggle }}>{children}</ThemeContext.Provider>;
}

export function ThemeToggle({ className = '' }: { className?: string }) {
  const context = useContext(ThemeContext);
  const t = useT();
  const label = dark ? t('theme.to_light') : t('theme.to_dark');
  if (!context) throw new Error('ThemeToggle requires ThemeProvider');
  const dark = context.theme === 'dark';
  const label = dark ? 'Activar modo claro' : 'Activar modo oscuro';
  return <button type="button" className={`theme-toggle ${className}`} onClick={context.toggle} aria-label={label} aria-pressed={dark} title={label}>
    {dark ? <Sun size={17} aria-hidden="true" /> : <Moon size={17} aria-hidden="true" />}
  </button>;
}
