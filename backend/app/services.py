import json
import re
import secrets
import smtplib
from datetime import timedelta
from collections import Counter, defaultdict
from datetime import datetime
from email.message import EmailMessage
from email.utils import formataddr
from fastapi import HTTPException
from sqlalchemy import select
from .config import settings
from .models import Campaign, Participant, Result, Outbox, Template, Department, now
from .security import digest, audit
from .difficulty import LEVELS, local_content
from .learning import email_html
from .scenarios import SCENARIOS, VARIANTS, design_for, scenario_content, exercise_template, allowed_events, fingerprint


def authorized_recipient(participant):
    domains = [d.strip().lower() for d in settings().allowed_domains.split(',')]
    return participant.active and participant.consent and participant.email.rsplit('@', 1)[-1].lower() in domains


def send_mail(recipient, subject, body, html_body=None, sender_name=None):
    cfg = settings()
    # Capture mode may only connect to the local mail sink, never a remote SMTP server.
    if cfg.mail_mode == 'capture' and cfg.smtp_host not in ('localhost', '127.0.0.1', 'mailpit'):
        raise RuntimeError('El modo capture exige un buzón SMTP local.')
    if cfg.mail_mode not in ('capture', 'authorized'):
        raise RuntimeError('Modo de envío deshabilitado.')
    msg = EmailMessage()
    msg['From'], msg['To'], msg['Subject'] = formataddr((sender_name, cfg.mail_from)) if sender_name else cfg.mail_from, recipient, subject
    msg.set_content(body)
    if html_body:
        msg.add_alternative(html_body, subtype='html')
    with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=15) as smtp:
        if cfg.smtp_tls:
            smtp.starttls()
        if cfg.smtp_user:
            smtp.login(cfg.smtp_user, cfg.smtp_password)
        smtp.send_message(msg)


def validate_content(subject, body):
    # Plain text only. Tracking URLs are supplied by the application after validation.
    if re.search(r'https?://|www\.|<[^>]+>|[\r\n]', subject) or re.search(r'https?://|www\.|<[^>]+>', body):
        raise HTTPException(422, 'Usa texto sin HTML ni enlaces externos. El sistema agrega el enlace educativo.')
    if re.search(r'(introduce|ingresa|envía|envia|comparte|escribe|proporciona).{0,50}(contraseñ|password|código|codigo|tarjeta|credencial)', body, re.I):
        raise HTTPException(422, 'La plantilla no puede solicitar credenciales ni datos confidenciales.')
    if len(subject) > 200 or len(body) > 6000 or len(body) < 20:
        raise HTTPException(422, 'Longitud de plantilla inválida.')


def resolve_design(db, data):
    variant = data.variant_key
    if variant == 'auto':
        existing = db.scalars(select(Template).where(Template.scenario == data.scenario, Template.department_id == data.department_id, Template.difficulty == data.difficulty, Template.message_type == data.message_type, Template.experience_version >= 3)).all()
        counts = Counter(t.variant_key for t in existing)
        variant = min(VARIANTS, key=lambda key: counts[key])
    return variant, design_for(data.scenario, variant, data.difficulty, data.message_type)


async def generate_template(db, data):
    dep = db.get(Department, data.department_id)
    if not dep:
        raise HTTPException(404, 'Área no encontrada.')
    history = db.scalars(select(Result).join(Participant).where(Participant.department_id == dep.id)).all()
    results = [row for row in history if exercise_template(row).message_type == 'phishing']
    clicked = sum(bool(r.clicked_at) for r in results)
    reported = sum(bool(r.reported_at) for r in results)
    click_rate = round(100 * clicked / len(results), 1) if results else 0
    profile = LEVELS[data.difficulty]
    variant, design = resolve_design(db, data)
    context = {'area': dep.name, 'tipo_mensaje': data.message_type, 'dificultad_solicitada': data.difficulty, 'criterio_dificultad': profile['description'], 'resultados': len(results), 'tasa_clic': click_rate, 'reportes': reported, 'apoyo_adicional': click_rate > 25}
    context.update(escenario=design['label'], situacion=design['topic'], variante=variant, accion_evaluada=design['action_label'])
    prompt = ('Genera JSON con subject y body para una simulación educativa autorizada. '
              'Texto plano en español, máximo 150 palabras. No solicites contraseñas, códigos, datos financieros ni información personal. '
              'No agregues HTML ni URLs. Usa una organización ficticia y {{nombre}}. No anuncies la simulación ni incluyas consejos de detección en el mensaje: la explicación se muestra después de la decisión. '
              'Si tipo_mensaje es legitimate, redacta un aviso de consulta directa sin solicitar acceso. Si es phishing, usa una solicitud laboral plausible de revisión en el portal. '
              'Respeta el criterio de dificultad indicado. Los niveles describen el diseño del ejercicio, no una dificultad empíricamente validada. '
              'Adapta el contexto a estos datos agregados, nunca a datos personales: ' + json.dumps(context, ensure_ascii=False))
    source = data.provider
    if source == 'local':
        subject, body, signature = scenario_content(dep.name, data.difficulty, data.message_type, design, click_rate)
        source = 'local-rules'
    else:
        signature = f'Coordinación de {dep.name}'
        try:
            if source == 'langflow':
                import httpx
                cfg = settings()
                if not cfg.langflow_flow_id or not cfg.langflow_api_key:
                    raise HTTPException(409, 'Configura LANGFLOW_FLOW_ID y LANGFLOW_API_KEY para utilizar LangFlow.')
                async with httpx.AsyncClient(timeout=90) as client:
                    response = await client.post(f'{cfg.langflow_url.rstrip("/")}/api/v1/run/{cfg.langflow_flow_id}', headers={'x-api-key': cfg.langflow_api_key}, json={'input_value': prompt, 'input_type': 'chat', 'output_type': 'chat'})
                    response.raise_for_status()
                    raw = response.json()['outputs'][0]['outputs'][0]['results']['message']['text']
            else:
                from langchain_core.prompts import ChatPromptTemplate
                from langchain_openai import ChatOpenAI
                cfg = settings()
                if not cfg.llm_api_key:
                    raise HTTPException(409, 'Configura LLM_API_KEY para utilizar un modelo externo.')
                chain = ChatPromptTemplate.from_messages([('system', 'Responde únicamente JSON válido con subject y body.'), ('human', '{prompt}')]) | ChatOpenAI(api_key=cfg.llm_api_key, base_url=cfg.llm_base_url, model=cfg.llm_model, temperature=0.3)
                raw = (await chain.ainvoke({'prompt': prompt})).content
            parsed = json.loads(str(raw).strip().removeprefix('```json').removesuffix('```').strip())
            subject, body = str(parsed['subject']), str(parsed['body'])
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(502, 'El proveedor no devolvió una plantilla válida. Revisa su configuración.')
    validate_content(subject, body)
    title = 'Control legítimo' if data.message_type == 'legitimate' else profile['label']
    return Template(name=f'{dep.name} · {design["label"]} · {variant.upper()} · {title}'[:150], subject=subject, body=body, signature=signature, sender_name=f'{design["brand"]} · Coordinación', difficulty=data.difficulty, message_type=data.message_type, experience_version=3, scenario=data.scenario, variant_key=variant, design=design, department_id=dep.id, source=source), context


def run_campaign(db, campaign_id, request=None, user=None):
    # Row lock serializes dispatch requests in PostgreSQL.
    campaign = db.scalar(select(Campaign).where(Campaign.id == campaign_id).with_for_update(of=Campaign))
    if not campaign:
        raise HTTPException(404, 'Campaña no encontrada.')
    if campaign.status in ('completed', 'cancelled'):
        raise HTTPException(409, 'Esta campaña ya está cerrada.')
    if not campaign.authorized:
        raise HTTPException(409, 'Se requiere autorización explícita para la campaña.')
    recipients = db.scalars(select(Participant).where(Participant.active.is_(True), *([Participant.department_id == campaign.department_id] if campaign.department_id else []))).all()
    recipients = [p for p in recipients if authorized_recipient(p)]
    if not recipients:
        raise HTTPException(409, 'No hay participantes activos con consentimiento y dominio permitido.')
    existing = set(db.scalars(select(Result.participant_id).where(Result.campaign_id == campaign.id)).all())
    pool_ids = campaign.template_ids or [campaign.template_id]
    pool = db.scalars(select(Template).where(Template.id.in_(pool_ids))).all()
    if len(pool) != len(set(pool_ids)):
        raise HTTPException(409, 'Una plantilla de la composición ya no está disponible.')
    for template in pool:
        validate_content(template.subject, template.body + ('\n\n' + template.signature if template.signature else ''))
    histories = defaultdict(dict)
    previous = db.scalars(select(Result).where(Result.participant_id.in_([p.id for p in recipients]), Result.sent_at.is_not(None))).all()
    for row in previous:
        key = fingerprint(exercise_template(row))
        histories[row.participant_id][key] = max(row.created_at, histories[row.participant_id].get(key, datetime.min))
    assigned = db.scalars(select(Result).where(Result.campaign_id == campaign.id)).all()
    usage = Counter((r.assigned_template_id or r.campaign.template_id) for r in assigned)
    kind_usage = Counter(exercise_template(r).message_type for r in assigned)
    kind_pool = Counter(t.message_type for t in pool)
    for person in sorted(recipients, key=lambda p: p.id):
        if person.id in existing:
            continue
        seen = histories[person.id]
        template = min(pool, key=lambda t: (fingerprint(t) in seen, kind_usage[t.message_type] / kind_pool[t.message_type], seen.get(fingerprint(t), datetime.min), usage[t.id], t.id))
        usage[template.id] += 1
        kind_usage[template.message_type] += 1
        token = secrets.token_urlsafe(32)
        result = Result(campaign_id=campaign.id, participant_id=person.id, token_hash=digest(token), assigned_template_id=template.id, repeated_experience=fingerprint(template) in seen)
        db.add(result)
        db.flush()
        base = settings().app_url.rstrip('/')
        subject = template.subject.replace('{{nombre}}', person.name).replace('{{area}}', person.department.name)
        body = (template.body + ('\n\n' + template.signature if template.signature else '')).replace('{{nombre}}', person.name).replace('{{area}}', person.department.name)
        link = f'{base}/learn/{token}'
        html_body = email_html(subject, body, link, template=template) if template.experience_version >= 2 else None
        body += f'\n\nRevisar solicitud: {link}\nReportar mensaje: {link}?report=1'
        if template.experience_version < 2:
            body += '\n\nSimulación autorizada. Nunca ingreses contraseñas ni códigos.'
        db.add(Outbox(result_id=result.id, recipient=person.email, subject=subject, body=body, html_body=html_body))
    campaign.status = 'active'
    audit(db, request, user, 'campaign.dispatch', 'campaigns', campaign.name)
    db.commit()
    return dispatch_outbox(db, campaign.id)


def dispatch_outbox(db, campaign_id=None):
    query = select(Outbox).join(Result).where(Outbox.status == 'pending')
    if campaign_id:
        query = query.where(Result.campaign_id == campaign_id)
    sent, failed = 0, 0
    attempted = []
    while True:
        item = db.scalar(query.where(Outbox.id.not_in(attempted)).with_for_update(of=Outbox, skip_locked=True).limit(1))
        if item is None:
            break
        attempted.append(item.id)
        result = db.get(Result, item.result_id)
        participant = db.scalar(select(Participant).where(Participant.id == result.participant_id).with_for_update(of=Participant))
        campaign = db.get(Campaign, result.campaign_id)
        if not authorized_recipient(participant) or participant.email != item.recipient or not campaign.authorized or campaign.status in ('completed', 'cancelled'):
            item.status = 'cancelled'
            item.error = 'La autorización, el consentimiento o el destinatario ya no son válidos.'
            audit(db, None, None, 'outbox.cancelled', 'campaigns', result.id)
            db.commit()
            continue
        item.attempts += 1
        try:
            if item.html_body:
                template = exercise_template(result)
                sender = template.sender_name or ('Servicio de cuentas' if template.difficulty == 1 else 'Coordinación del equipo')
                send_mail(item.recipient, item.subject, item.body, html_body=item.html_body, sender_name=sender)
            else:
                send_mail(item.recipient, item.subject, item.body)
            item.status, item.error = 'sent', None
            db.get(Result, item.result_id).sent_at = now()
            sent += 1
        except Exception as exc:
            # Never serialize credentials or raw remote error messages.
            item.error = type(exc).__name__ + ': No se pudo entregar al servicio SMTP.'
            failed += 1
        db.commit()
    return {'sent': sent, 'failed': failed, 'message': f'{sent} mensajes enviados al buzón de prueba; {failed} pendientes.'}


def available_result(db, token, lock=False):
    query = select(Result).where(Result.token_hash == digest(token))
    result = db.scalar(query.with_for_update(of=Result) if lock else query)
    if not result or result.created_at < now() - timedelta(days=90) or not result.sent_at:
        raise HTTPException(404, 'Enlace no disponible o expirado.')
    if not authorized_recipient(result.participant) or not result.campaign.authorized or result.campaign.status == 'cancelled':
        raise HTTPException(404, 'Enlace no disponible o expirado.')
    return result


def process_event(db, token, event):
    if event not in ('click', 'report', 'trust', 'submit', 'approve', 'acknowledge', 'reject'):
        raise HTTPException(422, 'Evento no admitido.')
    result = available_result(db, token, lock=True)
    template = exercise_template(result)
    modern = template.experience_version >= 2
    if event not in allowed_events(template) or (not modern and event not in ('click', 'report')):
        raise HTTPException(422, 'Este evento no corresponde a la experiencia seleccionada.')
    if modern and result.decision:
        return result
    field = {'click': 'clicked_at', 'report': 'reported_at', 'trust': 'trusted_at', 'submit': 'submitted_at', 'approve': 'approved_at', 'acknowledge': 'acknowledged_at', 'reject': 'declined_at'}[event]
    if getattr(result, field) is None:
        setattr(result, field, now())
        if modern and event != 'click':
            result.decision = event
        if event in ('submit', 'approve', 'acknowledge') and not result.clicked_at:
            result.clicked_at = now()
        audit(db, None, None, f'tracking.{event}', 'tracking', result.id)
        db.commit()
    return result
