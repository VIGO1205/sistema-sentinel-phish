"""Exercise design criteria. Levels are not empirically calibrated scores."""
LEVELS = {
    1: {'label': 'Inicial', 'title': 'Solicitud urgente', 'description': 'Señales evidentes: urgencia excesiva, saludo genérico y petición inesperada.'},
    2: {'label': 'Intermedio', 'title': 'Documento pendiente', 'description': 'Mensaje contextualizado; hay que contrastar la solicitud y el acceso que pide.'},
    3: {'label': 'Avanzado', 'title': 'Coordinación del equipo', 'description': 'Contexto laboral coherente, tono profesional y señales sutiles que exigen verificar por otro canal.'},
}


def local_content(area, difficulty, click_rate=0, message_type='phishing'):
    greeting = 'Hola {{nombre}},\n\n'
    context = 'La revisión se centra en el procedimiento de acceso a los avisos del equipo. ' if click_rate > 25 else ''
    if message_type == 'legitimate':
        return (f'Resumen de acuerdos · {area}', greeting +
                f'Compartimos el resumen de la reunión del equipo de {area}. '
                'La próxima revisión del calendario será el viernes durante el horario habitual.\n\n'
                'La información puede consultarse directamente, sin iniciar sesión ni proporcionar datos. '
                'Si tienes dudas, contacta a la coordinación por el canal habitual.\n\n'
                f'Coordinación de {area}')
    if difficulty == 1:
        return ('URGENTE: confirma tu acceso HOY',
                'Estimado usuario,\n\nTu acceso quedará suspendido HOY si no confirmas la solicitud pendiente. '
                'La revisión debe realizarse de inmediato desde el botón de este mensaje. '
                'No respondas al correo: solo se aceptará la confirmación en el portal.\n\nServicio de cuentas')
    if difficulty == 2:
        return (f'Documento pendiente de revisión · {area}', greeting +
                f'El equipo de {area} ha compartido una actualización del procedimiento de trabajo. ' + context +
                'Necesitamos tu revisión antes de finalizar la jornada.\n\n'
                'Abre el documento y continúa desde el portal para dejar registrada tu conformidad. '
                'El acceso al documento se confirmará en la siguiente pantalla.\n\n'
                f'Mesa de atención · {area}')
    return (f'Coordinación de {area} · revisión previa a la reunión', greeting +
            f'Estamos cerrando el material para la próxima reunión del equipo de {area}. ' + context +
            'Adjuntamos en el portal la versión de trabajo del calendario y el resumen de acuerdos.\n\n'
            'Cuando tengas un momento, revisa el documento compartido y confirma el acceso para que '
            'podamos consolidar los comentarios antes de la reunión.\n\n'
            f'Coordinación de {area}')
