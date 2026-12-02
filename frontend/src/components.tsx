import { useEffect, useId, useRef, useState, type FormEventHandler, type ReactNode } from 'react';
import { X, LoaderCircle, Search, ChevronLeft, ChevronRight, AlertCircle, Check, ArrowUpRight } from 'lucide-react';
import { api, Item } from './api';
import { DifficultySelector } from './Difficulty';
import { useT, type TKey } from './i18n';

export function useLoad<T>(path: string | null, refresh = 0) {
  const [data,setData] = useState<T | null>(null);
  const [error,setError] = useState('');
  const [loading,setLoading] = useState(true);
  useEffect(()=> {let active=true; setError(''); if(!path){setData(null);setLoading(false);return;} setLoading(true); api<T>(path).then(d=>{if(active)setData(d);}).catch(e=>{if(active)setError(e.message);}).finally(()=>{if(active)setLoading(false);});return()=>{active=false;};},[path,refresh]);
  return {data,error,loading};
}

export function LoadState({loading,error,empty=false}: {loading:boolean;error:string;empty?:boolean}) {
  const t=useT();
  if (loading) return <div className="state"><LoaderCircle className="spin" size={22}/><p>{t('common.loading')}</p></div>;
  if (error) return <div className="state error" role="alert"><AlertCircle size={24}/><p>{error}</p></div>;
  if (empty) return <div className="state"><p>{t('common.empty')}</p></div>;
  return null;
}

export function Badge({status}: {status:string}) {
  const t=useT();
  const labels:Record<string,TKey> = {active:'status.active',scheduled:'status.scheduled',draft:'status.draft',completed:'status.completed',cancelled:'status.cancelled',success:'status.success',denied:'status.denied',sent:'status.sent',pending:'status.pending'};
  return <span className={'badge '+status}><i/>{labels[status]?t(labels[status]):status}</span>;
}

export function PageTitle({eyebrow,title,description,children}: {eyebrow?:string;title:string;description:string;children?:ReactNode}) {
  const t=useT();
  return <div className="page-heading"><div><p className="eyebrow">{eyebrow??t('nav.group.workspace')}</p><h1>{title}</h1><p className="description">{description}</p></div><div className="heading-actions">{children}</div></div>;
}

export function SearchBox({value,onChange,placeholder}: {value:string;onChange:(v:string)=>void;placeholder?:string}) {
  const t=useT();const ph=placeholder??t('common.search');
  return <label className="search"><Search size={16}/><input aria-label={ph} placeholder={ph} value={value} onChange={e=>onChange(e.target.value)}/></label>;
}

export function Pagination({page,total,limit,onChange}: {page:number;total:number;limit:number;onChange:(p:number)=>void}) {
  const t=useT();
  const pages = Math.max(1,Math.ceil(total/limit));
  return <div className="pagination"><span>{t('pagination.range',{from:total ? (page-1)*limit+1 : 0,to:Math.min(page*limit,total),total})}</span><div><button className="icon-button" aria-label={t('pagination.prev')} disabled={page<=1} onClick={()=>onChange(page-1)}><ChevronLeft size={17}/></button><span>{page} / {pages}</span><button className="icon-button" aria-label={t('pagination.next')} disabled={page>=pages} onClick={()=>onChange(page+1)}><ChevronRight size={17}/></button></div></div>;
}

export function Modal({title,children,onClose,wide=false,className='',footer,onSubmit}: {title:string;children:ReactNode;onClose:()=>void;wide?:boolean;className?:string;footer?:ReactNode;onSubmit?:FormEventHandler<HTMLFormElement>}) {
  const t=useT(); const id=useId(); const ref=useRef<HTMLDivElement>(null);
  const content=<><div className="modal-scroll-content">{children}</div><div className="modal-footer">{footer ?? <button type="button" className="button secondary" onClick={onClose}>{t('common.close')}</button>}</div></>;
  useEffect(()=> {const previous=document.activeElement as HTMLElement; const old=document.body.style.overflow;document.body.style.overflow='hidden';ref.current?.querySelector<HTMLElement>('input,select,button')?.focus();
    function key(e:KeyboardEvent){if(e.key==='Escape')onClose();if(e.key==='Tab'){const items=Array.from(ref.current?.querySelectorAll<HTMLElement>('button:not(:disabled), input, select, textarea, a[href]')||[]);if(!items.length)return;const first=items[0],last=items[items.length-1];if(e.shiftKey&&document.activeElement===first){last.focus();e.preventDefault();}else if(!e.shiftKey&&document.activeElement===last){first.focus();e.preventDefault();}}}
    document.addEventListener('keydown',key);return()=>{document.body.style.overflow=old;document.removeEventListener('keydown',key);previous?.focus();};},[]);
  return <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)onClose();}}><div ref={ref} className={`modal ${wide?'wide':''} ${className}`} role="dialog" aria-modal="true" aria-labelledby={id}><div className="modal-header"><h2 id={id}>{title}</h2><button type="button" className="icon-button" aria-label={t('common.close')} onClick={onClose}><X size={20}/></button></div>{onSubmit ? <form className="modal-layout" onSubmit={onSubmit}>{content}</form> : <div className="modal-layout">{content}</div>}</div></div>;
}

export type Field = {name:string;label:string;type?:string;required?:boolean;minLength?:number;placeholder?:string;help?:string;options?:{value:string|number;label:string}[]};
export function FormModal({title,fields,initial={},onSubmit,onClose,submitLabel,description}: {title:string;fields:Field[];initial?:Item;onSubmit:(data:Item)=>Promise<unknown>;onClose:()=>void;submitLabel?:string;description?:string}) {
  const t=useT();const[values,setValues]=useState<Item>(initial);const[busy,setBusy]=useState(false);const[error,setError]=useState('');
  return <Modal title={title} onClose={onClose} onSubmit={async e=>{e.preventDefault();setBusy(true);setError('');try{await onSubmit(values);onClose();}catch(e){setError((e as Error).message);}finally{setBusy(false);}}} footer={<> <button type="button" className="button secondary" disabled={busy} onClick={onClose}>{t('common.cancel')}</button><button className="button primary" disabled={busy}>{busy?<LoaderCircle size={16} className="spin"/>:<Check size={16}/>} {submitLabel??t('common.save')}</button></>}>
    {description&&<p className="form-description">{description}</p>}
    <div className="form-fields">{fields.map(field=>field.type==='difficulty'?<fieldset className="difficulty-field" key={field.name}><legend>{field.label}</legend><DifficultySelector value={Number(values[field.name])||1} onChange={level=>setValues({...values,[field.name]:level})}/>{field.help&&<small>{field.help}</small>}</fieldset>:<label className={'field '+(field.type==='checkbox'?'check-field':'')} key={field.name}>
      {field.type==='checkbox'?<><input type="checkbox" checked={!!values[field.name]} onChange={e=>setValues({...values,[field.name]:e.target.checked})} required={field.required}/><span>{field.label}</span></>:<><span>{field.label}{field.required&&<b> *</b>}</span>
      {field.options?<select required={field.required} value={values[field.name]??''} onChange={e=>setValues({...values,[field.name]:e.target.value})}>{field.required&&!values[field.name]&&<option value="">{t('common.select')}</option>}{field.options.map(o=><option key={o.value} value={o.value}>{o.label}</option>)}</select>:field.type==='textarea'?<textarea rows={6} required={field.required} minLength={field.minLength} value={values[field.name]??''} placeholder={field.placeholder} onChange={e=>setValues({...values,[field.name]:e.target.value})}/>:<input type={field.type||'text'} required={field.required} minLength={field.minLength} value={values[field.name]??''} placeholder={field.placeholder} onChange={e=>setValues({...values,[field.name]:e.target.value})}/>}
      </>}{field.help&&<small>{field.help}</small>}</label>)}</div>
    {error&&<p className="form-error" role="alert"><AlertCircle size={16}/>{error}</p>}
    
  </Modal>;
}

export function TextLink({children,onClick}: {children:ReactNode;onClick:()=>void}) {return <button className="text-link" onClick={onClick}>{children}<ArrowUpRight size={15}/></button>;}
