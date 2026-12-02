import { useEffect, useRef, useState, type KeyboardEvent } from 'react';
import { ChevronDown, UserRound, Settings2, LogOut, LoaderCircle } from 'lucide-react';
import { post, type User } from './api';
import { useT } from './i18n';
import './account.css';

type Props = { user: User; onProfile: () => void; onLogout: () => void; onSettings: () => void; notify: (message: string) => void };

export function AccountMenu({ user, onProfile, onLogout, onSettings, notify }: Props) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  const initials = user.name.trim().split(/\s+/).slice(0, 2).map(part => part[0]).join('').toUpperCase();
  useEffect(() => {
    if (!open) return;
    menu.current?.querySelector<HTMLButtonElement>('[role="menuitem"]')?.focus();
    const outside = (event: PointerEvent) => { if (!root.current?.contains(event.target as Node)) setOpen(false); };
    document.addEventListener('pointerdown', outside);
    return () => document.removeEventListener('pointerdown', outside);
  }, [open]);
  function close() { setOpen(false); trigger.current?.focus(); }
  function menuKeys(event: KeyboardEvent) {
    if (event.key === 'Escape') { event.preventDefault(); event.stopPropagation(); close(); }
    if (event.key === 'Tab') setOpen(false);
    const items = Array.from(menu.current?.querySelectorAll<HTMLButtonElement>('[role="menuitem"]:not(:disabled)') || []);
    const index = items.indexOf(document.activeElement as HTMLButtonElement);
    if (['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(event.key)) {
      event.preventDefault();
      const next = event.key === 'Home' ? 0 : event.key === 'End' ? items.length - 1 : (index + (event.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length;
      items[next]?.focus();
    }
  }
  return <div className="account-menu" ref={root}>
    <button ref={trigger} className="account-trigger" type="button" aria-label={t('account.menu')} aria-haspopup="menu" aria-expanded={open} aria-controls={open ? 'account-dropdown' : undefined} onClick={() => setOpen(!open)} onKeyDown={event => { if (event.key === 'ArrowDown' || event.key === 'ArrowUp') { event.preventDefault(); setOpen(true); } }}>
      <span className="user-label"><strong>{user.name}</strong><small>{user.role}</small></span>
      <span className="user-avatar" aria-hidden="true">{initials}</span><ChevronDown className="account-chevron" size={14} aria-hidden="true"/>
    </button>
    {open && <div className="account-dropdown" id="account-dropdown" role="menu" aria-label={t('account.options')} ref={menu} onKeyDown={menuKeys}>
      <div className="account-identity" role="none"><strong>{user.name}</strong><span>{user.email}</span><small>{user.role}</small></div>
      <button type="button" role="menuitem" tabIndex={-1} onClick={() => { close(); onProfile(); }}><UserRound size={17}/>{t('app.profile')}</button>
      {user.permissions.includes('settings:manage') && <button type="button" role="menuitem" tabIndex={-1} onClick={() => { close(); onSettings(); }}><Settings2 size={17}/>{t('nav.settings')}</button>}
      <div className="account-separator" role="separator"/>
      <button type="button" role="menuitem" tabIndex={-1} className="account-logout" disabled={loggingOut} onClick={async () => { setLoggingOut(true); try { await post('/auth/logout'); onLogout(); } catch (error) { notify((error as Error).message); setLoggingOut(false); } }}>{loggingOut ? <LoaderCircle className="spin" size={17}/> : <LogOut size={17}/>}{t('account.logout')}</button>
    </div>}
  </div>;
}
