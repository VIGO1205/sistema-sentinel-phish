"""Derive an importable educational flow from the official Langflow starter."""
import json
from pathlib import Path
import httpx

SOURCE = 'https://raw.githubusercontent.com/langflow-ai/langflow/main/src/backend/base/langflow/initial_setup/starter_projects/Basic%20Prompting.json'
cache = Path('.local/basic-prompting.json')
cache.parent.mkdir(exist_ok=True)
if not cache.exists():
    response = httpx.get(SOURCE, follow_redirects=True)
    response.raise_for_status()
    cache.write_bytes(response.content)
flow = json.loads(cache.read_text(encoding='utf-8'))
allowed = {'ChatInput', 'Prompt', 'LanguageModelComponent', 'ChatOutput'}
flow['data']['nodes'] = [n for n in flow['data']['nodes'] if n['data'].get('type') in allowed]
ids = {n['data']['id'] for n in flow['data']['nodes']}
flow['data']['edges'] = [e for e in flow['data']['edges'] if e['source'] in ids and e['target'] in ids]
prompt = ('Eres un generador de mensajes para simulaciones EDUCATIVAS autorizadas. '
          'Responde solo JSON válido con subject y body. Texto plano en español, sin HTML, URLs ni bloques Markdown. '
          'No solicites contraseñas, códigos, pagos ni datos personales. Incluye el marcador {{nombre}}. '
          'Utiliza únicamente el contexto agregado recibido. No inventes incidentes reales. '
          'El mensaje debe invitar a revisar un aviso interno ficticio del área. Máximo 150 palabras.')
for node in flow['data']['nodes']:
    template = node['data']['node']['template']
    if 'should_store_message' in template:
        template['should_store_message']['value'] = False
    if node['data']['type'] == 'Prompt':
        # Langflow interpolates braces in prompts; the placeholder name is described in words.
        template['template']['value'] = prompt.replace('{{nombre}}', 'de nombre del participante (doble llave de apertura, nombre, doble llave de cierre)')
    if node['data']['type'] == 'LanguageModelComponent':
        template['api_key']['value'] = ''
        template['temperature']['value'] = 0.3
    if node['data']['type'] == 'ChatInput':
        template['input_value']['value'] = ''
flow['name'] = 'Sentinel Generación educativa adaptativa'
flow['description'] = 'Entrada de contexto agregado → instrucciones educativas → modelo configurable → JSON subject y body. Configura el proveedor y su API key antes de ejecutar.'
for key in ('id', 'user_id', 'folder_id', 'webhook', 'endpoint_name'):
    flow.pop(key, None)
target = Path('workflows/langflow')
target.mkdir(parents=True, exist_ok=True)
(target/'sentinel-adaptativo.json').write_text(json.dumps(flow,ensure_ascii=False,indent=2),encoding='utf-8')
license_cache = Path('.local/langflow-LICENSE')
if license_cache.exists():
    (target/'LICENSE.langflow.txt').write_bytes(license_cache.read_bytes())
print('Flujo LangFlow preparado: 4 componentes, sin credenciales.')
