"""Unified, audited scientific export for one training and one policy study."""
import hashlib
from html import escape
import io
import json
from pathlib import Path
import zipfile
import threading
from datetime import datetime
from zoneinfo import ZoneInfo
from importlib.metadata import version
import numpy as np
import pandas as pd
from matplotlib import font_manager
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak, KeepTogether
from . import store
from .data import load_dataset
from .training import metrics
from .interpretations import VERSION
from .report_assets import build_assets

REPORT_LOCK = threading.Lock()


def json_bytes(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False).encode('utf-8')


def audit(training, evaluation, meta, path, simulation_path):
    checks = []
    def require(condition, name):
        if not condition:
            raise ValueError('Auditoría científica: ' + name)
        checks.append(name)
    require(evaluation['run_id'] == meta['id'], 'La evaluación pertenece al entrenamiento seleccionado')
    require(evaluation.get('model_sha256') == meta['model_sha256'], 'La evaluación y el modelo tienen el mismo checksum')
    require(store.checksum(path / 'models.joblib') == meta['model_sha256'], 'Integridad del modelo conservado')
    manifest = pd.read_csv(path / 'splits.csv')
    for repetition in manifest.repetition.unique():
        part = manifest[manifest.repetition == repetition]
        groups = [part[part.split == name] for name in ('train','validation','test')]
        if training['config']['split'] == 'participants':
            sets = [set(group.participant_id) for group in groups]
            require(all(sets[i].isdisjoint(sets[j]) for i,j in [(0,1),(0,2),(1,2)]), f'Grupos externos disjuntos en réplica {repetition}')
        else:
            require(groups[0].last_round.max() < groups[1].first_round.min() and groups[1].last_round.max() < groups[2].first_round.min(), f'Orden temporal externo en réplica {repetition}')
    for replica in training['replicas']:
        require(store.checksum(path / f'dataset-r{replica["repetition"]}.csv') == replica['sha256'], f'Dataset reproducible de réplica {replica["repetition"]}')
    for row in training['repetitions']:
        predictions = pd.read_csv(path / f'predictions-r{row["repetition"]}-{row["model"]}-test.csv')
        computed = metrics(predictions.y, predictions.probability_error)
        require(all(abs(computed[key] - row['test'][key]) < 1e-9 for key in ('brier','accuracy','f1_macro')), f'Métricas de prueba reproducidas: {row["model"]}, réplica {row["repetition"]}')
    post = pd.read_csv(simulation_path / 'post-test.csv')
    trace = pd.read_csv(simulation_path / 'interactions.csv')
    keys = ['repetition','mechanism','participant_id']
    require(post.groupby(keys).pre_accuracy.nunique().eq(1).all(), 'Mismo pretest entre estrategias para cada perfil y condición')
    require(trace.groupby(keys + ['policy']).size().eq(evaluation['config']['rounds']).all(), 'Dosis de práctica completa e igual entre estrategias')
    require(set(post.policy) == {row['policy'] for row in evaluation['policies']}, 'Todas las estrategias están representadas en los resultados individuales')
    for row in evaluation['policies']:
        actual = post[post.policy == row['policy']]
        require(all(abs(actual[field].mean() - row[field]) < 1e-9 for field in ('pre_accuracy','post_accuracy','gain')), 'Resultados de política reproducidos: ' + row['policy'])
    if evaluation['config']['rounds'] >= 5:
        require(all(row['full_coverage_rate'] == 1 for row in evaluation['coverage'] if row['policy'] in ('coverage','adaptive')), 'Cobertura completa en estrategias con restricción de cobertura')
        first = trace[(trace.policy.isin(['coverage','adaptive'])) & (trace['round'] <= 5)]
        require(first.groupby(keys + ['policy']).scenario.nunique().eq(5).all(), 'Las primeras cinco prácticas cubren los cinco escenarios')
    for row in evaluation.get('coverage', []):
        seen = trace[trace.policy == row['policy']].groupby(keys).scenario.nunique()
        require(abs(seen.mean() - row['mean_scenarios']) < 1e-9 and abs(seen.eq(5).mean() - row['full_coverage_rate']) < 1e-9, 'Cobertura reproducida desde recorridos: ' + row['policy'])
    for source in (path, simulation_path):
        require((source / 'code-manifest.json').exists(), 'Código original archivado: ' + source.name)
        for name, checksum in store.read_json(source / 'code-manifest.json').items():
            require(store.checksum(source / 'code' / name) == checksum, 'Código íntegro: ' + source.name + '/' + name)
    return dict(passed=True, checks=checks, check_count=len(checks), note='Audita coherencia computacional e integridad. No certifica eficacia educativa, ausencia de sesgos ni aceptación editorial.')


def report_html(assets, summary):
    content = ['<!doctype html><html lang="es"><meta charset="utf-8"><title>Informe científico de Sentinel</title>', '<style>body{font:16px/1.65 system-ui,sans-serif;color:#243e32;max-width:1050px;margin:48px auto;padding:0 24px}h1{font-size:30px}h2{font-size:22px}section{padding:24px 0;border-top:1px solid #dce5db}img{max-width:100%;height:auto}table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;border-bottom:1px solid #dce5db;padding:9px;vertical-align:top}small{color:#586a60}a{color:#23684f}code{overflow-wrap:anywhere}@media print{section{break-before:page}a{color:inherit}}</style>', '<h1>Informe científico de Sentinel</h1>', '<p>Entrenamiento de modelos y evaluación de políticas con datos sintéticos</p>']
    for paragraph in summary:
        content.append('<p>' + escape(paragraph) + '</p>')
    content.append('<h2>Índice de tablas y figuras</h2><ol>')
    content.extend(f'<li><a href="#{escape(asset["id"])}">{escape(asset["id"])} · {escape(asset["title"])}</a></li>' for asset in assets)
    content.append('</ol>')
    for asset in assets:
        content.append(f'<section id="{escape(asset["id"])}"><h2>{escape(asset["id"])} · {escape(asset["title"])}</h2>')
        if asset['kind'] == 'figure':
            content.append(f'<img src="{escape(asset["path"])}" alt="{escape(asset["title"])}"><p><a href="{escape(asset["vector_path"])}">Figura PDF vectorial</a></p>')
        else:
            content.append(f'<p>{asset["rows"]} filas y {asset["columns"]} columnas. Vista parcial; <a href="{escape(asset["path"])}">descargar CSV completo</a>.</p>')
            if asset['preview_columns']:
                content.append('<table><thead><tr>' + ''.join('<th>'+escape(str(c))+'</th>' for c in asset['preview_columns']) + '</tr></thead><tbody>')
                content.extend('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in row)+'</tr>' for row in asset['preview_rows'])
                content.append('</tbody></table>')
        for label, key in [('Qué muestran los datos','observation'),('Interpretación','interpretation'),('Límite de la conclusión','limitation')]:
            content.append('<p><strong>'+label+':</strong> '+escape(asset['interpretation'][key])+'</p>')
        content.append('</section>')
    content.append('</html>')
    return ''.join(content).encode('utf-8')


def report_pdf(assets, files, summary):
    # Matplotlib ships these TrueType fonts on Windows and the API image.
    for name, weight in [('SentinelReport','normal'),('SentinelReportBold','bold')]:
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, font_manager.findfont(font_manager.FontProperties(family='DejaVu Sans', weight=weight))))
    styles = getSampleStyleSheet()
    for key in ('Normal','BodyText','Title','Heading1','Heading2'):
        styles[key].fontName = 'SentinelReportBold' if key in ('Title','Heading1','Heading2') else 'SentinelReport'
        styles[key].textColor = colors.HexColor('#243e32')
    styles['BodyText'].fontSize, styles['BodyText'].leading = 10, 15
    styles['Heading1'].fontSize, styles['Heading1'].leading = 17, 23
    styles['Heading2'].fontSize, styles['Heading2'].leading = 13, 19
    cell_style = ParagraphStyle('Cell', parent=styles['BodyText'], fontSize=8.5, leading=11.5)
    small = ParagraphStyle('Small', parent=styles['BodyText'], fontSize=8, leading=12)
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, leftMargin=46, rightMargin=46, topMargin=48, bottomMargin=43, title='Informe científico de Sentinel', author='Sentinel')
    story = [Paragraph('Informe científico de Sentinel', styles['Title']), Spacer(1,12), Paragraph('Entrenamiento de modelos y evaluación de políticas con datos sintéticos', styles['Heading2'])]
    story.extend(Paragraph(escape(text), styles['BodyText']) for text in summary)
    story.append(Spacer(1,12))
    story.append(Paragraph('Lectura de la evidencia', styles['Heading2']))
    story.append(Paragraph('Cada tabla y figura incluye observación numérica, interpretación y límite. Las tablas se presentan como vista parcial; el CSV conserva todos los valores. Las figuras también están disponibles en PNG a 300 ppp y PDF vectorial. El informe HTML facilita navegar por el catálogo completo.', styles['BodyText']))
    story.append(PageBreak())
    for asset in assets:
        if asset['kind'] == 'figure':
            story.append(PageBreak())
        block = [Paragraph(escape(asset['id'] + ' · ' + asset['title']), styles['Heading1'])]
        if asset['kind'] == 'figure':
            blob = files[asset['path']]
            width, height = ImageReader(io.BytesIO(blob)).getSize()
            scale = min(doc.width / width, 332 / height)
            block.append(Image(io.BytesIO(blob), width=width*scale, height=height*scale))
        elif asset['preview_columns']:
            columns = asset['preview_columns']
            table_rows = [[Paragraph(escape(str(v)),cell_style) for v in columns]] + [[Paragraph(escape(str(v)),cell_style) for v in row] for row in asset['preview_rows']]
            table = Table(table_rows, colWidths=[doc.width / len(columns)] * len(columns), repeatRows=1, hAlign='LEFT')
            table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eef3ec')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,0),.7,colors.HexColor('#9eafa3')),('LINEBELOW',(0,1),(-1,-1),.3,colors.HexColor('#dce5db')),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
            block.append(table)
            block.append(Paragraph(f'Vista parcial de {asset["rows"]} filas y {asset["columns"]} columnas; números redondeados y textos largos abreviados. Valores completos: {escape(asset["path"])}.',small))
        else:
            block.append(Paragraph('No hay filas disponibles para esta salida.',styles['BodyText']))
        block.append(Spacer(1,12))
        for label, key in [('Observación','observation'),('Interpretación','interpretation'),('Límite','limitation')]:
            block.append(Paragraph(escape(label + ': ' + asset['interpretation'][key]), styles['BodyText']))
        block.append(Spacer(1,8))
        block.append(Paragraph('Fuente: '+escape(asset['path']),small))
        story.append(KeepTogether(block))
        story.append(Spacer(1,14))
    def footer(canvas, document):
        canvas.setFont('SentinelReport',8)
        canvas.setFillColor(colors.HexColor('#586a60'))
        canvas.drawString(46,24,'Sentinel · Evidencia sintética · No constituye validación en personas')
        canvas.drawRightString(letter[0]-46,24,str(document.page))
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return buffer.getvalue()


def unified_bundle(run_id, simulation_id):
    # Serial plotting/font registration and an immutable-source cache bound
    # resource usage when several sessions download the same study.
    with REPORT_LOCK:
        return _unified_bundle(run_id,simulation_id)


def _unified_bundle(run_id, simulation_id):
    from .artifacts import bundle
    meta = store.metadata('runs',run_id)
    simulation = store.metadata('simulations',simulation_id)
    if meta['status'] != 'completed' or simulation['status'] != 'completed':
        raise ValueError('Entrenamiento y evaluación deben estar completados.')
    path, simulation_path = store.folder('runs',run_id), store.folder('simulations',simulation_id)
    training = store.read_json(path / 'results.json')
    evaluation = store.read_json(simulation_path / 'results.json')
    if not evaluation.get('simulation_version'):
        raise ValueError('Usa una evaluación de políticas 2.0 para el paquete unificado. Las descargas originales siguen disponibles.')
    checked = audit(training,evaluation,meta,path,simulation_path)
    dataset = store.metadata('datasets',meta['dataset_id'])
    data = load_dataset(meta['dataset_id'])
    backend = Path(__file__).resolve().parents[2]
    repository = backend.parent
    fingerprint = hashlib.sha256()
    for source in (path,simulation_path):
        for item in sorted(source.iterdir()):
            if item.suffix in ('.json','.csv'):
                fingerprint.update(item.name.encode());fingerprint.update(item.read_bytes())
    for name in ('scientific_report.py','report_assets.py','interpretations.py'):
        fingerprint.update((Path(__file__).parent/name).read_bytes())
    for item in [backend/'requirements.lock.txt',*[backend/'app'/name for name in ('config.py','scenarios.py','difficulty.py')],*[repository/'scripts'/name for name in ('reproduce-lab.py','reproduce-policies.py')]]:
        if item.exists():
            fingerprint.update(item.name.encode());fingerprint.update(item.read_bytes())
    cache_folder = store.root()/'reports'
    cache_folder.mkdir(exist_ok=True)
    cache = cache_folder/f'{run_id}-{simulation_id}-{fingerprint.hexdigest()[:20]}.zip'
    if cache.exists():
        return cache.read_bytes()
    traces = pd.read_csv(simulation_path/'interactions.csv')
    post_tests = pd.read_csv(simulation_path/'post-test.csv')
    profile_coverage = pd.read_csv(simulation_path/'coverage.csv')
    assets, files, notes = build_assets(training,evaluation,data,dataset,traces,post_tests,profile_coverage)
    # Preserve the original training ZIP unchanged for the existing reproducer.
    files['reproducibilidad/entrenamiento_original.zip'] = bundle(run_id)
    for source, prefix in [(path,'entrenamiento'),(simulation_path,'evaluacion_politicas')]:
        for item in source.iterdir():
            if item.suffix in ('.json','.csv'):
                files[prefix+'/'+item.name] = item.read_bytes()
        for item in (source/'code').glob('*.py'):
            files[prefix+'/codigo_original/'+item.name] = item.read_bytes()
    # Minimal replay projects use the archived engine, not the latest source.
    # Auxiliary configuration/design modules contain defaults, never .env values.
    for source, project in [(path,'proyecto_entrenamiento'),(simulation_path,'proyecto_politicas')]:
        prefix='reproducibilidad/'+project+'/'
        for item in (source/'code').glob('*.py'):
            files[prefix+'backend/app/lab/'+item.name]=item.read_bytes()
        for name in ('__init__.py','config.py','scenarios.py','difficulty.py'):
            files[prefix+'backend/app/'+name]=(backend/'app'/name).read_bytes()
        files[prefix+'backend/requirements.lock.txt']=(backend/'requirements.lock.txt').read_bytes()
        for name in ('reproduce-lab.py','reproduce-policies.py'):
            if (repository/'scripts'/name).exists():
                files[prefix+'scripts/'+name]=(repository/'scripts'/name).read_bytes()
    files['datos/dataset_original.csv'] = (store.folder('datasets',meta['dataset_id'])/'data.csv').read_bytes()
    files['datos/metadata_dataset.json'] = json_bytes(dataset)
    files['interpretaciones.json'] = json_bytes(dict(version=VERSION,run_id=run_id,simulation_id=simulation_id,notes=notes))
    files['indice_salidas.json'] = json_bytes(assets)
    checked.update(run_id=run_id,simulation_id=simulation_id,model_sha256=meta['model_sha256'],dataset_sha256=dataset['sha256'])
    files['auditoria.json'] = json_bytes(checked)
    generated = datetime.now(ZoneInfo('America/Lima')).isoformat()
    winner = next(row for row in training['summary'] if row['model'] == training['champion'])
    summary = [f'Generado en America/Lima: {generated}.', f'Entrenamiento {run_id}. Evaluación {simulation_id}.', f"Modelo seleccionado: {winner['label']}; criterio {training['config']['primary_metric']}; {training['config']['repetitions']} réplicas y hasta {training['config']['search_budget']} ensayos por modelo y réplica.", f"Se evaluaron {evaluation['profiles']} perfiles sintéticos en {evaluation['evaluations']} combinaciones perfil/mecanismo por estrategia, con {evaluation['config']['rounds']} prácticas. Las condiciones relacionadas no son personas independientes.", notes['training']['comparison']['observation'], notes['policies']['results']['observation'], notes['policies']['comparisons']['observation'], 'Alcance: evaluación computacional bajo mecanismos y una ley de aprendizaje supuestos. No demuestra eficacia educativa en personas ni superioridad general de un modelo.', f"Auditoría: {checked['check_count']} comprobaciones de coherencia e integridad satisfactorias."]
    files['informe.html'] = report_html(assets,summary)
    files['informe_interpretado.pdf'] = report_pdf(assets,files,summary)
    for module in Path(__file__).parent.glob('*.py'):
        files['codigo_del_informe/'+module.name] = module.read_bytes()
    files['LEEME.txt'] = ('SENTINEL · Paquete científico unificado\n\n'
        'Abre informe_interpretado.pdf o extrae el ZIP y abre informe.html.\n'
        'tablas/ contiene CSV completos; figuras/ contiene PNG de 300 ppp y PDF vectoriales.\n'
        'indice_salidas.json enlaza cada salida con su interpretación y evidencia.\n'
        'entrenamiento/ y evaluacion_politicas/ conservan los resultados y código originales.\n'
        'codigo_del_informe/ identifica la implementación que produjo las interpretaciones y gráficos derivados.\n'
        'reproducibilidad/entrenamiento_original.zip conserva el paquete compatible con scripts/reproduce-lab.py; usa el checkout archivado que coincida con su código.\n'
        'Los proyectos de reproducción incluyen el motor archivado, módulos auxiliares capturados al exportar y dependencias fijadas; no incluyen .env ni secretos.\n'
        'auditoria.json verifica coherencia; manifiesto_sha256.json cubre todos los archivos salvo el propio manifiesto.\n'
        'El artículo seleccionará seis tablas y seis figuras; este paquete conserva las salidas completas.\n'
        'Los datos son enteramente sintéticos. No es una certificación de aprendizaje humano ni de aceptación editorial.\n').encode('utf-8')
    files['reproducibilidad/INSTRUCCIONES.txt']=(
        'REPRODUCCIÓN NUMÉRICA\n\n'
        '1. Extrae todo el paquete y abre una terminal en reproducibilidad/proyecto_entrenamiento.\n'
        '2. Con Python 3.12 instala: python -m pip install -r backend/requirements.lock.txt\n'
        '3. Ejecuta: python scripts/reproduce-lab.py --bundle ../entrenamiento_original.zip --output ../salida_entrenamiento\n'
        '4. Abre una terminal en reproducibilidad/proyecto_politicas y usa las mismas dependencias.\n'
        '5. Ejecuta: python scripts/reproduce-policies.py --training-output ../salida_entrenamiento --evaluation-dir ../../evaluacion_politicas\n'
        'El primer script verifica datasets, búsqueda, puntuaciones y ganador. El segundo compara elecciones, errores y resultados de políticas.\n'
        'La salida de entrenamiento debe estar vacía; los tiempos dependen del equipo.\n'
        'Los módulos auxiliares del proyecto se capturan al exportar y se identifican en el manifiesto; los motores conservan su instantánea original.\n'
    ).encode('utf-8')
    manifest = dict(schema='sentinel-scientific-package-1',generated_at=generated,run_id=run_id,simulation_id=simulation_id,model_sha256=meta['model_sha256'],interpretation_version=VERSION,report_environment={name:version(name) for name in ('matplotlib','reportlab','pandas')},table_count=sum(a['kind']=='table' for a in assets),figure_count=sum(a['kind']=='figure' for a in assets),files={name:dict(sha256=hashlib.sha256(blob).hexdigest(),bytes=len(blob)) for name,blob in files.items()})
    files['manifiesto_sha256.json'] = json_bytes(manifest)
    output = io.BytesIO()
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as archive:
        for name,blob in files.items():
            archive.writestr(name,blob)
    blob = output.getvalue()
    temporary = cache.with_suffix('.partial')
    temporary.write_bytes(blob)
    temporary.replace(cache)
    return blob
