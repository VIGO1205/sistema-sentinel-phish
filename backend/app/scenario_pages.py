"""Distinct participant experiences. All editable controls are unnamed and never serialize."""
from html import escape
from .learning import page, action, OUTCOME_LABELS
from .scenarios import design_for, DECISION_LABELS


def saved_design(template):
    return template.design or design_for(template.scenario or 'document', template.variant_key or 'a', template.difficulty, template.message_type)


def input_field(label, kind='text', required=True):
    return f'<label>{escape(label)}<input type="{kind}" autocomplete="off" {"required" if required else ""} maxlength="254"></label>'


def choice(label, choices):
    options = '<option value="">Seleccionar…</option>' + ''.join(f'<option>{escape(text)}</option>' for text in choices)
    return f'<label>{escape(label)}<select required>{options}</select></label>'


def event_form(base, event, controls, label, preview):
    if preview:
        return controls + action(base, event, 'Ver resultado: ' + label, True)
    return f'<form method="post" action="{escape(base, quote=True)}/{event}" autocomplete="off">{controls}<button>{escape(label)}</button></form>'


def render_scenario(template, base, step='landing', preview=False, report=False):
    design = saved_design(template)
    scenario = template.scenario
    suspicious = template.message_type == 'phishing'
    subject = escape(template.subject.replace('{{nombre}}', 'tu nombre').replace('{{area}}', 'tu área'))
    topic = escape(design['topic'])
    if report:
        return page(f'<div class="feedback"><p class="eyebrow">REVISIÓN DEL MENSAJE</p><h1>¿Quieres reportar esta solicitud?</h1><p>Confirma tu decisión sobre el mensaje recibido.</p><section class="panel"><h2>{subject}</h2>{action(base,"report","Confirmar reporte",preview)}</section></div>', preview, design=design)
    report_action = action(base, 'report', 'Reportar mensaje', preview, True)
    trust_action = action(base, 'trust', 'Lo considero confiable', preview, True)
    review_actions = f'<div class="actions">{report_action}{trust_action}</div>'
    if scenario == 'document':
        if suspicious and step == 'login':
            controls = input_field('Usuario o correo') + input_field('Contraseña', 'password')
            panel = '<h2>Accede al documento</h2><p>Confirma tu acceso para continuar con la revisión del equipo.</p>' + event_form(base, 'submit', controls, 'Continuar al documento', preview)
        elif suspicious:
            panel = f'<h2>Documento compartido</h2><div class="document"><i>DOC</i><div><strong>{topic}</strong><small>Versión de trabajo · Revisión del equipo</small></div></div><p>Hay un documento pendiente de revisión.</p>{action(base,"click","Abrir documento",preview)}'
        else:
            panel = f'<h2>{topic}</h2><p>Resumen de acuerdos: la revisión de actividades se realizará el viernes, por el canal habitual de coordinación. Los comentarios se recogerán durante la reunión del equipo.</p>{action(base,"acknowledge","Confirmar lectura",preview)}'
        content = f'<div class="layout"><div><p class="eyebrow">DOCUMENTOS DEL EQUIPO</p><h1>{subject}</h1><p>Consulta el material compartido y revisa la solicitud antes de continuar.</p><p class="fine">Coordinación del equipo</p></div><section class="panel">{panel}{review_actions}</section></div>'
    elif scenario == 'approval':
        context = ('La coordinación solicita incorporar este ajuste al plan de trabajo. La confirmación permitirá consolidar la revisión compartida del equipo.' if template.difficulty == 3 else 'La solicitud está pendiente de autorización. El responsable se confirmará después de aprobar.') if suspicious else 'Solicitud revisada en la reunión del equipo. La coordinación figura como responsable y puede contrastarse por el canal habitual.'
        content = f'<div class="work-sheet"><div class="scenario-nav"><strong>Solicitudes</strong><span>Equipo</span><span>Seguimiento</span></div><p class="eyebrow">PENDIENTE DE DECISIÓN · SOL-{design["variant_key"].upper()}104</p><h1>{topic}</h1><section class="panel"><h2>Revisión de la solicitud</h2><p>{context}</p><dl class="request-meta"><div><dt>Concepto</dt><dd>{topic}</dd></div><div><dt>Alcance</dt><dd>Organización del equipo</dd></div><div><dt>Responsable</dt><dd>{"Por confirmar" if suspicious else "Coordinación del área"}</dd></div><div><dt>Referencia</dt><dd>{"Solicitud recibida por correo" if suspicious else "Acuerdos de la reunión habitual"}</dd></div></dl><div class="actions">{action(base,"approve","Aprobar solicitud",preview)}{action(base,"reject","Rechazar solicitud",preview,True)}</div>{review_actions}</section></div>'
    elif scenario == 'account':
        if suspicious:
            controls = input_field('Usuario o correo') + input_field('Contraseña actual', 'password')
            panel = '<h2>Confirma la actualización</h2><p>Completa el acceso para aplicar la revisión de tu espacio.</p>' + event_form(base, 'submit', controls, 'Confirmar actualización', preview)
        else:
            controls = choice('Preferencia de notificaciones', ['Resumen semanal', 'Avisos de coordinación'])
            panel = '<h2>Revisión de preferencias</h2><p>La revisión se limita al formato de las notificaciones del espacio.</p>' + event_form(base, 'acknowledge', controls, 'Confirmar revisión', preview)
        content = f'<div class="account-layout"><aside class="account-rail"><strong>Mi espacio</strong><span>Información de cuenta</span><br><span>Preferencias</span><br><span>Notificaciones</span></aside><div><p class="eyebrow">CONFIGURACIÓN DEL ESPACIO</p><h1>{topic}</h1><section class="panel">{panel}{review_actions}</section></div></div>'
    elif scenario == 'survey':
        controls = '<p class="survey-number">01 · ORGANIZACIÓN</p>' + choice('¿Qué formato de coordinación prefieres?', ['Reunión breve', 'Resumen escrito', 'Panel de actividades'])
        if suspicious:
            controls += '<p class="survey-number">02 · IDENTIFICACIÓN</p>' + input_field('Correo de contacto') + input_field('Identificador personal')
        else:
            controls += '<p class="survey-number">02 · PLANIFICACIÓN</p>' + choice('¿Cuándo prefieres revisar las actividades?', ['Al inicio de la jornada', 'Al cierre de la jornada'])
        content = f'<div class="survey-sheet"><p class="eyebrow">CONSULTA DEL EQUIPO</p><h1>{topic}</h1><p>Comparte tu preferencia para preparar la planificación del equipo.</p><div class="survey-progress"><i></i><i></i></div><section class="panel">{event_form(base,"submit",controls,"Enviar encuesta",preview)}{review_actions}</section></div>'
    else:
        text = ('A partir de la próxima revisión, proponemos centralizar las confirmaciones del equipo en este espacio. Registra tu conformidad para incorporar el procedimiento al material de coordinación.' if template.difficulty == 3 else 'A partir de hoy, las confirmaciones del equipo se realizarán exclusivamente desde este portal. Acepta el cambio antes de continuar con tu actividad.') if suspicious else 'La próxima revisión del equipo mantiene el horario y el canal habitual. Este aviso resume los acuerdos ya publicados por la coordinación. Puedes contrastarlos por ese mismo canal.'
        label = 'Aceptar cambio' if suspicious else 'Confirmar lectura'
        content = f'<div class="work-sheet"><span class="notice-tag">BOLETÍN DEL EQUIPO</span><h1>{topic}</h1><section class="panel"><p class="eyebrow">COORDINACIÓN · AVISO INTERNO</p><h2>{subject}</h2><p class="notice-copy">{text}</p><div class="scenario-note">{ "El cambio se confirma al aceptar este aviso." if suspicious else "Este aviso no modifica accesos ni solicita datos personales."}</div><div class="actions">{action(base,"acknowledge",label,preview)}</div>{review_actions}</section></div>'
    return page(content, preview, design=design)


def scenario_feedback(template, decision, preview=False):
    design = saved_design(template)
    phishing = template.message_type == 'phishing'
    declined = decision in ('report', 'reject')
    correct = declined if phishing else not declined
    outcome = 'correct' if correct else 'missed' if phishing else 'false_positive'
    title = 'Identificaste la solicitud sospechosa' if correct and phishing else 'Reconociste el mensaje legítimo' if correct else 'Esta solicitud era una simulación de phishing' if phishing else 'Este mensaje era un control legítimo'
    explanation = {'report': 'Reportaste el mensaje', 'trust': 'Consideraste confiable la solicitud', 'submit': 'Intentaste enviar el formulario', 'approve': 'Aprobaste la solicitud', 'acknowledge': 'Confirmaste el aviso', 'reject': 'Rechazaste la solicitud'}.get(decision, 'Registraste tu decisión') + '.'
    if not phishing and declined:
        explanation += ' En este ejercicio, la solicitud tenía un contexto válido y verificable; se registra como falsa alarma.'
    if decision == 'submit':
        explanation += ' No se han enviado ni guardado los valores de los campos.'
    clues = ''.join(f'<li>{escape(text)}</li>' for text in design['clues'])
    return page(f'<div class="feedback"><p class="eyebrow">RESULTADO DE LA PRÁCTICA · {escape(design["label"])} · NIVEL {template.difficulty}</p><span class="outcome {"" if correct else "review"}">{OUTCOME_LABELS[outcome]}</span><h1>{title}</h1><p>{explanation}</p><section class="panel"><h2>Qué observar la próxima vez</h2><ul>{clues}</ul><p class="fine">Marca ficticia · Variante {template.variant_key.upper()} · Diseño {design["catalog_version"]}. Solo se registran eventos. La primera decisión se conserva al volver a abrir el enlace.</p></section><p>Puedes cerrar esta página y continuar con tu actividad.</p></div>', preview, True, design)


def scenario_email(template, subject, body, base):
    design = saved_design(template)
    color = design['accent']
    brand = escape(design['brand'])
    return f'<html lang="es"><body style="margin:0;background:#f3f5f6;font:15px Arial,sans-serif;color:#263a37"><div style="max-width:620px;margin:28px auto;background:white;border:1px solid #dce4e1;border-radius:10px;overflow:hidden"><div style="background:{color};color:white;padding:24px 30px"><strong style="font-size:23px">{brand}</strong><span style="display:block;margin-top:7px;font-size:10px;letter-spacing:1px">{escape(design["label"]).upper()}</span></div><div style="padding:30px"><h1 style="font-size:23px;line-height:1.5">{escape(subject)}</h1><p style="line-height:1.9">{escape(body).replace(chr(10),"<br>")}</p><p style="margin:28px 0"><a href="{escape(base,quote=True)}" style="display:inline-block;background:{color};color:white;border-radius:6px;padding:14px 23px;text-decoration:none">{escape(design["cta"])}</a></p><hr style="border:0;border-top:1px solid #e2e8e5"><p style="font-size:11px;color:#728479">¿No reconoces la solicitud? <a href="{escape(base,quote=True)}?report=1" style="color:{color}">Reportar mensaje</a></p></div></div></body></html>'
