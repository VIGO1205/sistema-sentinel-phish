import { useCallback, useEffect, useState } from 'react';
import { LayoutDashboard, Send, Users, FileText, ClipboardList, Settings2, ChevronRight, CheckCircle2, X, ShieldCheck, PanelLeftClose, PanelLeftOpen, KeyRound, Mail, ArrowRight, LoaderCircle, LockKeyhole, ExternalLink, UserRoundCog, Fingerprint, Eye, EyeOff, FlaskConical } from 'lucide-react';
import { api, post, Item, User } from './api';
import { LoadState, useLoad } from './components';
import { Dashboard } from './Dashboard';
import { Audit, CampaignForm, Campaigns, Participants, Reports, RolesAdmin, Settings, Templates, UsersAdmin } from './Management';
import sentinelMark from './assets/brand/sentinel-mark.png';
import './brand.css';
import './auth.css';
import { ThemeToggle } from './Theme';
import { AccountMenu } from './AccountMenu';
import { ProfilePage } from './ProfilePage';
import { LabPage } from './LabPage';

const navigation = [
  {id:'dashboard',label:'Resumen',icon:LayoutDashboard,permission:'dashboard:read',group:'LABORATORIO'},
  {id:'campaigns',label:'Campañas',icon:Send,permission:'campaigns:read'},
  {id:'participants',label:'Participantes',icon:Users,permission:'participants:read'},
  {id:'templates',label:'Plantillas',icon:FileText,permission:'templates:read'},
  {id:'lab',label:'Laboratorio CRISP-DM',icon:FlaskConical,permission:'settings:manage'},
  {id:'reports',label:'Reportes',icon:ClipboardList,permission:'reports:read',group:'ADMINISTRACIÓN'},
  {id:'audit',label:'Bitácora',icon:Fingerprint,permission:'audit:read'},
  {id:'users',label:'Usuarios',icon:UserRoundCog,permission:'users:manage'},
  {id:'roles',label:'Roles y permisos',icon:KeyRound,permission:'users:manage'},
  {id:'settings',label:'Configuración',icon:Settings2,permission:'settings:manage'},
];

export default function App() {
  const[loginNotice,setLoginNotice]=useState('');const[user,setUser]=useState<User|null>(null);const[checking,setChecking]=useState(true);
  useEffect(()=>{api<User>('/auth/me').then(setUser).catch(()=>{}).finally(()=>setChecking(false)); const expired=()=>setUser(null);window.addEventListener('session-expired',expired);return()=>window.removeEventListener('session-expired',expired);},[]);
  if(checking)return <div className="startup"><Brand/><LoaderCircle className="spin" size={22}/></div>;
  if(!user)return <Login notice={loginNotice} onLogin={u=>{setLoginNotice('');setUser(u);}}/>;
  return <Workspace user={user} onUser={setUser} onLogout={(message)=>{setLoginNotice(message||'');setUser(null);}}/>;
}

function Brand() {return <div className="brand" role="img" aria-label="Sentinel · Concientización en ciberseguridad"><img className="brand-symbol" src={sentinelMark} width={40} height={44} alt=""/><span aria-hidden="true">sentinel<span className="brand-point">.</span><small>SECURITY AWARENESS</small></span></div>;}

function Workspace({user,onUser,onLogout}: {user:User;onUser:(user:User)=>void;onLogout:(message?:string)=>void}) {
  const permitted=navigation.filter(n=>user.permissions.includes(n.permission));
  const[page,setPage]=useState(()=>{const route=location.hash.slice(1).split('/')[0];return (route==='profile'?'profile':permitted.find(n=>n.id===route)?.id)||permitted[0]?.id||'dashboard';});
  const[mobile,setMobile]=useState(false);const[newCampaign,setNewCampaign]=useState(false);const[toast,setToast]=useState('');const[revision,setRevision]=useState(0);const[departmentsRevision,setDepartmentsRevision]=useState(0);
  const{data:departments}=useLoad<Item[]>('/departments',departmentsRevision);
  const notify=useCallback((s:string)=>setToast(s),[]);
  useEffect(()=>{if(!toast)return;const t=setTimeout(()=>setToast(''),6500);return()=>clearTimeout(t);},[toast]);
  useEffect(()=>{if(location.hash.slice(1).split('/')[0]!==page)location.hash=page;post('/navigation',{module:page,event:'enter'}).catch(()=>{});return()=>{post('/navigation',{module:page,event:'leave'}).catch(()=>{});};},[page]);
  useEffect(()=>{const change=()=>{const id=location.hash.slice(1).split('/')[0];if(id==='profile'||permitted.some(n=>n.id===id))setPage(id);};window.addEventListener('hashchange',change);return()=>window.removeEventListener('hashchange',change);},[user]);
  const navigate=(p:string)=>{setPage(p);setMobile(false);};
  const common={user,departments:departments||[],notify};
  return <div className="app-shell"><a href="#main-content" className="skip-link">Ir al contenido</a>{mobile&&<div className="sidebar-overlay" onClick={()=>setMobile(false)}/>}
    <aside className={'sidebar '+(mobile?'is-open':'')}><Brand/><div className="organization"><span className="organization-avatar">L</span><div><strong>Laboratorio académico</strong><small>Entorno local controlado</small></div><ShieldCheck size={16}/></div><nav aria-label="Navegación principal">{permitted.map((n,i)=><div key={n.id}>{(n.group||i===0)&&<p className="nav-group">{n.group||'ESPACIO DE TRABAJO'}</p>}<button className={'nav-item '+(page===n.id?'active':'')} onClick={()=>navigate(n.id)}><n.icon size={18} strokeWidth={1.65}/><span>{n.label}</span>{page===n.id&&<span className="nav-active-dot"/>}</button></div>)}</nav><div className="sidebar-bottom"><div className="lab-status"><span className="live-dot"/><div><strong>Simulación educativa</strong><small>Sin captura de credenciales</small></div></div><a href="/docs" target="_blank" rel="noreferrer">Documentación API<ExternalLink size={13}/></a><div className="sidebar-version">SENTINEL v1.0 <span>CASO 13</span></div></div></aside>
    <div className="app-body"><header className="topbar"><div className="breadcrumb"><button className="icon-button mobile-menu" aria-label={mobile?'Cerrar menú':'Abrir menú'} onClick={()=>setMobile(!mobile)}>{mobile?<PanelLeftClose size={20}/>:<PanelLeftOpen size={20}/>}</button><span>Espacio de trabajo</span><ChevronRight size={13}/><strong>{page==='profile'?'Mi perfil':navigation.find(n=>n.id===page)?.label}</strong></div><div className="topbar-right"><ThemeToggle/><span className="topbar-divider"/><AccountMenu user={user} onProfile={()=>navigate('profile')} onLogout={onLogout} onSettings={()=>navigate('settings')} notify={notify}/></div></header>
    <main id="main-content" key={page} className="main-content">
      {page==='profile'&&<ProfilePage user={user} onUser={onUser} onLogout={onLogout} notify={notify}/>}
      {page==='dashboard'&&<Dashboard {...common} onNavigate={navigate} onNew={()=>setNewCampaign(true)}/>}
      {page==='campaigns'&&<><div className="floating-page-action">{user.permissions.includes('campaigns:write')&&<button className="button primary" onClick={()=>setNewCampaign(true)}><Send size={16}/>Nueva campaña</button>}</div><Campaigns {...common} refresh={revision}/></>}
      {page==='participants'&&<Participants {...common} onDepartments={()=>setDepartmentsRevision(r=>r+1)}/>}
      {page==='templates'&&<Templates {...common}/>}
      {page==='lab'&&<LabPage/>}
      {page==='reports'&&<Reports {...common}/>}
      {page==='audit'&&<Audit user={user} notify={notify}/>}
      {page==='settings'&&<Settings notify={notify}/>}
      {page==='users'&&<UsersAdmin {...common}/>}
      {page==='roles'&&<RolesAdmin notify={notify}/>}
    </main><footer className="app-footer"><span><ShieldCheck size={13}/>Concientización y formación en seguridad</span><span>Datos y horarios en tu zona local</span></footer></div>
    {newCampaign&&<CampaignForm departments={departments||[]} onClose={()=>setNewCampaign(false)} onSaved={()=>{setRevision(r=>r+1);setPage('campaigns');notify('Campaña creada. Ya puedes ejecutarla o esperar su programación.');}}/>}
    {toast&&<div className="toast" role="status"><CheckCircle2 size={19}/><span>{toast}</span><button aria-label="Cerrar aviso" onClick={()=>setToast('')}><X size={16}/></button></div>}
  </div>;
}

function Login({onLogin,notice=''}: {onLogin:(u:User)=>void;notice?:string}) {
  const resetToken=new URLSearchParams(location.search).get('reset');
  const[mode,setMode]=useState(resetToken?'reset':'login');const[email,setEmail]=useState('admin@admin.com');const[password,setPassword]=useState('');const[showPassword,setShowPassword]=useState(false);const[error,setError]=useState('');const[message,setMessage]=useState(notice);const[busy,setBusy]=useState(false);
  return <div className="login-layout"><section className="login-editorial"><Brand/><div className="login-visual" aria-hidden="true"><div className="orbit orbit-one"/><div className="orbit orbit-two"/><div className="orbit orbit-three"/><span className="orbit-point point-one"/><span className="orbit-point point-two"/><span className="orbit-point point-three"/><div className="shield-center"><img src={sentinelMark} width={84} height={84} alt=""/></div><span className="visual-label label-top">OBSERVAR</span><span className="visual-label label-right">RECONOCER</span><span className="visual-label label-bottom">REPORTAR</span></div><div className="login-copy"><p className="eyebrow">LABORATORIO DE CONCIENTIZACIÓN</p><h1>La seguridad también<br/>se aprende.</h1><p>Simulaciones educativas para comprender el riesgo y fortalecer los hábitos de tu equipo.</p></div><footer><span>Sentinel · Caso 13</span><span>Entorno controlado</span></footer></section>
  <section className="login-form-wrap"><ThemeToggle className="login-theme-toggle"/><div className="login-mobile-brand"><Brand/></div><div className="login-form"><span className="login-lock"><LockKeyhole size={24}/></span><p className="eyebrow">ACCESO A LA PLATAFORMA</p><h2>{mode==='login'?'Bienvenido al laboratorio':mode==='forgot'?'Recuperar acceso':'Nueva contraseña'}</h2><p>{mode==='login'?'Ingresa con tu cuenta para continuar.':mode==='forgot'?'Te enviaremos un enlace al buzón configurado.':'Elige una contraseña de al menos 12 caracteres.'}</p><form onSubmit={async e=>{e.preventDefault();setError('');setMessage('');setBusy(true);try{if(mode==='login'){onLogin(await post('/auth/login',{email,password}));}else if(mode==='forgot'){const r=await post('/auth/forgot',{email});setMessage(r.message);}else{const r=await post('/auth/reset',{token:resetToken,password});setMessage(r.message);history.replaceState(null,'','/');setMode('login');setPassword('');}}catch(e){setError((e as Error).message);}finally{setBusy(false);}}}>
    {mode!=='reset'&&<label className="field"><span>Correo electrónico</span><div className="input-icon"><Mail size={17}/><input autoComplete="username" type="email" value={email} placeholder="Ingresa tu correo electrónico" required onChange={e=>setEmail(e.target.value)}/></div></label>}
    {mode!=='forgot'&&<div className="field password-field"><label htmlFor="auth-password">Contraseña</label><div className="input-icon"><KeyRound size={17}/><input id="auth-password" className="password-input" type={showPassword?'text':'password'} autoComplete={mode==='login'?'current-password':'new-password'} minLength={mode==='reset'?12:1} maxLength={256} value={password} required onChange={e=>setPassword(e.target.value)} placeholder="Tu contraseña de acceso"/><button className="password-toggle" type="button" aria-controls="auth-password" aria-pressed={showPassword} aria-label={showPassword?'Ocultar contraseña':'Mostrar contraseña'} title={showPassword?'Ocultar contraseña':'Mostrar contraseña'} onClick={()=>setShowPassword(v=>!v)}>{showPassword?<EyeOff size={18}/>:<Eye size={18}/>}</button></div></div>}
    {mode==='login'&&<button className="forgot-link" type="button" onClick={()=>{setMode('forgot');setShowPassword(false);setError('');}}>Olvidé mi contraseña</button>}
    {error&&<p className="form-error" role="alert">{error}</p>}{message&&<p className="form-success" role="status">{message}</p>}
    <button className="button primary login-submit" disabled={busy}>{busy?<LoaderCircle size={17} className="spin"/>:null}{mode==='login'?'Iniciar sesión':mode==='forgot'?'Enviar instrucciones':'Guardar contraseña'}{!busy&&<ArrowRight size={17}/>}</button>
  </form>{mode!=='login'&&<button className="text-link back-to-login" onClick={()=>{setMode('login');setShowPassword(false);setError('');setMessage('');}}>Volver al inicio de sesión</button>}<div className="login-help"><ShieldCheck size={16}/><p>Las credenciales iniciales están en <code>.local/access.txt</code>, dentro de la carpeta del proyecto.</p></div><p className="login-footnote">Acceso exclusivo a usuarios autorizados.</p></div></section></div>;
}
