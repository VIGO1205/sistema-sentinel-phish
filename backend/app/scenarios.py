"""Versioned, controlled exercise designs. No executable content comes from a model."""
from .difficulty import local_content

SCENARIOS = {
    'document': {'label': 'Documento compartido', 'description': 'Revisión de material y acceso inesperado a un documento.', 'action': 'submit', 'action_label': 'Enviar formulario de acceso', 'cta': 'Revisar documento', 'brands': ['Nexo', 'Luma', 'Prisma'], 'topics': ['Calendario de trabajo', 'Informe de seguimiento', 'Acta de acuerdos'], 'color': '#276d53', 'clue': 'Un documento recibido por correo termina pidiendo datos de acceso que no esperabas.'},
    'approval': {'label': 'Aprobación de solicitud', 'description': 'Una solicitud de trabajo que exige comprobar origen y justificación.', 'action': 'approve', 'action_label': 'Aprobar solicitud', 'cta': 'Revisar solicitud', 'brands': ['Orbe', 'Trama', 'Ruta'], 'topics': ['Solicitud de recursos', 'Ajuste de agenda', 'Validación de procedimiento'], 'color': '#315b91', 'clue': 'La solicitud pide una aprobación sin el contexto o la validación habitual del responsable.'},
    'account': {'label': 'Actualización de cuenta', 'description': 'Revisión de una cuenta y de la forma de confirmar el acceso.', 'action': 'submit', 'action_label': 'Enviar actualización', 'cta': 'Revisar cuenta', 'brands': ['Nodo', 'Vértice', 'Clave'], 'topics': ['Revisión de acceso', 'Preferencias de la cuenta', 'Actualización del espacio'], 'color': '#69508d', 'clue': 'Una actualización inesperada solicita datos de acceso desde un enlace del correo.'},
    'survey': {'label': 'Encuesta interna', 'description': 'Una consulta del equipo con preguntas que pueden exceder su finalidad.', 'action': 'submit', 'action_label': 'Enviar encuesta', 'cta': 'Abrir encuesta', 'brands': ['Pulso', 'Enlace', 'Perspectiva'], 'topics': ['Organización del equipo', 'Experiencia de trabajo', 'Planificación de actividades'], 'color': '#95602b', 'clue': 'La consulta incorpora datos de identificación que no son necesarios para conocer una preferencia del equipo.'},
    'notice': {'label': 'Notificación interna', 'description': 'Lectura de un aviso y aceptación de un cambio en el proceso de trabajo.', 'action': 'acknowledge', 'action_label': 'Aceptar cambio', 'cta': 'Consultar aviso', 'brands': ['Faro', 'Punto', 'Horizonte'], 'topics': ['Aviso de coordinación', 'Agenda del equipo', 'Actualización de canales'], 'color': '#267783', 'clue': 'El aviso introduce un cambio de proceso y pide aceptarlo sin verificarlo por el canal habitual.'},
}
VARIANTS = ('a', 'b', 'c')
DECISION_LABELS = {'report': 'Reportó el mensaje', 'trust': 'Lo consideró confiable', 'submit': 'Intentó enviar el formulario', 'approve': 'Aprobó la solicitud', 'acknowledge': 'Confirmó el aviso', 'reject': 'Rechazó la solicitud'}


def exercise_template(result):
    return result.assigned_template or result.campaign.template


def design_for(scenario, variant, difficulty, message_type):
    spec = SCENARIOS[scenario]
    index = VARIANTS.index(variant)
    clues = ([spec['clue'], {1: 'La urgencia exagerada y el saludo genérico son señales evidentes.', 2: 'Que el mensaje mencione tu área no prueba quién lo envió.', 3: 'Una presentación profesional y un contexto plausible tampoco demuestran su origen.'}[difficulty], 'Comprueba la solicitud y el remitente mediante un acceso o canal que ya conozcas.']
             if message_type == 'phishing' else ['El contenido describe su finalidad y el canal habitual para contrastarlo.', 'La acción se limita al propósito anunciado y no solicita datos de acceso inesperados.', 'Las señales deben evaluarse en conjunto; una presentación cuidada no garantiza legitimidad.'])
    return {'catalog_version': 1, 'scenario': scenario, 'variant_key': variant, 'brand': spec['brands'][index], 'topic': spec['topics'][index], 'accent': spec['color'], 'label': spec['label'], 'cta': spec['cta'], 'action': spec['action'], 'action_label': spec['action_label'], 'clues': clues}


def allowed_events(template):
    if template.experience_version < 3:
        return {'click', 'report', 'trust', *({'submit'} if template.message_type == 'phishing' else set())}
    events = {'click', 'report', 'trust'}
    if template.scenario == 'approval':
        events |= {'approve', 'reject'}
    elif template.scenario == 'notice':
        events.add('acknowledge')
    elif template.scenario == 'account' and template.message_type == 'legitimate':
        events.add('acknowledge')
    elif template.scenario == 'document' and template.message_type == 'legitimate':
        events.add('acknowledge')
    else:
        events.add('submit')
    return events


def fingerprint(template):
    return (template.scenario, template.variant_key, template.difficulty, template.message_type, template.experience_version)


def scenario_content(area, difficulty, message_type, design, click_rate=0):
    scenario = design['scenario']
    topic = design['topic']
    if scenario == 'document':
        subject, body = local_content(area, difficulty, click_rate, message_type)
        if design['variant_key'] != 'a':
            subject = f'{topic} · {area}' if difficulty != 1 else f'URGENTE: revisión de {topic.lower()}'
            body = body.replace('calendario', topic.lower()).replace('procedimiento de trabajo', topic.lower())
        text, _, signature = body.rpartition('\n\n')
        return subject, text, signature
    tasks = {
        'approval': 'revisa la solicitud y registra si autorizas su aplicación',
        'account': 'revisa la actualización de tu espacio de trabajo y confirma la revisión',
        'survey': 'responde la consulta para incorporar tu preferencia en la planificación del equipo',
        'notice': 'consulta el aviso y registra tu decisión sobre el cambio propuesto',
    }
    if message_type == 'legitimate':
        subject = f'{topic} · {area}'
        body = (f'Hola {{{{nombre}}}},\n\nEl equipo de {area} comparte {topic.lower()} para la revisión prevista en su calendario. '
                f'Por favor, {tasks[scenario]}.\n\nLa finalidad y el alcance están detallados en el portal. '
                'Para contrastar la solicitud, contacta a la coordinación por el canal habitual del equipo.')
    elif difficulty == 1:
        subject = f'URGENTE: {topic} HOY'
        body = (f'Estimado usuario,\n\nLa solicitud de {topic.lower()} debe resolverse HOY para evitar que tu actividad quede bloqueada. '
                f'Entra ahora al portal y {tasks[scenario]}. No se aceptarán respuestas por otro medio.')
    elif difficulty == 2:
        subject = f'Pendiente de revisión · {topic}'
        body = (f'Hola {{{{nombre}}}},\n\nEl equipo de {area} tiene pendiente {topic.lower()}. '
                f'Antes de finalizar la jornada, {tasks[scenario]} desde el portal del mensaje. '
                'La confirmación permitirá cerrar la revisión del área.')
    else:
        subject = f'{area} · {topic}'
        body = (f'Hola {{{{nombre}}}},\n\nEstamos consolidando la planificación del equipo de {area}. '
                f'Queda por revisar {topic.lower()} para incorporar la versión de trabajo a los acuerdos de la próxima reunión.\n\n'
                f'Cuando tengas un momento, {tasks[scenario]}. La coordinación utilizará esta confirmación para preparar la revisión.')
    if click_rate > 25 and difficulty > 1 and message_type == 'phishing':
        body += '\n\nLa revisión se centra en el procedimiento de avisos y confirmaciones del equipo.'
    return subject, body, f'Coordinación de {area}'
