import csv
import hmac
import io
import logging
import secrets
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import timedelta, timezone
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, Depends, Request, Response, HTTPException, Header, Query
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, func, delete, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DBSession
from .config import settings
from .db import get_db, SessionLocal
from .models import *
from .schemas import *
from .security import current_user, require, audit, hash_password, check_password, digest, user_view, PERMISSIONS, is_allowed_origin
from .services import generate_template, validate_content, run_campaign, process_event, send_mail, dispatch_outbox, available_result, resolve_design
from .scenarios import SCENARIOS, VARIANTS, DECISION_LABELS, exercise_template, allowed_events
from .learning import participant_page, feedback_page, outcome_key, OUTCOME_LABELS, page as learning_page
from .analytics import dashboard, campaign_view
from .reports import render_report, MIME
from .seed import seed

log = logging.getLogger('sentinel')


@asynccontextmanager
async def lifespan(app):
    with SessionLocal() as db:
        seed(db)
    from .lab.jobs import recover
    recover()
    yield


app = FastAPI(title='Sentinel · Simulaciones adaptativas', version='1.0.0', lifespan=lifespan)
attempts = defaultdict(deque)


@app.middleware('http')
async def guard(request: Request, call_next):
    response = None
    if request.method in ('POST', 'PUT', 'PATCH', 'DELETE') and request.url.path.startswith(('/api/', '/learn/')):
        origin = request.headers.get('origin')
        if origin and not is_allowed_origin(origin, settings().app_url):
            log.warning('API origin rejected: origin=%r configured_app_url=%r', origin[:256], settings().app_url)
            response = JSONResponse(status_code=403, content={'detail': 'La dirección de acceso no está autorizada. Abre Sentinel desde su dirección local configurada.'})
    if response is None:
        response = await call_next(request)
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    # Native same-origin form POSTs need a non-opaque Origin. Never send a
    # participant token as a referrer to another origin.
    response.headers['Referrer-Policy'] = 'same-origin' if request.url.path.startswith('/learn/') else 'no-referrer'
    microphone = '()' if request.url.path.startswith('/learn/') else '(self)'
    response.headers['Permissions-Policy'] = f'camera=(), microphone={microphone}, geolocation=()'
    response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    if request.url.path in ('/docs', '/redoc'):
        # FastAPI's documentation loads its official UI distribution from this CDN.
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self' https://cdn.jsdelivr.net 'unsafe-inline'; style-src 'self' https://cdn.jsdelivr.net 'unsafe-inline'; img-src 'self' data: https://fastapi.tiangolo.com; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    if request.url.path.startswith('/api/') or request.url.path.startswith('/learn/'):
        response.headers['Cache-Control'] = 'no-store'
    return response


@app.exception_handler(IntegrityError)
async def integrity_handler(request, exc):
    return __import__('fastapi').responses.JSONResponse(status_code=409, content={'detail': 'El registro ya existe o tiene relaciones que impiden la operación.'})


def get_or_404(db, model, id):
    item = db.get(model, id)
    if not item:
        raise HTTPException(404, 'Registro no encontrado.')
    return item


def rate_limit(request, scope, max_attempts=8):
    key = (scope, request.client.host if request.client else 'unknown')
    queue = attempts[key]
    current = time.monotonic()
    while queue and queue[0] < current - 900:
        queue.popleft()
    if len(queue) >= max_attempts:
        raise HTTPException(429, 'Demasiados intentos. Intenta de nuevo en 15 minutos.')
    queue.append(current)


@app.get('/api/health')
def health(db: DBSession = Depends(get_db)):
    db.execute(text('SELECT 1'))
    return {'status': 'ok', 'database': 'postgresql' if settings().database_url.startswith('postgres') else 'sqlite', 'mail_mode': settings().mail_mode}


@app.post('/api/auth/login')
def login(data: Login, request: Request, response: Response, db: DBSession = Depends(get_db)):
    rate_limit(request, 'login')
    user = db.scalar(select(User).where(User.email == data.email))
    valid = check_password(data.password, user.password_hash if user else hash_password('dummy-comparison-value'))
    if not user or not user.active or not valid:
        audit(db, request, None, 'auth.login', 'auth', 'Credenciales rechazadas', 'denied')
        db.commit()
        raise HTTPException(401, 'Correo o contraseña incorrectos.')
    token = secrets.token_urlsafe(48)
    session = Session(id=digest(token), user_id=user.id, expires_at=now() + timedelta(hours=settings().session_hours))
    db.add(session)
    audit(db, request, user, 'auth.login', 'auth')
    db.commit()
    response.set_cookie('sentinel_session', token, httponly=True, samesite='strict', secure=settings().cookie_secure, max_age=settings().session_hours*3600)
    return user_view(user)


@app.get('/api/auth/me')
def me(user=Depends(current_user)):
    return user_view(user)


@app.post('/api/auth/logout')
def logout(request: Request, response: Response, user=Depends(current_user), db: DBSession = Depends(get_db)):
    session = db.get(Session, digest(request.cookies.get('sentinel_session', '')))
    if session:
        db.delete(session)
    audit(db, request, user, 'auth.logout', 'auth')
    db.commit()
    response.delete_cookie('sentinel_session')
    return {'ok': True}


@app.put('/api/auth/profile')
def update_profile(data: ProfileIn, request: Request, user=Depends(current_user), db: DBSession = Depends(get_db)):
    user.first_name = data.first_name
    user.last_name = data.last_name
    user.name = f'{data.first_name} {data.last_name}'
    audit(db, request, user, 'auth.profile_updated', 'auth')
    db.commit()
    return user_view(user)


@app.post('/api/auth/password')
def change_password(data: PasswordChange, request: Request, response: Response, user=Depends(current_user), db: DBSession = Depends(get_db)):
    rate_limit(request, 'password')
    if not check_password(data.current_password, user.password_hash):
        audit(db, request, user, 'auth.password_change_rejected', 'auth', outcome='denied')
        db.commit()
        raise HTTPException(400, 'La contraseña actual es incorrecta.')
    if check_password(data.password, user.password_hash):
        raise HTTPException(422, 'La nueva contraseña debe ser diferente de la actual.')
    user.password_hash = hash_password(data.password)
    db.execute(delete(Session).where(Session.user_id == user.id))
    db.execute(delete(ResetToken).where(ResetToken.user_id == user.id))
    audit(db, request, user, 'auth.password_changed', 'auth')
    db.commit()
    response.delete_cookie('sentinel_session')
    return {'message': 'Contraseña actualizada. Inicia sesión nuevamente.'}


@app.post('/api/auth/forgot')
def forgot(data: Email, request: Request, db: DBSession = Depends(get_db)):
    rate_limit(request, 'forgot', 4)
    user = db.scalar(select(User).where(User.email == data.email, User.active.is_(True)))
    if user:
        token = secrets.token_urlsafe(32)
        db.add(ResetToken(id=digest(token), user_id=user.id, expires_at=now() + timedelta(minutes=20)))
        try:
            send_mail(user.email, 'Recuperación de acceso a Sentinel', f'Abre {settings().app_url}/?reset={token} para establecer una nueva contraseña. Este enlace expira en 20 minutos.')
        except Exception:
            log.warning('Password reset SMTP unavailable')
        audit(db, request, user, 'auth.reset_requested', 'auth')
        db.commit()
    return {'message': 'Si la cuenta existe, recibirás instrucciones en el buzón configurado.'}


@app.post('/api/auth/reset')
def reset_password(data: Reset, request: Request, db: DBSession = Depends(get_db)):
    rate_limit(request, 'reset')
    token = db.get(ResetToken, digest(data.token))
    if not token or token.used or token.expires_at < now():
        raise HTTPException(400, 'Enlace inválido o expirado.')
    user = db.get(User, token.user_id)
    user.password_hash = hash_password(data.password)
    token.used = True
    db.execute(delete(Session).where(Session.user_id == user.id))
    audit(db, request, user, 'auth.password_changed', 'auth')
    db.commit()
    return {'message': 'Contraseña actualizada. Inicia sesión nuevamente.'}


@app.get('/api/departments')
def departments(user=Depends(current_user), db: DBSession = Depends(get_db)):
    return [dict(id=d.id, name=d.name) for d in db.scalars(select(Department).order_by(Department.name)).all()]


@app.post('/api/departments')
def add_department(data: DepartmentIn, request: Request, user=Depends(require('participants:write')), db: DBSession = Depends(get_db)):
    dep = Department(name=data.name.strip())
    db.add(dep)
    audit(db, request, user, 'department.create', 'participants', dep.name)
    db.commit()
    return dict(id=dep.id, name=dep.name)


@app.get('/api/users')
def users(user=Depends(require('users:manage')), db: DBSession = Depends(get_db)):
    return [user_view(u) for u in db.scalars(select(User).order_by(User.name)).all()]


@app.get('/api/roles')
def roles(user=Depends(require('users:manage')), db: DBSession = Depends(get_db)):
    return {'items': [dict(id=r.id, name=r.name, permissions=[p.code for p in r.permissions]) for r in db.scalars(select(Role)).all()], 'permissions': PERMISSIONS}


@app.post('/api/roles')
def add_role(data: RoleIn, request: Request, user=Depends(require('users:manage')), db: DBSession = Depends(get_db)):
    if set(data.permissions) - set(PERMISSIONS):
        raise HTTPException(422, 'Permisos desconocidos.')
    role = Role(name=data.name, permissions=[Permission(code=p) for p in set(data.permissions)])
    db.add(role)
    audit(db, request, user, 'role.create', 'users', data.name)
    db.commit()
    return {'id': role.id}


@app.put('/api/roles/{id}')
def update_role(id: str, data: RoleIn, request: Request, user=Depends(require('users:manage')), db: DBSession = Depends(get_db)):
    role = get_or_404(db, Role, id)
    if role.name == 'Superadministrador':
        raise HTTPException(409, 'El rol de recuperación de administración está protegido.')
    if set(data.permissions) - set(PERMISSIONS):
        raise HTTPException(422, 'Permisos desconocidos.')
    role.name = data.name
    role.permissions.clear()
    db.flush()
    role.permissions = [Permission(code=p) for p in set(data.permissions)]
    audit(db, request, user, 'role.update', 'users', role.name)
    db.commit()
    return {'ok': True}


def save_user(db, data, existing=None):
    get_or_404(db, Role, data.role_id)
    if data.department_id:
        get_or_404(db, Department, data.department_id)
    if existing is None and not data.password:
        raise HTTPException(422, 'Se requiere una contraseña de al menos 12 caracteres.')
    user = existing or User(password_hash=hash_password(data.password))
    if existing and existing.name != data.name:
        user.first_name = None
        user.last_name = None
    for key, value in data.model_dump(exclude={'password'}).items():
        setattr(user, key, value)
    if data.password:
        user.password_hash = hash_password(data.password)
    db.add(user)
    return user


@app.post('/api/users')
def add_user(data: UserIn, request: Request, user=Depends(require('users:manage')), db: DBSession = Depends(get_db)):
    item = save_user(db, data)
    audit(db, request, user, 'user.create', 'users', data.email)
    db.commit()
    return {'id': item.id}


@app.put('/api/users/{id}')
def update_user(id: str, data: UserIn, request: Request, user=Depends(require('users:manage')), db: DBSession = Depends(get_db)):
    item = get_or_404(db, User, id)
    if item.id == user.id and (not data.active or data.role_id != user.role_id):
        raise HTTPException(409, 'No puedes quitarte el acceso administrativo de esta sesión.')
    old_role, old_active = item.role_id, item.active
    save_user(db, data, item)
    if not data.active or data.password or old_role != data.role_id:
        db.execute(delete(Session).where(Session.user_id == id))
    audit(db, request, user, 'user.update', 'users', data.email)
    db.commit()
    return {'ok': True}


@app.get('/api/participants')
def participants(q: str = '', department_id: str | None = None, page: int = Query(1, ge=1), limit: int = Query(15, ge=1, le=100), user=Depends(require('participants:read')), db: DBSession = Depends(get_db)):
    query = select(Participant)
    if q:
        query = query.where(Participant.name.ilike(f'%{q[:100]}%') | Participant.email.ilike(f'%{q[:100]}%'))
    if department_id:
        query = query.where(Participant.department_id == department_id)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(query.order_by(Participant.name).offset((page-1)*limit).limit(limit)).all()
    return {'total': total, 'items': [dict(id=p.id, name=p.name, email=p.email, department_id=p.department_id, department=p.department.name, profile=p.profile, consent=p.consent, active=p.active) for p in items]}


def save_participant(db, data, existing=None):
    get_or_404(db, Department, data.department_id)
    if data.email.split('@')[-1] not in [d.strip().lower() for d in settings().allowed_domains.split(',')]:
        raise HTTPException(422, 'El dominio no está autorizado. Revisa ALLOWED_DOMAINS.')
    p = existing or Participant()
    for k, v in data.model_dump().items():
        setattr(p, k, v)
    db.add(p)
    return p


@app.post('/api/participants')
def add_participant(data: ParticipantIn, request: Request, user=Depends(require('participants:write')), db: DBSession = Depends(get_db)):
    p = save_participant(db, data)
    audit(db, request, user, 'participant.create', 'participants', data.email)
    db.commit()
    return {'id': p.id}


@app.put('/api/participants/{id}')
def update_participant(id: str, data: ParticipantIn, request: Request, user=Depends(require('participants:write')), db: DBSession = Depends(get_db)):
    save_participant(db, data, get_or_404(db, Participant, id))
    audit(db, request, user, 'participant.update', 'participants', data.email)
    db.commit()
    return {'ok': True}


@app.get('/api/participants/{id}/history')
def participant_history(id: str, user=Depends(require('participants:read')), db: DBSession = Depends(get_db)):
    get_or_404(db, Participant, id)
    rows = db.execute(select(Result, Campaign.name).join(Campaign).where(Result.participant_id == id).order_by(Result.created_at.desc())).all()
    return [dict(campaign=name, **result_view(r)) for r, name in rows]


def template_view(t):
    return dict(id=t.id, name=t.name, subject=t.subject, body=t.body, difficulty=t.difficulty, message_type=t.message_type, experience_version=t.experience_version, scenario=t.scenario, scenario_label=SCENARIOS[t.scenario]['label'], variant_key=t.variant_key, sender_name=t.sender_name, signature=t.signature, design=t.design, department_id=t.department_id, source=t.source, created_at=t.created_at)


@app.get('/api/scenarios')
def scenario_catalog(user=Depends(require('templates:read'))):
    return {'version': 1, 'items': [dict(id=key, **{name: spec[name] for name in ('label', 'description', 'action', 'action_label', 'cta')}, variants=[dict(id=variant, label=f'Variante {variant.upper()} · {spec["topics"][index]}', brand=spec['brands'][index]) for index, variant in enumerate(VARIANTS)], criteria=dict(phishing='Reportar o rechazar (si está disponible): acierto. Confiar, aprobar, confirmar o enviar: phishing no identificado.', legitimate='Completar la acción prevista o confiar: acierto. Reportar o rechazar: falsa alarma.', pending='Sin decisión explícita: pendiente. Abrir el enlace por GET no modifica eventos.')) for key, spec in SCENARIOS.items()]}


@app.get('/api/templates/{id}/preview', response_class=HTMLResponse)
def preview_template(id: str, step: Literal['landing', 'login', 'feedback'] = 'landing', decision: ExerciseEvent = 'report', user=Depends(require('templates:read')), db: DBSession = Depends(get_db)):
    template = get_or_404(db, Template, id)
    if template.experience_version < 2:
        return HTMLResponse(learning_page('<div class="feedback"><h1>Formato educativo anterior</h1><p>Esta plantilla conserva la página que anuncia la simulación antes de la decisión. Genera una nueva versión desde Plantillas para utilizar el recorrido realista.</p></div>', preview=True, feedback=True))
    if step == 'feedback':
        if decision == 'click' or decision not in allowed_events(template):
            raise HTTPException(422, 'La decisión no corresponde a este escenario.')
        return HTMLResponse(feedback_page(template, decision, preview=True))
    return HTMLResponse(participant_page(template, f'/api/templates/{id}/preview', step=step, preview=True))


@app.get('/api/templates')
def templates(user=Depends(require('templates:read')), db: DBSession = Depends(get_db)):
    return [template_view(t) for t in db.scalars(select(Template).order_by(Template.created_at.desc())).all()]


@app.post('/api/templates/generate')
async def generate(data: GenerateIn, request: Request, user=Depends(require('templates:write')), db: DBSession = Depends(get_db)):
    t, context = await generate_template(db, data)
    db.add(t)
    audit(db, request, user, 'template.generate', 'templates', f'{t.source} | {context}')
    db.commit()
    return {'template': template_view(t), 'context': context}


@app.post('/api/templates/draft')
async def draft_template(data: GenerateIn, user=Depends(require('templates:write')), db: DBSession = Depends(get_db)):
    template, context = await generate_template(db, data)
    return {'template': template_view(template), 'context': context}


def prepare_template(data, db):
    validate_content(data.subject, data.body + ('\n\n' + data.signature if data.signature else ''))
    if data.department_id:
        get_or_404(db, Department, data.department_id)
    variant, design = resolve_design(db, data)
    values = data.model_dump()
    values.update(variant_key=variant, design=design, experience_version=3)
    return Template(**values)


@app.post('/api/templates/preview')
def draft_preview(data: TemplateIn, step: Literal['landing', 'login', 'feedback'] = 'landing', decision: ExerciseEvent = 'report', user=Depends(require('templates:write')), db: DBSession = Depends(get_db)):
    template = prepare_template(data, db)
    if step == 'feedback' and (decision == 'click' or decision not in allowed_events(template)):
        raise HTTPException(422, 'La decisión no corresponde a este escenario.')
    html = feedback_page(template, decision, preview=True) if step == 'feedback' else participant_page(template, '#', step=step, preview=True)
    return {'html': html, 'template': template_view(template)}


@app.post('/api/templates')
def add_template(data: TemplateIn, request: Request, user=Depends(require('templates:write')), db: DBSession = Depends(get_db)):
    t = prepare_template(data, db)
    db.add(t)
    audit(db, request, user, 'template.create', 'templates', t.name)
    db.commit()
    return template_view(t)


@app.get('/api/campaigns')
def campaigns(user=Depends(require('campaigns:read')), db: DBSession = Depends(get_db)):
    return dashboard(db)['campaigns']


@app.post('/api/campaigns')
def add_campaign(data: CampaignIn, request: Request, user=Depends(require('campaigns:write')), db: DBSession = Depends(get_db)):
    template = get_or_404(db, Template, data.template_id)
    ids = list(dict.fromkeys(data.template_ids or [template.id]))
    if template.id not in ids:
        raise HTTPException(422, 'La plantilla principal debe formar parte de la composición.')
    pool = [get_or_404(db, Template, id) for id in ids]
    levels = set(t.difficulty for t in pool)
    if data.difficulty is not None and (len(levels) > 1 or data.difficulty != template.difficulty):
        raise HTTPException(422, f'El nivel de la campaña se hereda de la plantilla seleccionada: Nivel {template.difficulty}.')
    if data.department_id:
        get_or_404(db, Department, data.department_id)
    values = data.model_dump(exclude={'difficulty'})
    values['template_ids'] = ids
    values['difficulty'] = template.difficulty
    if data.scheduled_at:
        schedule = data.scheduled_at.astimezone(timezone.utc).replace(tzinfo=None) if data.scheduled_at.tzinfo else data.scheduled_at
        if schedule < now():
            raise HTTPException(422, 'La programación debe estar en el futuro.')
        if not data.authorized:
            raise HTTPException(422, 'La programación requiere autorización.')
        values['scheduled_at'] = schedule
    c = Campaign(**values, created_by=user.id, status='scheduled' if data.scheduled_at else 'draft')
    db.add(c)
    audit(db, request, user, 'campaign.create', 'campaigns', c.name)
    db.commit()
    return {'id': c.id, 'difficulty': c.difficulty if len(levels) == 1 else None, 'template_ids': ids}


@app.get('/api/campaigns/{id}/results')
def campaign_results(id: str, user=Depends(require('campaigns:read')), participant_access=Depends(require('participants:read')), db: DBSession = Depends(get_db)):
    campaign = get_or_404(db, Campaign, id)
    results = db.scalars(select(Result).where(Result.campaign_id == id).order_by(Result.created_at)).all()
    return {'campaign': campaign_view(campaign, results), 'items': [result_view(r) for r in results]}


def result_view(r):
    t = exercise_template(r)
    return dict(id=r.id, participant=r.participant.name, email=r.participant.email, template_id=t.id, template_name=t.name, scenario=t.scenario, scenario_label=SCENARIOS[t.scenario]['label'], variant_key=t.variant_key, difficulty=t.difficulty, message_type=t.message_type, repeated_experience=r.repeated_experience, sent_at=r.sent_at, clicked_at=r.clicked_at, submitted_at=r.submitted_at, reported_at=r.reported_at, trusted_at=r.trusted_at, approved_at=r.approved_at, acknowledged_at=r.acknowledged_at, declined_at=r.declined_at, decision=r.decision, decision_label=DECISION_LABELS.get(r.decision, 'Sin decisión'), assessment=OUTCOME_LABELS[outcome_key(r)])


@app.post('/api/campaigns/{id}/run')
def run(id: str, request: Request, user=Depends(require('campaigns:write')), db: DBSession = Depends(get_db)):
    return run_campaign(db, id, request, user)


@app.post('/api/campaigns/{id}/close')
def close(id: str, request: Request, user=Depends(require('campaigns:write')), db: DBSession = Depends(get_db)):
    c = get_or_404(db, Campaign, id)
    c.status = 'completed' if c.status == 'active' else 'cancelled'
    audit(db, request, user, 'campaign.close', 'campaigns', c.name)
    db.commit()
    return {'ok': True}


def automation(x_automation_key: str = Header(default='')):
    if not settings().automation_key or not hmac.compare_digest(x_automation_key, settings().automation_key):
        raise HTTPException(401, 'Clave de automatización inválida.')


@app.post('/api/automation/tick', dependencies=[Depends(automation)])
def tick(db: DBSession = Depends(get_db)):
    due = db.scalars(select(Campaign.id).where(Campaign.status == 'scheduled', Campaign.scheduled_at <= now())).all()
    outcomes = []
    for id in due:
        try:
            outcomes.append({'id': id, **run_campaign(db, id)})
        except HTTPException as exc:
            db.rollback()
            outcomes.append({'id': id, 'error': exc.detail})
    return {'campaigns': outcomes, 'outbox': dispatch_outbox(db)}


@app.post('/api/tracking')
def tracking(data: TrackingIn, db: DBSession = Depends(get_db)):
    process_event(db, data.token, data.event)
    return {'ok': True}


@app.get('/learn/{token}', response_class=HTMLResponse)
def learn(token: str, report: bool = False, step: Literal['landing', 'login'] = 'landing', db: DBSession = Depends(get_db)):
    # GET does not record a click: email scanners must not inflate the statistics.
    result = available_result(db, token)
    template = exercise_template(result)
    if template.experience_version >= 2:
        if result.decision:
            return HTMLResponse(feedback_page(template, result.decision))
        stage = 'login' if step == 'login' and result.clicked_at else 'landing'
        return HTMLResponse(participant_page(template, f'/learn/{token}', step=stage, report=report))
    label = 'Reportar este mensaje' if report else 'Revisar la actividad'
    return HTMLResponse(education_html(token, label, 'report' if report else 'click'))


def education_html(token, label, event):
    import html
    token = html.escape(token, quote=True)
    return f'''<!doctype html><html lang="es"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Práctica educativa · Sentinel</title><style>body{{background:#f2f5f3;font:17px system-ui;color:#203c34;padding:10vh 24px}}main{{max-width:600px;margin:auto}}h1{{font-size:38px}}button{{background:#216653;color:white;border:0;padding:16px 24px;border-radius:8px;font:inherit;cursor:pointer}}p{{line-height:1.7}}small{{color:#64756d}}</style><main><small>SENTINEL / FORMACIÓN EN SEGURIDAD</small><h1>Una pausa antes de abrir.</h1><p>Esta es una simulación autorizada. Aquí nunca se solicitan contraseñas, códigos ni información personal.</p><p>Comprueba el remitente, revisa el dominio del enlace y verifica cualquier solicitud por un canal conocido.</p><form method="post" action="/learn/{token}/{event}"><button>{label}</button></form><p><small>La interacción solo se registra al pulsar el botón. El enlace expira a los 90 días.</small></p></main></html>'''


@app.post('/learn/{token}/{event}', response_class=HTMLResponse)
async def record_education(token: str, event: ExerciseEvent, request: Request, db: DBSession = Depends(get_db)):
    if await request.body():
        raise HTTPException(422, 'Este formulario solo admite eventos, no valores de campos.')
    result = process_event(db, token, event)
    if exercise_template(result).experience_version >= 2:
        # POST/Redirect/GET keeps reloads on a valid page and avoids form resubmission.
        suffix = '' if result.decision else '?step=login'
        return RedirectResponse(f'/learn/{token}{suffix}', status_code=303)
    return HTMLResponse('<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Actividad registrada</title><body style="font:18px system-ui;max-width:600px;margin:12vh auto;padding:24px;color:#204a3d"><h1>Actividad registrada</h1><p>' + ('Gracias por reportar el mensaje. Ese hábito protege a tu equipo.' if event == 'report' else 'Reconocer un mensaje sospechoso requiere observar el remitente y verificar su contexto. Si dudas, repórtalo por el canal interno.') + '</p><p>Puedes cerrar esta página.</p></body></html>')


@app.get('/api/dashboard')
def dashboard_api(start: str | None = None, end: str | None = None, department_id: str | None = None, campaign_id: str | None = None, user=Depends(require('dashboard:read')), db: DBSession = Depends(get_db)):
    return dashboard(db, start=start, end=end, department_id=department_id, campaign_id=campaign_id)


@app.post('/api/navigation')
def navigation(data: NavigationIn, request: Request, user=Depends(current_user), db: DBSession = Depends(get_db)):
    audit(db, request, user, f'module.{data.event}', data.module)
    db.commit()
    return {'ok': True}


@app.get('/api/audit')
def audit_logs(q: str = '', page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100), user=Depends(require('audit:read')), db: DBSession = Depends(get_db)):
    query = select(AuditLog)
    if q:
        query = query.where(AuditLog.actor.ilike(f'%{q[:100]}%') | AuditLog.action.ilike(f'%{q[:100]}%') | AuditLog.module.ilike(f'%{q[:100]}%'))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(AuditLog.created_at.desc()).offset((page-1)*limit).limit(limit)).all()
    return {'total': total, 'items': [dict(id=r.id, actor=r.actor, role=r.role, action=r.action, module=r.module, outcome=r.outcome, ip=r.ip, session_id=r.session_id, detail=r.detail, created_at=r.created_at) for r in rows]}


@app.get('/api/audit/export')
def audit_export(request: Request, q: str = '', user=Depends(require('audit:read')), db: DBSession = Depends(get_db)):
    if 'reports:export' not in [p.code for p in user.role.permissions]:
        raise HTTPException(403, 'Sin permiso de exportación.')
    from .reports import safe_cell
    query = select(AuditLog).order_by(AuditLog.created_at.desc())
    if q:
        query = query.where(AuditLog.actor.ilike(f'%{q[:100]}%') | AuditLog.action.ilike(f'%{q[:100]}%') | AuditLog.module.ilike(f'%{q[:100]}%'))
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(['Fecha UTC', 'Actor', 'Rol', 'Acción', 'Módulo', 'Resultado', 'IP', 'Sesión', 'Detalle'])
    for r in db.scalars(query.limit(10000)).all():
        writer.writerow([safe_cell(v) for v in [r.created_at, r.actor, r.role, r.action, r.module, r.outcome, r.ip, r.session_id, r.detail]])
    audit(db, request, user, 'audit.export', 'audit')
    db.commit()
    return Response(out.getvalue().encode('utf-8-sig'), media_type='text/csv', headers={'Content-Disposition': 'attachment; filename="sentinel-auditoria.csv"'})


@app.get('/api/reports')
def reports(user=Depends(require('reports:read')), db: DBSession = Depends(get_db)):
    return [dict(id=r.id, kind=r.kind, format=r.format, actor=r.actor, filters=r.filters, created_at=r.created_at) for r in db.scalars(select(Report).order_by(Report.created_at.desc()).limit(100)).all()]


@app.get('/api/reports/export/{format}')
def export(format: Literal['pdf', 'docx', 'xlsx'], request: Request, kind: Literal['executive', 'operational'] = 'executive', start: str | None = None, end: str | None = None, department_id: str | None = None, campaign_id: str | None = None, user=Depends(require('reports:export')), db: DBSession = Depends(get_db)):
    filters = dict(start=start, end=end, department_id=department_id, campaign_id=campaign_id)
    content = render_report(db, format, kind, user.email, filters)
    db.add(Report(kind=kind, format=format, actor=user.email, filters=filters))
    audit(db, request, user, 'report.export', 'reports', f'{kind}.{format}')
    db.commit()
    return Response(content, media_type=MIME[format], headers={'Content-Disposition': f'attachment; filename="sentinel-{kind}.{format}"'})


@app.get('/api/settings')
def config_api(user=Depends(require('settings:manage')), db: DBSession = Depends(get_db)):
    cfg = settings()
    pending = db.scalar(select(func.count()).select_from(Outbox).where(Outbox.status == 'pending'))
    return {'mail_mode': cfg.mail_mode, 'allowed_domains': cfg.allowed_domains, 'smtp': f'{cfg.smtp_host}:{cfg.smtp_port}', 'database': 'PostgreSQL' if cfg.database_url.startswith('postgres') else 'SQLite · Desarrollo', 'ai_provider': cfg.ai_provider, 'llm_configured': bool(cfg.llm_api_key), 'langflow_configured': bool(cfg.langflow_flow_id and cfg.langflow_api_key), 'retention_days': cfg.retention_days, 'pending_messages': pending, 'session_hours': cfg.session_hours, 'inactivity_minutes': 30, 'seed_demo': cfg.seed_demo}


@app.post('/api/settings/retry-outbox')
def retry(request: Request, user=Depends(require('settings:manage')), db: DBSession = Depends(get_db)):
    result = dispatch_outbox(db)
    audit(db, request, user, 'outbox.retry', 'settings', str(result))
    db.commit()
    return result


@app.post('/api/settings/retention')
def retention(request: Request, user=Depends(require('settings:manage')), db: DBSession = Depends(get_db)):
    cutoff = now() - timedelta(days=settings().retention_days)
    ids = list(db.scalars(select(Result.id).join(Campaign).where(Result.created_at < cutoff, Campaign.status.in_(['completed', 'cancelled']))).all())
    if ids:
        db.execute(delete(Outbox).where(Outbox.result_id.in_(ids)))
        db.execute(delete(Result).where(Result.id.in_(ids)))
    db.execute(delete(Session).where(Session.expires_at < now()))
    db.execute(delete(ResetToken).where(ResetToken.expires_at < now()))
    audit(db, request, user, 'retention.apply', 'settings', f'{len(ids)} resultados eliminados. Bitácora preservada.')
    db.commit()
    return {'message': f'{len(ids)} resultados históricos eliminados conforme a la retención.'}


from .lab.router import router as lab_router
app.include_router(lab_router)
from .assistant import router as assistant_router
app.include_router(assistant_router)

dist = Path(__file__).resolve().parents[2] / 'frontend' / 'dist'
if dist.exists():
    app.mount('/assets', StaticFiles(directory=dist / 'assets'), name='assets')


@app.get('/{path:path}', include_in_schema=False)
def spa(path: str):
    if path.startswith(('api/', 'learn/')):
        raise HTTPException(404, 'Ruta no encontrada.')
    if (dist / 'index.html').exists():
        return FileResponse(dist / 'index.html')
    return HTMLResponse('<h1>Sentinel API</h1><p>Construye el frontend con npm run build en frontend/.</p><a href="/docs">OpenAPI</a>')
