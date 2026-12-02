import { useEffect, useRef, useState, type KeyboardEvent } from 'react';
import { UserRound, ShieldCheck, Check, KeyRound, Eye, EyeOff, LoaderCircle } from 'lucide-react';
import { post, put, type User } from './api';
import { PageTitle } from './components';
import './profile.css';

type Tab = 'personal' | 'system';
type Props = { user: User; onUser: (user: User) => void; onLogout: (message?: string) => void; notify: (message: string) => void };
const selectedTab = (): Tab => location.hash === '#profile/system' ? 'system' : 'personal';

export function ProfilePage({ user, onUser, onLogout, notify }: Props) {
  const [tab, setTab] = useState<Tab>(selectedTab);
  const personalTab = useRef<HTMLButtonElement>(null);
  const systemTab = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const changed = () => setTab(selectedTab());
    window.addEventListener('hashchange', changed);
    return () => window.removeEventListener('hashchange', changed);
  }, []);
  function select(next: Tab) { setTab(next); location.hash = `profile/${next}`; }
  function tabKeys(event: KeyboardEvent) {
    if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
    event.preventDefault();
    const next = event.key === 'Home' ? 'personal' : event.key === 'End' ? 'system' : tab === 'personal' ? 'system' : 'personal';
    select(next); (next === 'personal' ? personalTab : systemTab).current?.focus();
  }
  const initials = user.name.trim().split(/\s+/).slice(0, 2).map(part => part[0]).join('').toUpperCase();
  return <div className="profile-page">
    <PageTitle eyebrow="CUENTA PERSONAL" title="Mi perfil" description="Administra tu información personal y el acceso a tu cuenta."/>
    <div className="profile-identity"><span className="profile-avatar" aria-hidden="true">{initials}</span><div><strong>{user.name}</strong><span>{user.email}</span></div><span className="profile-role"><ShieldCheck size={14}/>{user.role}</span></div>
    <div className="profile-tabs" role="tablist" aria-label="Secciones de mi perfil" onKeyDown={tabKeys}>
      <button ref={personalTab} id="profile-tab-personal" role="tab" aria-selected={tab === 'personal'} aria-controls="profile-panel-personal" tabIndex={tab === 'personal' ? 0 : -1} onClick={() => select('personal')}><UserRound size={17}/>Datos personales</button>
      <button ref={systemTab} id="profile-tab-system" role="tab" aria-selected={tab === 'system'} aria-controls="profile-panel-system" tabIndex={tab === 'system' ? 0 : -1} onClick={() => select('system')}><ShieldCheck size={17}/>Datos del sistema</button>
    </div>
    <div id="profile-panel-personal" role="tabpanel" aria-labelledby="profile-tab-personal" hidden={tab !== 'personal'}>
      <PersonalData user={user} onSaved={updated => { onUser(updated); notify('Tus datos personales se han actualizado.'); }}/>
    </div>
    <div id="profile-panel-system" role="tabpanel" aria-labelledby="profile-tab-system" hidden={tab !== 'system'}>
      <section className="profile-section"><div className="profile-section-heading"><h2>Acceso a la plataforma</h2><p>Información de tu cuenta y permisos asignados.</p></div><div className="profile-form">
        <label className="field"><span>Correo de acceso</span><input type="email" value={user.email} readOnly/><small>El correo y el rol se administran desde Usuarios.</small></label>
        <div className="profile-field-grid"><label className="field"><span>Rol asignado</span><input value={user.role} readOnly/></label><label className="field"><span>Estado de la cuenta</span><input value={user.active ? 'Activa' : 'Inactiva'} readOnly/></label></div>
      </div></section>
      {tab === 'system' && <PasswordSection onSaved={() => onLogout('Contraseña actualizada. Inicia sesión con tu nueva contraseña.')}/>}
    </div>
  </div>;
}

function PersonalData({ user, onSaved }: { user: User; onSaved: (user: User) => void }) {
  const [firstName, setFirstName] = useState(user.first_name);
  const [lastName, setLastName] = useState(user.last_name);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => { setFirstName(user.first_name); setLastName(user.last_name); }, [user.first_name, user.last_name]);
  const dirty = firstName.trim() !== user.first_name || lastName.trim() !== user.last_name;
  return <section className="profile-section"><div className="profile-section-heading"><h2>Nombres y apellidos</h2><p>Así aparecerá tu nombre en el sistema.</p></div><form className="profile-form" onSubmit={async event => {
    event.preventDefault(); setError(''); setBusy(true);
    try { onSaved(await put('/auth/profile', { first_name: firstName.trim(), last_name: lastName.trim() })); }
    catch (error) { setError((error as Error).message); }
    finally { setBusy(false); }
  }}>
    <div className="profile-field-grid"><label className="field"><span>Nombres</span><input autoComplete="given-name" placeholder="Ingresa tus nombres" value={firstName} onChange={event => setFirstName(event.target.value)} minLength={2} maxLength={100} required disabled={busy}/></label>
    <label className="field"><span>Apellidos</span><input autoComplete="family-name" placeholder="Ingresa tus apellidos" value={lastName} onChange={event => setLastName(event.target.value)} minLength={2} maxLength={100} required disabled={busy}/></label></div>
    <p className="profile-help">Los nombres y apellidos pueden sumar hasta 100 caracteres.</p>
    {error && <p className="form-error" role="alert">{error}</p>}
    <div className="profile-actions"><button className="button secondary" type="button" disabled={busy || !dirty} onClick={() => { setFirstName(user.first_name); setLastName(user.last_name); setError(''); }}>Descartar cambios</button><button className="button primary" disabled={busy || !dirty || firstName.trim().length < 2 || lastName.trim().length < 2}>{busy ? <LoaderCircle className="spin" size={16}/> : <Check size={16}/>}Guardar cambios</button></div>
  </form></section>;
}

function PasswordSection({ onSaved }: { onSaved: () => void }) {
  const [current, setCurrent] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  return <section className="profile-section"><div className="profile-section-heading"><h2>Cambiar contraseña</h2><p>Al actualizarla, se cerrarán todas tus sesiones abiertas.</p></div><form className="profile-form" onSubmit={async event => {
    event.preventDefault(); setError('');
    if (password !== confirm) { setError('Las contraseñas nuevas no coinciden.'); return; }
    setBusy(true);
    try { await post('/auth/password', { current_password: current, password }); onSaved(); }
    catch (error) { setError((error as Error).message); }
    finally { setBusy(false); }
  }}>
    <label className="field"><span>Contraseña actual</span><input type={show ? 'text' : 'password'} autoComplete="current-password" value={current} onChange={event => setCurrent(event.target.value)} maxLength={256} required disabled={busy}/></label>
    <div className="profile-field-grid"><label className="field"><span>Nueva contraseña</span><input type={show ? 'text' : 'password'} autoComplete="new-password" value={password} onChange={event => setPassword(event.target.value)} minLength={12} maxLength={256} required disabled={busy}/></label>
    <label className="field"><span>Confirmar nueva contraseña</span><input type={show ? 'text' : 'password'} autoComplete="new-password" value={confirm} onChange={event => setConfirm(event.target.value)} minLength={12} maxLength={256} required disabled={busy}/></label></div>
    <div className="profile-password-help"><small>Usa al menos 12 caracteres y una contraseña distinta de la actual.</small><button className="text-link" type="button" aria-pressed={show} onClick={() => setShow(!show)}>{show ? <EyeOff size={16}/> : <Eye size={16}/>} {show ? 'Ocultar contraseñas' : 'Mostrar contraseñas'}</button></div>
    {error && <p className="form-error" role="alert">{error}</p>}
    <div className="profile-actions"><button type="button" className="button secondary" disabled={busy || (!current && !password && !confirm)} onClick={() => { setCurrent(''); setPassword(''); setConfirm(''); setShow(false); setError(''); }}>Limpiar</button><button className="button primary" disabled={busy}>{busy ? <LoaderCircle className="spin" size={16}/> : <KeyRound size={16}/>}Actualizar contraseña</button></div>
  </form></section>;
}
