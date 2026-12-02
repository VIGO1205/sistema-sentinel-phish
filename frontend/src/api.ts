import { translate, dateLocale } from './i18n';
export type Item = Record<string, any>;
export type User = {id: string; name: string; first_name: string; last_name: string; email: string; role: string; role_id: string; permissions: string[]; active: boolean};

export async function api<T = any>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch('/api' + path, {...options, headers: {'Content-Type': 'application/json', ...options.headers}, credentials: 'same-origin'});
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith('/auth/')) window.dispatchEvent(new Event('session-expired'));
    const body = await response.json().catch(() => ({}));
    const message = Array.isArray(body.detail) ? body.detail.map((d: Item) => `${d.loc?.slice(1).join('.')}: ${d.msg}`).join('; ') : body.detail;
    throw new Error(message || translate('error.generic', { status: response.status }));
  }
  return response.json();
}

export const post = (path: string, body?: unknown) => api(path, {method: 'POST', body: body === undefined ? undefined : JSON.stringify(body)});
export const put = (path: string, body: unknown) => api(path, {method: 'PUT', body: JSON.stringify(body)});
export function params(values: Item) { const q = new URLSearchParams(); Object.entries(values).forEach(([k,v]) => { if (v !== '' && v != null) q.set(k,String(v)); }); return q.toString(); }
export function date(value: string | undefined | null) {
  return value
    ? new Date(value.endsWith('Z') ? value : value + 'Z').toLocaleString(dateLocale(), { dateStyle: 'medium', timeStyle: 'short' })
    : '—';
}
export async function download(path: string, name: string) {
  const response = await fetch('/api'+path, {credentials:'same-origin'});
  if (!response.ok) { const error = await response.json().catch(()=>({})); throw new Error(error.detail || translate('error.file')); }
  const url = URL.createObjectURL(await response.blob());
  const anchor = document.createElement('a'); anchor.href=url; anchor.download=name; anchor.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}

