"""Participant pages. Inputs have no names, so native form submission sends no values."""
from html import escape
from .difficulty import LEVELS


STYLE = '''*{box-sizing:border-box}body{margin:0;background:#f3f6f4;color:#233b32;font:15px system-ui,sans-serif}header{border-bottom:1px solid #dce5df;background:white;padding:22px max(24px,calc((100% - 1040px)/2));display:flex;align-items:center;gap:12px}.mark{display:grid;place-items:center;background:#235f4a;color:#fff;border-radius:10px;width:38px;height:38px;font-size:24px;font-weight:700}header strong{font-size:19px;letter-spacing:-.5px}header small{display:block;font-size:10px;letter-spacing:1.4px;color:#6c8175;margin-top:3px}main{max-width:1040px;margin:56px auto;padding:0 24px}.layout{display:grid;grid-template-columns:1fr 1.1fr;gap:72px;align-items:start}.eyebrow{font-size:11px;letter-spacing:1.5px;color:#657c6d;font-weight:600}h1{font-size:34px;letter-spacing:-1px;line-height:1.2;margin:15px 0 18px}p{line-height:1.8;color:#617568}section.panel{background:white;border:1px solid #dbe4dc;border-radius:12px;padding:32px;box-shadow:0 12px 40px #163a2410}h2{font-size:20px;margin:0 0 18px}.document{display:flex;gap:15px;align-items:center;padding:20px 0;margin-bottom:22px;border-bottom:1px solid #e4ebe5}.document i{font-style:normal;background:#edf3ef;color:#2b7058;padding:13px;border-radius:8px;font-weight:600}.document strong{display:block;font-size:14px}.document small{display:block;margin-top:5px;color:#6a7e70;font-size:12px}button,a.primary{display:inline-flex;justify-content:center;align-items:center;min-height:45px;padding:12px 20px;border-radius:7px;border:0;background:#276d53;color:white;font:600 13px system-ui;cursor:pointer;text-decoration:none;width:100%}button:hover,a.primary:hover{background:#1d5540}button.secondary{background:#edf3ef;color:#365b49}.actions{display:flex;gap:12px;align-items:center;margin-top:20px}.actions form{flex:1}.actions button{background:transparent;color:#5d7566;border:1px solid #d5e0d7;font-size:12px}label{display:block;margin:18px 0;font-size:12px;color:#48624f}input{display:block;width:100%;padding:13px;margin-top:8px;border:1px solid #cedbd1;border-radius:7px;font:14px system-ui;color:#243f30;background:#fff}input:focus{outline:2px solid #6fac8f;outline-offset:2px}button:focus-visible,a:focus-visible{outline:3px solid #6fac8f;outline-offset:3px}.fine{font-size:12px;color:#7a8d7e}.preview{background:#fff2cf;color:#745a16;text-align:center;padding:12px;font-size:12px}.feedback{max-width:720px}.feedback .panel{margin-top:25px}.outcome{display:inline-block;background:#e4f1e8;color:#296347;border-radius:20px;padding:7px 12px;font-size:12px;font-weight:600}.outcome.review{background:#f8ecdf;color:#895c2f}li{margin:14px 0;color:#526a59;line-height:1.8}footer{max-width:1040px;margin:45px auto 25px;padding:0 24px;font-size:11px;color:#829486}.checklist{white-space:pre-line;line-height:1.9;color:#54705e}.panel>p:first-of-type{margin-top:0}@media(max-width:720px){main{margin-top:32px}.layout{grid-template-columns:1fr;gap:25px}h1{font-size:28px}section.panel{padding:24px}.actions{flex-direction:column}.actions form{width:100%}}'''


def page(content, preview=False, feedback=False, design=None):
    banner = '<div class="preview">VISTA PREVIA DEL ADMINISTRADOR · Marca ficticia · No se registran interacciones</div>' if preview else ''
    brand = 'sentinel.' if feedback else escape(design['brand']) if design else 'nexo'
    subtitle = 'APRENDIZAJE EN CIBERSEGURIDAD' if feedback else escape(design['label']).upper() if design else 'ESPACIO DE EQUIPOS'
    accent = design['accent'] if design and not feedback else '#276d53'
    extra = f':root{{--scenario-accent:{accent}}}.mark,button,a.primary{{background:var(--scenario-accent)}}.actions form:first-child button:not(.secondary){{background:var(--scenario-accent);color:white;border-color:var(--scenario-accent)}}a.primary.secondary{{background:#edf3ef;color:#365b49}}button:disabled{{cursor:default;opacity:.65}}select,textarea{{display:block;width:100%;padding:13px;margin-top:8px;border:1px solid #cedbd1;border-radius:7px;font:14px system-ui;background:white;color:#243f30}}.scenario-nav{{display:flex;gap:25px;border-bottom:1px solid #dce5df;padding:0 0 20px;font-size:12px;color:#6d7f74}}.scenario-nav strong{{color:var(--scenario-accent)}}.work-sheet{{max-width:850px;margin:auto}}.request-meta{{display:grid;grid-template-columns:1fr 1fr;gap:22px;margin:24px 0;padding:22px 0;border-block:1px solid #e3eae4}}.request-meta dt{{font-size:11px;color:#7b8b80}}.request-meta dd{{margin:8px 0 0;font-size:14px}}.scenario-note{{background:#f4f6f5;padding:16px;border-left:3px solid var(--scenario-accent);font-size:13px}}.survey-sheet{{max-width:650px;margin:auto}}.survey-progress{{display:flex;gap:5px;margin:24px 0}}.survey-progress i{{height:4px;background:var(--scenario-accent);flex:1}}.account-layout{{display:grid;grid-template-columns:200px minmax(0,1fr);gap:45px}}.account-rail{{font-size:13px;color:#6b7e72;line-height:3}}.account-rail strong{{display:block;color:var(--scenario-accent)}}.notice-tag{{display:inline-block;padding:7px 10px;background:#eaf1ee;color:var(--scenario-accent);font-size:10px;letter-spacing:1px}}.notice-copy{{font-size:16px;line-height:1.9}}.survey-number{{color:var(--scenario-accent);font-size:11px;letter-spacing:1px}}@media(max-width:720px){{.account-layout{{grid-template-columns:1fr;gap:22px}}.account-rail{{display:none}}.request-meta{{gap:20px}}}}'
    footer = 'Evaluación educativa · Solo se registran eventos, nunca los valores del formulario.' if feedback else f'{brand} · Espacio de trabajo del equipo'
    return f'<!doctype html><html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{brand} · {"Resultado de la práctica" if feedback else subtitle.title()}</title><style>{STYLE}{extra}</style></head><body>{banner}<header><span class="mark">{brand[0].upper()}</span><div><strong>{brand}</strong><small>{subtitle}</small></div></header><main>{content}</main><footer>{footer}</footer></body></html>'


def action(base, event, label, preview=False, secondary=False):
    if preview and base == '#':
        return f'<button type="button" class="{"secondary" if secondary else ""}" disabled>{escape(label)}</button>'
    if preview:
        return f'<a class="primary {"secondary" if secondary else ""}" href="{escape(base, quote=True)}?step={"login" if event == "click" else "feedback"}&amp;decision={event}">{escape(label)}</a>'
    return f'<form method="post" action="{escape(base, quote=True)}/{event}"><button class="{"secondary" if secondary else ""}">{escape(label)}</button></form>'


def participant_page(template, base, step='landing', preview=False, report=False):
    if template.experience_version >= 3:
        from .scenario_pages import render_scenario
        return render_scenario(template, base, step, preview, report)
    subject = escape(template.subject.replace('{{area}}', 'tu área').replace('{{nombre}}', 'tu nombre'))
    if report:
        return page(f'<div class="feedback"><p class="eyebrow">REVISIÓN DEL MENSAJE</p><h1>¿Quieres reportar esta solicitud?</h1><p>Confirma tu decisión sobre el mensaje recibido.</p><section class="panel"><h2>{subject}</h2>{action(base, "report", "Confirmar reporte", preview)}</section></div>', preview)
    reports = action(base, 'report', 'Reportar mensaje', preview, True)
    trusted = action(base, 'trust', 'Lo considero confiable', preview, True)
    if step == 'login' and template.message_type == 'phishing':
        # No name attributes and no scripts: FormData is empty even with JavaScript disabled.
        form = f'<form method="post" action="{escape(base, quote=True)}/submit" autocomplete="off"><label>Usuario o correo<input type="text" autocomplete="off" required maxlength="254" spellcheck="false"></label><label>Contraseña<input type="password" autocomplete="off" required maxlength="256"></label><button>Continuar al documento</button></form>'
        if preview:
            form = '<p class="fine">Vista previa del formulario. Los campos no se envían.</p><label>Usuario o correo<input type="text" autocomplete="off"></label><label>Contraseña<input type="password" autocomplete="off"></label>' + action(base, 'submit', 'Ver resultado de un intento de envío', True)
        panel = '<h2>Accede al documento</h2><p>Confirma tu acceso para continuar con la revisión del equipo.</p>' + form
    elif template.message_type == 'legitimate':
        panel = '<h2>Resumen de acuerdos</h2><p>El equipo revisará el calendario el viernes durante el horario habitual. Los comentarios se compartirán en el canal de coordinación.</p><p>No se requiere iniciar sesión para consultar este resumen.</p>' + action(base, 'trust', 'Lo considero confiable', preview)
        trusted = ''
    else:
        panel = f'<h2>Documento compartido</h2><div class="document"><i>DOC</i><div><strong>Calendario y acuerdos del equipo</strong><small>Versión de trabajo · Consulta de documentos</small></div></div><p>Hay una solicitud de revisión pendiente para tu equipo.</p>{action(base, "click", "Abrir documento", preview)}'
    return page(f'<div class="layout"><div><p class="eyebrow">DOCUMENTOS DEL EQUIPO</p><h1>{subject}</h1><p>Consulta el material compartido y revisa la solicitud antes de continuar.</p><p class="fine">Coordinación del equipo</p></div><section class="panel">{panel}<div class="actions">{reports}{trusted}</div></section></div>', preview)


def outcome_key(result):
    from .scenarios import exercise_template
    template = exercise_template(result)
    if not result.decision:
        return 'legacy' if template.experience_version < 2 else 'pending'
    phishing = template.message_type == 'phishing'
    if result.decision in ('report', 'reject'):
        return 'correct' if phishing else 'false_positive'
    return 'missed' if phishing else 'correct'


OUTCOME_LABELS = {'correct': 'Identificación correcta', 'missed': 'Phishing no identificado', 'false_positive': 'Falsa alarma', 'pending': 'Sin decisión', 'legacy': 'Histórico sin clasificación'}


def feedback_page(template, decision, preview=False):
    if template.experience_version >= 3:
        from .scenario_pages import scenario_feedback
        return scenario_feedback(template, decision, preview)
    phishing = template.message_type == 'phishing'
    correct = (phishing and decision == 'report') or (not phishing and decision == 'trust')
    outcome = 'correct' if correct else 'missed' if phishing else 'false_positive'
    title = 'Identificaste la solicitud sospechosa' if correct and phishing else 'Reconociste el mensaje legítimo' if correct else 'Esta solicitud era una simulación de phishing' if phishing else 'Este mensaje era un control legítimo'
    explanation = 'Reportaste el mensaje antes de darlo por confiable.' if correct and phishing else 'El resumen se consultaba directamente y no requería introducir datos de acceso.' if correct else 'Intentaste enviar el formulario de acceso.' if decision == 'submit' else 'Marcaste como confiable una solicitud de acceso inesperada.' if phishing else 'Reportaste un mensaje que no solicitaba iniciar sesión ni entregar datos. Esta decisión se registra como falsa alarma.'
    cues = {
        1: ['La amenaza de suspensión inmediata presiona para actuar sin comprobar.', 'El saludo genérico no confirma que la solicitud corresponda a tu cuenta.', 'Un acceso no debería confirmarse desde una solicitud inesperada.'],
        2: ['El mensaje relaciona un documento con una confirmación de acceso inesperada.', 'Que mencione tu área no demuestra quién lo envió.', 'Verifica el procedimiento y el remitente por un canal que ya conozcas.'],
        3: ['El contexto de una reunión hace plausible la solicitud, pero no prueba su origen.', 'El portal pidió datos de acceso para revisar un documento recibido por correo.', 'Antes de iniciar sesión, entra desde tu acceso habitual o consulta al responsable por otro canal.'],
    }[template.difficulty] if phishing else ['La información estaba disponible sin un formulario de acceso.', 'El mensaje permitía comprobar la solicitud por el canal habitual del equipo.', 'Estas señales se interpretan en conjunto: ninguna, por sí sola, garantiza que un mensaje sea legítimo.']
    points = ''.join(f'<li>{escape(cue)}</li>' for cue in cues)
    return page(f'<div class="feedback"><p class="eyebrow">RESULTADO DE LA PRÁCTICA · NIVEL {template.difficulty}</p><span class="outcome {"" if correct else "review"}">{OUTCOME_LABELS[outcome]}</span><h1>{title}</h1><p>{explanation}</p><section class="panel"><h2>Qué observar la próxima vez</h2><ul>{points}</ul><p class="fine">Esta actividad utiliza una marca ficticia. No se han enviado ni guardado los valores escritos en el formulario. La primera decisión queda registrada; volver a abrir el enlace no cambia el resultado.</p></section><p>Puedes cerrar esta página y continuar con tu actividad.</p></div>', preview, True)


def email_html(subject, body, base, template=None):
    if template and template.experience_version >= 3:
        from .scenario_pages import scenario_email
        return scenario_email(template, subject, body, base)
    text = escape(body).replace('\n', '<br>')
    return f'<html lang="es"><body style="margin:0;background:#f3f6f4;font:15px Arial,sans-serif;color:#253e32"><div style="max-width:600px;margin:30px auto;background:white;border:1px solid #dde5df;border-radius:10px;padding:32px"><p style="font-size:22px;font-weight:bold;color:#276d53">nexo <span style="font-size:11px;font-weight:normal;color:#6a7d70">DOCUMENTOS DEL EQUIPO</span></p><h1 style="font-size:23px;line-height:1.4">{escape(subject)}</h1><p style="line-height:1.9">{text}</p><p style="margin:28px 0"><a href="{escape(base, quote=True)}" style="display:inline-block;background:#276d53;color:white;padding:14px 24px;border-radius:6px;text-decoration:none">Revisar solicitud</a></p><hr style="border:0;border-top:1px solid #e3eae4"><p style="font-size:11px;color:#7a8b7e">¿No reconoces esta solicitud? <a href="{escape(base, quote=True)}?report=1" style="color:#52765e">Reportar mensaje</a></p></div></body></html>'
