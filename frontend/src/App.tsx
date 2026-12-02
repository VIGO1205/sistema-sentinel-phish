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
import { LanguageToggle, useT, type TKey } from './i18n';
import { AccountMenu } from './AccountMenu';
import { ProfilePage } from './ProfilePage';
import { LabPage } from './LabPage';
import { Assistant } from './Assistant';

type NavItem = {id:string;label:TKey;icon:typeof LayoutDashboard;permission:string;group?:TKey};
const navigation: NavItem[] = [
  {id:'dashboard',label:'nav.dashboard',icon:LayoutDashboard,permission:'dashboard:read',group:'nav.group.lab'},
  {id:'campaigns',label:'nav.campaigns',icon:Send,permission:'campaigns:read'},
  {id:'participants',label:'nav.participants',icon:Users,permission:'participants:read'},
  {id:'templates',label:'nav.templates',icon:FileText,permission:'templates:read'},
  {id:'lab',label:'nav.lab',icon:FlaskConical,permission:'settings:manage'},
  {id:'reports',label:'nav.reports',icon:ClipboardList,permission:'reports:read',group:'nav.group.admin'},
  {id:'audit',label:'nav.audit',icon:Fingerprint,permission:'audit:read'},
  {id:'users',label:'nav.users',icon:UserRoundCog,permission:'users:manage'},
  {id:'roles',label:'nav.roles',icon:KeyRound,permission:'users:manage'},
  {id:'settings',label:'nav.settings',icon:Settings2,permission:'settings:manage'},
];

export default function App() {
  const[loginNotice,setLoginNotice]=useState('');const[user,setUser]=useState<User|null>(null);const[checking,setChecking]=useState(true);
  useEffect(()=>{api<User>('/auth/me').then(setUser).catch(()=>{}).finally(()=>setChecking(false)); const expired=()=>setUser(null);window.addEventListener('session-expired',expired);return()=>window.removeEventListener('session-expired',expired);},[]);
  if(checking)return <div className="startup"><Brand/><LoaderCircle className="spin" size={22}/></div>;
  if(!user)return <Login notice={loginNotice} onLogin={u=>{setLoginNotice('');setUser(u);}}/>;
  return <Workspace user={user} onUser={setUser} onLogout={(message)=>{setLoginNotice(message||'');setUser(null);}}/>;
}

function Brand() {const t=useT();return <div className="brand" role="img" aria-label={t('brand.aria')}><img className="brand-symbol" src={sentinelMark} width={40} height={44} alt=""/><span aria-hidden="true">sentinel<span className="brand-point">.</span><small>SECURITY AWARENESS</small></span></div>;}

function Workspace({user,onUser,onLogout}: {user:User;onUser:(user:User)=>void;onLogout:(message?:string)=>void}) {
  const t=useT();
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
  const current=navigation.find(n=>n.id===page);
  return <div className="app-shell"><a href="#main-content" className="skip-link">{t('app.skip')}</a>{mobile&&<div className="sidebar-overlay" onClick={()=>setMobile(false)}/>}
    <aside className={'sidebar '+(mobile?'is-open':'')}><Brand/><div className="organization"><span className="organization-avatar">L</span><div><strong>{t('app.org.name')}</strong><small>{t('app.org.sub')}</small></div><ShieldCheck size={16}/></div><nav aria-label={t('app.nav_aria')}>{permitted.map((n,i)=><div key={n.id}>{(n.group||i===0)&&<p className="nav-group">{t(n.group||'nav.group.workspace')}</p>}<button className={'nav-item '+(page===n.id?'active':'')} onClick={()=>navigate(n.id)}><n.icon size={18} strokeWidth={1.65}/><span>{t(n.label)}</span>{page===n.id&&<span className="nav-active-dot"/>}</button></div>)}</nav><div className="sidebar-bottom"><div className="lab-status"><span className="live-dot"/><div><strong>{t('app.sim')}</strong><small>{t('app.nocreds')}</small></div></div><a href="/docs" target="_blank" rel="noreferrer">{t('app.apidocs')}<ExternalLink size={13}/></a><div className="sidebar-version">SENTINEL v1.0 <span>CASO 13</span></div></div></aside>
    <div className="app-body"><header className="topbar"><div className="breadcrumb"><button className="icon-button mobile-menu" aria-label={mobile?t('app.menu_close'):t('app.menu_open')} onClick={()=>setMobile(!mobile)}>{mobile?<PanelLeftClose size={20}/>:<PanelLeftOpen size={20}/>}</button><span>{t('app.workspace')}</span><ChevronRight size={13}/><strong>{page==='profile'?t('app.profile'):current?t(current.label):''}</strong></div><div className="topbar-right"><ThemeToggle/><LanguageToggle/><span className="topbar-divider"/><AccountMenu user={user} onProfile={()=>navigate('profile')} onLogout={onLogout} onSettings={()=>navigate('settings')} notify={notify}/></div></header>
    <main id="main-content" key={page} className="main-content">
      {page==='profile'&&<ProfilePage user={user} onUser={onUser} onLogout={onLogout} notify={notify}/>}
      {page==='dashboard'&&<Dashboard {...common} onNavigate={navigate} onNew={()=>setNewCampaign(true)}/>}
      {page==='campaigns'&&<><div className="floating-page-action">{user.permissions.includes('campaigns:write')&&<button className="button primary" onClick={()=>setNewCampaign(true)}><Send size={16}/>{t('campaign.new')}</button>}</div><Campaigns {...common} refresh={revision}/></>}
      {page==='participants'&&<Participants {...common} onDepartments={()=>setDepartmentsRevision(r=>r+1)}/>}
      {page==='templates'&&<Templates {...common}/>}
      {page==='lab'&&<LabPage/>}
      {page==='reports'&&<Reports {...common}/>}
      {page==='audit'&&<Audit user={user} notify={notify}/>}
      {page==='settings'&&<Settings notify={notify}/>}
      {page==='users'&&<UsersAdmin {...common}/>}
      {page==='roles'&&<RolesAdmin notify={notify}/>}
    </main><footer className="app-footer"><span><ShieldCheck size={13}/>{t('app.footer1')}</span><span>{t('app.footer2')}</span></footer></div>
    <Assistant user={user} page={page} onSettings={()=>navigate('settings')}/>
    {newCampaign&&<CampaignForm departments={departments||[]} onClose={()=>setNewCampaign(false)} onSaved={()=>{setRevision(r=>r+1);setPage('campaigns');notify(t('campaign.created'));}}/>}
    {toast&&<div className="toast" role="status"><CheckCircle2 size={19}/><span>{toast}</span><button aria-label={t('app.toast_close')} onClick={()=>setToast('')}><X size={16}/></button></div>}
  </div>;
}

function Login({onLogin,notice=''}: {onLogin:(u:User)=>void;notice?:string}) {
  const t=useT();
  const resetToken=new URLSearchParams(location.search).get('reset');
  const[mode,setMode]=useState(resetToken?'reset':'login');const[email,setEmail]=useState('admin@admin.com');const[password,setPassword]=useState('');const[showPassword,setShowPassword]=useState(false);const[error,setError]=useState('');const[message,setMessage]=useState(notice);const[busy,setBusy]=useState(false);
  const m=mode as 'login'|'forgot'|'reset';
  return <div className="login-layout"><section className="login-editorial"><Brand/><div className="login-visual" aria-hidden="true"><div className="orbit orbit-one"/><div className="orbit orbit-two"/><div className="orbit orbit-three"/><span className="orbit-point point-one"/><span className="orbit-point point-two"/><span className="orbit-point point-three"/><div className="shield-center"><img src={sentinelMark} width={84} height={84} alt=""/></div><span className="visual-label label-top">{t('login.observe')}</span><span className="visual-label label-right">{t('login.recognize')}</span><span className="visual-label label-bottom">{t('login.report')}</span></div><div className="login-copy"><p className="eyebrow">{t('login.eyebrow_lab')}</p><h1>{t('login.h1a')}<br/>{t('login.h1b')}</h1><p>{t('login.copy')}</p></div><footer><span>{t('login.footer1')}</span><span>{t('login.footer2')}</span></footer></section>
  <section className="login-form-wrap"><div className="login-toggles"><ThemeToggle/><LanguageToggle/></div><div className="login-mobile-brand"><Brand/></div><div className="login-form"><span className="login-lock"><LockKeyhole size={24}/></span><p className="eyebrow">{t('login.access')}</p><h2>{t(`login.title.${m}`)}</h2><p>{t(`login.sub.${m}`)}</p><form onSubmit={async e=>{e.preventDefault();setError('');setMessage('');setBusy(true);try{if(mode==='login'){onLogin(await post('/auth/login',{email,password}));}else if(mode==='forgot'){const r=await post('/auth/forgot',{email});setMessage(r.message);}else{const r=await post('/auth/reset',{token:resetToken,password});setMessage(r.message);history.replaceState(null,'','/');setMode('login');setPassword('');}}catch(e){setError((e as Error).message);}finally{setBusy(false);}}}>
    {mode!=='reset'&&<label className="field"><span>{t('login.email')}</span><div className="input-icon"><Mail size={17}/><input autoComplete="username" type="email" value={email} placeholder={t('login.email_ph')} required onChange={e=>setEmail(e.target.value)}/></div></label>}
    {mode!=='forgot'&&<div className="field password-field"><label htmlFor="auth-password">{t('login.password')}</label><div className="input-icon"><KeyRound size={17}/><input id="auth-password" className="password-input" type={showPassword?'text':'password'} autoComplete={mode==='login'?'current-password':'new-password'} minLength={mode==='reset'?12:1} maxLength={256} value={password} required onChange={e=>setPassword(e.target.value)} placeholder={t('login.password_ph')}/><button className="password-toggle" type="button" aria-controls="auth-password" aria-pressed={showPassword} aria-label={showPassword?t('login.hide'):t('login.show')} title={showPassword?t('login.hide'):t('login.show')} onClick={()=>setShowPassword(v=>!v)}>{showPassword?<EyeOff size={18}/>:<Eye size={18}/>}</button></div></div>}
    {mode==='login'&&<button className="forgot-link" type="button" onClick={()=>{setMode('forgot');setShowPassword(false);setError('');}}>{t('login.forgot_link')}</button>}
    {error&&<p className="form-error" role="alert">{error}</p>}{message&&<p className="form-success" role="status">{message}</p>}
    <button className="button primary login-submit" disabled={busy}>{busy?<LoaderCircle size={17} className="spin"/>:null}{t(`login.submit.${m}`)}{!busy&&<ArrowRight size={17}/>}</button>
  </form>{mode!=='login'&&<button className="text-link back-to-login" onClick={()=>{setMode('login');setShowPassword(false);setError('');setMessage('');}}>{t('login.back')}</button>}<div className="login-help"><ShieldCheck size={16}/><p>{t('login.help_a')}<code>.local/access.txt</code>{t('login.help_b')}</p></div><p className="login-footnote">{t('login.footnote')}</p></div></section></div>;
}

