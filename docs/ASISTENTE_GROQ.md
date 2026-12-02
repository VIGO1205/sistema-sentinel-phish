# Asistente Sentinel: texto y voz con Groq

## Activación

1. Abre Sentinel en http://localhost:8000 e inicia sesión como administrador.
2. Entra en **Configuración > Asistente con Groq**.
3. Obtén una clave en https://console.groq.com/keys y pégala en el campo de contraseña.
4. Usa `llama-3.3-70b-versatile` como modelo de conversación, o `llama-3.1-8b-instant` para menor latencia.
5. Pulsa **Verificar y guardar**. Se comprueban la clave y la disponibilidad de los modelos de chat y transcripción mediante Groq. Esta comprobación no garantiza cuota suficiente para cada solicitud posterior.
6. Abre **Asistente Sentinel**, en la esquina inferior derecha. Puedes escribir o elegir una pregunta sugerida.

Guardar la configuración no requiere reiniciar Docker. Solo usuarios con permiso `settings:manage` pueden cambiarla. La clave nunca se devuelve por la API ni se guarda en el almacenamiento del navegador. No compartas claves en conversaciones ni en Git.

## Voz

- Pulsa el micrófono y concede permiso al navegador. La grabación empieza únicamente tras esta acción.
- Mientras hablas, el campo muestra texto provisional actualizado cada cuatro segundos más el tiempo de respuesta de Groq. No es transcripción instantánea palabra por palabra: depende de la conexión y de la cuota. Se envía audio acumulado, conservando la cabecera del formato en cada solicitud.
- Pulsa de nuevo para detener y obtener la transcripción final con `whisper-large-v3-turbo` de Groq. La versión final reemplaza la provisional sin duplicar texto; el texto que escribiste antes de grabar se conserva.
- **Revisa el texto y pulsa Enviar**: la transcripción no se envía automáticamente al modelo de conversación.
- La grabación se detiene a los 60 segundos. El servidor admite hasta 10 MB por audio. Cerrar el panel o cancelar detiene el micrófono y descarta una grabación en curso.
- Usa el altavoz de cada respuesta para escucharla, o activa lectura automática en la cabecera. La lectura utiliza `speechSynthesis` del navegador y sus voces disponibles; no utiliza el servicio de voz de Groq. Su funcionamiento depende del navegador y del sistema operativo.
- El micrófono requiere `localhost` o HTTPS, un navegador compatible con MediaRecorder y un dispositivo de audio disponible. Prueba Chrome o Edge. Las páginas educativas `/learn/` mantienen el micrófono bloqueado.
- Solo hay una solicitud de vista previa en curso. Un fallo de vista previa no detiene la grabación; al terminar se intenta la transcripción final. Si Groq devuelve límite de cuota, se suspenden las vistas previas de esa grabación. Las vistas previas aumentan el audio procesado y consumen cuota del proveedor.
- Al cerrar o cancelar se detienen las solicitudes de voz y se restaura el texto previo a la grabación. El botón flotante se oculta mientras el panel está abierto; se cierra con la X de la cabecera o con Escape.

## Alcance y datos

El asistente recibe la consulta, un historial acotado y el identificador del módulo visible, junto con una guía del funcionamiento de Sentinel. No consulta automáticamente participantes, correos, campañas, resultados ni archivos. Ayuda a interpretar conceptos; para analizar resultados concretos el usuario debe aportar los valores sin información sensible. No ejecuta operaciones ni sustituye la evaluación experimental del laboratorio.

Texto y audio se transmiten desde FastAPI a Groq por HTTPS. El servidor no persiste conversaciones ni grabaciones; el historial permanece en memoria de la interfaz hasta una nueva conversación, recarga o cierre de sesión. Groq procesa los datos conforme a las condiciones de la cuenta; esto no equivale a prometer ausencia de retención por el proveedor. La lectura del navegador puede depender del servicio de voz del dispositivo.

La configuración guardada desde la interfaz reside en `.local/lab/.assistant/groq.json` (volumen `lab_data` en Docker), separada de los datasets y de sus exportaciones. El archivo contiene una credencial en texto y debe protegerse como `.env`; en Linux se crea con permisos `0600`. No se incluye en Git. Protege también los respaldos que incluyan todo el volumen.

Como alternativa, configura el servidor con:

```dotenv
GROQ_API_KEY=tu_clave_privada
GROQ_CHAT_MODEL=llama-3.3-70b-versatile
GROQ_TRANSCRIPTION_MODEL=whisper-large-v3-turbo
```

Después de cambiar `.env`, ejecuta `docker compose --profile automation up -d --wait app`. La configuración guardada desde la interfaz tiene prioridad sobre las variables de clave y modelo de chat. Para volver a usar exclusivamente variables, elimina únicamente `.local/lab/.assistant/groq.json` dentro del volumen con un procedimiento autorizado; no elimines el volumen.

## Comprobación

1. Envía «¿Cómo creo una campaña paso a paso?» y comprueba que contesta y permite continuar la conversación.
2. Graba «Explícame qué significa F1 macro», detén, revisa y envía.
3. Escucha y detén la lectura; activa y desactiva la lectura automática.
4. Prueba modo claro, oscuro, idioma español e inglés, y una ventana móvil.
5. Cierra mientras grabas: el indicador de micrófono del navegador debe apagarse.
6. Con una cuenta de consulta comprueba que puede conversar pero no cambiar la clave.
7. Si falta clave, hay cuota agotada o falla Groq, debe aparecer un mensaje accionable; no se presentan respuestas inventadas como si provinieran del modelo.

Pruebas automatizadas: `python -m pytest backend/tests/test_assistant.py backend/tests/test_origin.py -q`; pruebas de audio progresivo: `npm run test:voice` desde `frontend` (Node 22 con soporte de TypeScript o superior); compilación: `npm run build` desde `frontend`.

Documentación del proveedor: [compatibilidad de API](https://console.groq.com/docs/openai), [transcripción](https://console.groq.com/docs/speech-to-text), [modelos](https://console.groq.com/docs/models).
