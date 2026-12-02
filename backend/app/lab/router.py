import json
import io
import zipfile
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session
from ..db import get_db
from ..config import settings
from ..security import require, current_user, audit
from . import store, jobs
from .schemas import DatasetConfig, TrainingConfig, RecommendationIn, SimulationConfig
from .synthetic import FEATURES, DICTIONARY, ASSUMPTIONS, VERSION, history_features
from .data import create_dataset, load_dataset, describe
from .training import CATALOG, run_training, partition, PROTOCOL_VERSION
from .optimization import MODEL_SHEETS
from .engine import selected_model, rank, simulate
from .policies import POLICY_VERSION, POLICY_LABELS
from .artifacts import bundle
from .interpretations import dataset_notes, partition_note, training_notes, policy_notes

router = APIRouter(prefix='/api/lab', tags=['Laboratorio CRISP-DM'], dependencies=[Depends(require('settings:manage'))])


def log_action(db, request, user, action, detail):
    audit(db, request, user, action, 'lab', detail)
    db.commit()


@router.get('/overview')
def overview():
    return dict(datasets=store.listing('datasets'), runs=store.listing('runs'), simulations=store.listing('simulations'), active=store.active(), models=[dict(id=k, **v) for k, v in CATALOG.items()], model_sheets=MODEL_SHEETS, protocol_version=PROTOCOL_VERSION, policy_version=POLICY_VERSION, policy_labels=POLICY_LABELS, features=FEATURES, dictionary=DICTIONARY, assumptions=ASSUMPTIONS, generator_version=VERSION, lab_url=settings().lab_url, research_scope='Evaluación computacional con datos sintéticos. No constituye validación con participantes reales.')


@router.post('/datasets', status_code=201)
def generate_dataset(data: DatasetConfig, request: Request, user=Depends(current_user), db: Session = Depends(get_db)):
    result = create_dataset(data, user.email)
    log_action(db, request, user, 'lab.dataset.create', result['id'])
    return result


@router.get('/datasets/{identifier}')
def dataset_meta(identifier: str):
    return store.metadata('datasets', identifier)


@router.get('/datasets/{identifier}/eda')
def dataset_eda(identifier: str):
    result = describe(load_dataset(identifier))
    result['interpretations'] = dataset_notes(result)
    return result


@router.get('/datasets/{identifier}/download')
def dataset_download(identifier: str):
    load_dataset(identifier)  # Validate immutable checksum before serving.
    return FileResponse(store.folder('datasets', identifier) / 'data.csv', media_type='text/csv', filename=f'sentinel-synthetic-{identifier[:8]}.csv')


@router.get('/datasets/{identifier}/partitions')
def preview_partition(identifier: str, split: str = Query('participants', pattern='^(participants|temporal)$')):
    frame = load_dataset(identifier)
    meta = store.metadata('datasets', identifier)
    parts = partition(frame, split, meta['config']['seed'])
    result = dict(strategy=split, target_split=[0.7, 0.15, 0.15], parts=[dict(split=name, rows=len(frame.iloc[ix]), percentage=round(len(ix) / len(frame) * 100, 2), participants=int(frame.iloc[ix].participant_id.nunique()), first_round=int(frame.iloc[ix]['round'].min()), last_round=int(frame.iloc[ix]['round'].max()), error_rate=float(frame.iloc[ix].error.mean())) for name, ix in zip(('train', 'validation', 'test'), parts)], features=FEATURES, excluded=['participant_id', 'round', 'decision', 'error', 'source'], note='Objetivo 70/15/15; se conservan grupos o rondas completas. La preparación y la búsqueda cruzada se ajustan dentro de entrenamiento. Las etiquetas actuales nunca son predictores.')
    result['interpretation'] = partition_note(result)
    return result


@router.post('/datasets/{identifier}/train', status_code=202)
def start_training(identifier: str, data: TrainingConfig, request: Request, user=Depends(current_user), db: Session = Depends(get_db)):
    dataset = store.metadata('datasets', identifier)
    if any(run['dataset_id'] == identifier and run['config'] == data.model_dump() and run['status'] in ('queued', 'running') for run in store.listing('runs')):
        raise HTTPException(409, 'Ya existe una ejecución de este dataset con la misma configuración en curso.')
    meta = dict(id=store.new_id(), name=dataset['name'], dataset_id=identifier, created_at=store.timestamp(), actor=user.email, status='queued', progress=0.0, message='En cola', config=data.model_dump(), source='synthetic', protocol_version=PROTOCOL_VERSION)
    result = jobs.start('runs', meta, run_training)
    log_action(db, request, user, 'lab.training.start', meta['id'])
    return result


@router.get('/runs/{identifier}')
def get_run(identifier: str):
    return store.metadata('runs', identifier)


@router.get('/runs/{identifier}/results')
def get_results(identifier: str):
    if store.metadata('runs', identifier)['status'] != 'completed':
        raise HTTPException(409, 'Los resultados finales estarán disponibles cuando termine el entrenamiento.')
    result = store.read_json(store.folder('runs', identifier) / 'results.json')
    result['interpretations'] = training_notes(result)
    return result


@router.get('/runs/{identifier}/search')
def training_search(identifier: str):
    path = store.folder('runs', identifier) / 'search-live.json'
    return store.read_json(path) if path.exists() else dict(trials=[])


@router.post('/runs/{identifier}/cancel')
def cancel_run(identifier: str, request: Request, user=Depends(current_user), db: Session = Depends(get_db)):
    result = jobs.cancel('runs', identifier)
    log_action(db, request, user, 'lab.training.cancel', identifier)
    return result


@router.post('/runs/{identifier}/activate')
def activate(identifier: str, request: Request, user=Depends(current_user), db: Session = Depends(get_db)):
    _, meta = selected_model(identifier)
    active = dict(run_id=identifier, model=meta['champion'], label=meta['champion_label'], dataset_id=meta['dataset_id'], activated_at=store.timestamp(), actor=user.email, scope='synthetic', model_sha256=meta['model_sha256'])
    store.write_json(store.root() / 'active.json', active)
    log_action(db, request, user, 'lab.model.activate', identifier)
    return active


@router.post('/deactivate')
def deactivate(request: Request, user=Depends(current_user), db: Session = Depends(get_db)):
    store.write_json(store.root() / 'active.json', None)
    log_action(db, request, user, 'lab.model.deactivate', 'Sin modelo activo')
    return {'active': None}


@router.get('/datasets/{identifier}/participants')
def synthetic_participants(identifier: str):
    frame = load_dataset(identifier)
    return frame.groupby('participant_id').agg(practices=('error', 'size'), errors=('error', 'sum')).reset_index().to_dict('records')


@router.post('/recommend')
def recommendation(data: RecommendationIn):
    model, meta = selected_model()
    frame = load_dataset(data.dataset_id)
    person = frame[frame.participant_id == data.participant_id].sort_values('round')
    if person.empty:
        raise HTTPException(404, 'Participante sintético no encontrado en ese dataset.')
    history = person.to_dict('records')
    seen = {row['scenario'] for row in history}
    return dict(run_id=meta['id'], model=meta['champion_label'], participant_id=data.participant_id, source='synthetic', prior_count=len(history), policy_version=POLICY_VERSION, scenarios_seen=len(seen), scenario_total=5, target_error=data.target_error, recommendations=rank(model, history, data.target_error)[:5], note='Alternativas para la siguiente práctica. Primero se cubren escenarios pendientes; después se refuerzan dificultades con progresión de nivel. El porcentaje estima el riesgo de equivocación del participante, no la tasa de fallos del modelo. No crea campañas ni envía correos.')


@router.post('/runs/{identifier}/simulate', status_code=202)
def start_simulation(identifier: str, data: SimulationConfig, request: Request, user=Depends(current_user), db: Session = Depends(get_db)):
    selected_model(identifier)
    meta = dict(id=store.new_id(), run_id=identifier, created_at=store.timestamp(), actor=user.email, config=data.model_dump(), status='queued', progress=0.0, message='En cola', source='synthetic', policy_version=POLICY_VERSION)
    result = jobs.start('simulations', meta, simulate)
    log_action(db, request, user, 'lab.simulation.start', meta['id'])
    return result


@router.get('/simulations/{identifier}')
def simulation_status(identifier: str):
    return store.metadata('simulations', identifier)


@router.post('/simulations/{identifier}/cancel')
def cancel_simulation(identifier: str):
    return jobs.cancel('simulations', identifier)


@router.get('/simulations/{identifier}/results')
def simulation_results(identifier: str):
    if store.metadata('simulations', identifier)['status'] != 'completed':
        raise HTTPException(409, 'La simulación todavía no tiene resultados finales.')
    result = store.read_json(store.folder('simulations', identifier) / 'results.json')
    result['interpretations'] = policy_notes(result)
    return result


@router.get('/runs/{identifier}/scientific-package')
def export_scientific_package(identifier: str, simulation_id: str = Query(...)):
    from .scientific_report import unified_bundle
    try:
        data = unified_bundle(identifier, simulation_id)
    except ValueError as error:
        raise HTTPException(409, str(error))
    return Response(data, media_type='application/zip', headers={'Content-Disposition': f'attachment; filename="sentinel-scientific-{identifier[:8]}-{simulation_id[:8]}.zip"'})


@router.get('/simulations/{identifier}/trace')
def simulation_trace(identifier: str, participant_id: str = Query('E0001', pattern=r'^E\d{4}$'), repetition: int = Query(0, ge=0, le=4), mechanism: str = Query('heterogeneous', pattern='^(heterogeneous|nonlinear|shift)$')):
    metadata = store.metadata('simulations', identifier)
    if metadata['status'] != 'completed':
        raise HTTPException(409, 'El recorrido estará disponible al terminar la evaluación.')
    frame = pd.read_csv(store.folder('simulations', identifier) / 'interactions.csv')
    if 'repetition' not in frame:
        frame['repetition'], frame['mechanism'] = 0, metadata['config']['mechanism']
    selected = frame[(frame.participant_id == participant_id) & (frame.repetition == repetition) & (frame.mechanism == mechanism)]
    if selected.empty:
        raise HTTPException(404, 'No hay un recorrido para ese perfil y condición.')
    # Replace nullable estimates before FastAPI's strict JSON encoding.
    return dict(rows=json.loads(selected.sort_values(['policy', 'round']).to_json(orient='records')))


@router.get('/runs/{identifier}/bundle')
def export_bundle(identifier: str):
    if store.metadata('runs', identifier)['status'] != 'completed':
        raise HTTPException(409, 'Completa el experimento antes de exportarlo.')
    return Response(bundle(identifier), media_type='application/zip', headers={'Content-Disposition': f'attachment; filename="sentinel-experiment-{identifier[:8]}.zip"'})


@router.get('/simulations/{identifier}/download')
def export_simulation(identifier: str):
    if store.metadata('simulations', identifier)['status'] != 'completed':
        raise HTTPException(409, 'Completa la simulación antes de exportarla.')
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in store.folder('simulations', identifier).iterdir():
            if path.suffix in ('.json', '.csv'):
                archive.write(path, path.name)
        path = store.folder('simulations', identifier)
        if (path / 'code-manifest.json').exists():
            manifest = store.read_json(path / 'code-manifest.json')
            for name, checksum in manifest.items():
                module = path / 'code' / name
                if store.checksum(module) != checksum:
                    raise HTTPException(409, 'El código archivado de la evaluación cambió.')
                archive.write(module, 'code/app/lab/' + name)
            archive.writestr('README.txt', 'Evaluación de políticas 2.0 · Datos sintéticos\n'
                'Mismo modelo congelado, perfiles y números aleatorios comunes entre estrategias.\n'
                'La referencia sin IA comparte cobertura, refuerzo y progresión, usando riesgo constante 0.5.\n'
                'conditions.csv conserva todas las semillas y mecanismos; coverage.csv describe exposición por perfil.\n'
                'interactions.csv permite auditar cada elección. No se fuerza una mejora.\n'
                'Los IC del 95% son pareados por perfil; mecanismos se promedian antes del remuestreo.\n'
                'La simulación no demuestra eficacia educativa en personas.\n')
    return Response(output.getvalue(), media_type='application/zip', headers={'Content-Disposition': f'attachment; filename="sentinel-simulation-{identifier[:8]}.zip"'})
