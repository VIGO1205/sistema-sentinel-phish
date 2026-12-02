"""Scientific training protocol v2: grouped/temporal 70/15/15, Optuna and frozen test."""
import platform
import time
import shutil
from pathlib import Path
from importlib.metadata import version
import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import accuracy_score, average_precision_score, balanced_accuracy_score, brier_score_loss, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score, roc_curve
from threadpoolctl import threadpool_limits
from . import store
from .data import load_dataset
from .schemas import DatasetConfig, TrainingConfig
from .synthetic import FEATURES, VERSION, generate
from .statistics import primary, compare
# These names remain available here for archived pickles and existing clients.
from .estimators import partition, folds, calibration_partition, fit_base, probability, HybridModel, fit_candidate
from .optimization import tune, MODEL_SHEETS
from .diagnostics import learning_curves, stress_tests, segments

PROTOCOL_VERSION = '2.0'
CATALOG = {
    'logistic': {'label': 'Regresión logística', 'family': 'Clásico'},
    'forest': {'label': 'Random Forest', 'family': 'Clásico'},
    'svm': {'label': 'SVM calibrada', 'family': 'Clásico'},
    'voting': {'label': 'Voting heterogéneo', 'family': 'Híbrido'},
    'stacking': {'label': 'Stacking RF + SVM → LR', 'family': 'Híbrido'},
}
MODEL_IDS = list(CATALOG)


def metrics(y, p):
    y, p = np.asarray(y), np.asarray(p)
    predicted = p >= 0.5
    both = len(np.unique(y)) == 2
    return dict(accuracy=float(accuracy_score(y, predicted)), f1_macro=float(f1_score(y, predicted, average='macro', labels=[0, 1], zero_division=0)), balanced_accuracy=float(balanced_accuracy_score(y, predicted)) if both else None, precision=float(precision_score(y, predicted, zero_division=0)), recall=float(recall_score(y, predicted, zero_division=0)), brier=float(brier_score_loss(y, p)), roc_auc=float(roc_auc_score(y, p)) if both else None, pr_auc=float(average_precision_score(y, p)) if both else None, confusion_matrix=confusion_matrix(y, predicted, labels=[0, 1]).tolist())


def curves(y, p):
    if len(np.unique(y)) < 2:
        return dict(roc=[], calibration=[])
    fpr, tpr, _ = roc_curve(y, p)
    fraction, predicted = calibration_curve(y, p, n_bins=8, strategy='quantile')
    return dict(roc=[dict(fpr=float(a), tpr=float(b)) for a, b in zip(fpr, tpr)], calibration=[dict(predicted=float(a), observed=float(b)) for a, b in zip(predicted, fraction)])


def run_training(identifier, progress):
    with threadpool_limits(limits=1):
        return _run_training(identifier, progress)


def prediction_record(part, p, repetition):
    return dict(y=part.error.astype(int).tolist(), p=p.tolist(), groups=[f'{repetition}:{person}' for person in part.participant_id])


def append_prediction(destination, record):
    for key in destination:
        destination[key].extend(record[key])


def aggregate(rows, field):
    keys = ('accuracy', 'f1_macro', 'balanced_accuracy', 'precision', 'recall', 'brier', 'roc_auc', 'pr_auc')
    return {key: float(np.mean(values)) if (values := [row[field][key] for row in rows if row[field][key] is not None]) else None for key in keys}


def _run_training(identifier, progress):
    meta = store.metadata('runs', identifier)
    dataset = store.metadata('datasets', meta['dataset_id'])
    config = TrainingConfig(**meta['config']).model_dump()
    path = store.folder('runs', identifier)
    # Freeze implementation before fitting, so a later deployment cannot change
    # which source code an older experiment exports as its provenance.
    snapshot = path / 'code'
    snapshot.mkdir(exist_ok=True)
    for module in Path(__file__).parent.glob('*.py'):
        shutil.copyfile(module, snapshot / module.name)
    code_manifest = {module.name: store.checksum(module) for module in sorted(snapshot.glob('*.py'))}
    store.write_json(path / 'code-manifest.json', code_manifest)
    all_metrics, searches, split_rows, replicas, references, states = [], [], [], [], [], []
    validation_predictions = {name: {'y': [], 'p': [], 'groups': []} for name in MODEL_IDS}
    test_predictions = {name: {'y': [], 'p': [], 'groups': []} for name in MODEL_IDS}
    study_summaries = []
    for repetition in range(config['repetitions']):
        seed = (dataset['config']['seed'] + 1009 * repetition) % (2**31 - 1)
        frame = load_dataset(dataset['id']) if repetition == 0 else generate(DatasetConfig(**{**dataset['config'], 'seed': seed}))
        frame.to_csv(path / f'dataset-r{repetition}.csv', index=False, float_format='%.12g', lineterminator='\n')
        frame = pd.read_csv(path / f'dataset-r{repetition}.csv')
        replicas.append(dict(repetition=repetition, seed=seed, sha256=store.checksum(path / f'dataset-r{repetition}.csv')))
        train, validation, test = [frame.iloc[ix].reset_index(drop=True) for ix in partition(frame, config['split'], seed)]
        if any(part.error.nunique() < 2 for part in (train, validation, test)):
            raise ValueError('La partición requiere ambas clases. Genera más participantes.')
        for label, part in zip(('train', 'validation', 'test'), (train, validation, test)):
            for participant, group in part.groupby('participant_id'):
                split_rows.append(dict(repetition=repetition, split=label, participant_id=participant, first_round=int(group['round'].min()), last_round=int(group['round'].max()), rows=len(group)))
        cv_rows = []
        for name in MODEL_IDS:
            for fold, (left, right) in enumerate(folds(train, config['split'], minimum_rounds=3 if name == 'stacking' else 2)):
                for role, indices in (('fit', left), ('validation', right)):
                    for person, group in train.iloc[indices].groupby('participant_id'):
                        cv_rows.append(dict(repetition=repetition, model=name, fold=fold, role=role, participant_id=person, first_round=int(group['round'].min()), last_round=int(group['round'].max()), rows=len(group)))
        pd.DataFrame(cv_rows).to_csv(path / f'cv-r{repetition}.csv', index=False)
        models, parameters = {}, {}
        for index, name in enumerate(MODEL_IDS):
            base_fraction = (repetition * 5 + index) / (config['repetitions'] * 5) * 0.7
            def tick(trial=0, fold=0, count=1, n=name, base=base_fraction):
                partial = min(0.99, (trial + fold / max(1, count)) / config['search_budget'])
                progress(base + partial * 0.7 / (config['repetitions'] * 5), f'Réplica {repetition + 1}/{config["repetitions"]} · {CATALOG[n]["label"]} · Ensayo {trial + 1}/{config["search_budget"]} · Fold {fold + 1}/{count}')
            tick()
            started = time.perf_counter()
            params, history, study = tune(name, train, config, seed, tick, path, repetition)
            parameters[name] = params
            searches.extend(dict(repetition=repetition, model=name, **row) for row in history)
            study_summaries.append(dict(repetition=repetition, model=name, **study))
            store.write_json(path / 'searches.json', searches)
            final_tick = lambda: progress(base_fraction + 0.99 * 0.7 / (config['repetitions'] * 5), f'Réplica {repetition + 1}/{config["repetitions"]} · Ajuste final de {CATALOG[name]["label"]}')
            models[name] = fit_candidate(name, train, params, config, seed, final_tick)
            p = probability(models[name], validation)
            all_metrics.append(dict(repetition=repetition, model=name, fit_seconds=time.perf_counter() - started, parameters=params, train=metrics(train.error, probability(models[name], train)), validation=metrics(validation.error, p), validation_score=primary(validation.error, p, config['primary_metric'])))
            append_prediction(validation_predictions[name], prediction_record(validation, p, repetition))
            pd.DataFrame({'participant_id': validation.participant_id, 'round': validation['round'], 'y': validation.error, 'probability_error': p}).to_csv(path / f'predictions-r{repetition}-{name}-validation.csv', index=False)
        reference_p = np.full(len(validation), float(train.error.mean()))
        references.append(dict(repetition=repetition, probability_error=float(train.error.mean()), validation=metrics(validation.error, reference_p)))
        states.append(dict(models=models, parameters=parameters, train=train, validation=validation, test=test, seed=seed))
    # The winner is frozen before any final-test prediction is computed.
    champion = max(MODEL_IDS, key=lambda name: np.mean([row['validation_score'] for row in all_metrics if row['model'] == name]))
    store.write_json(path / 'selection.json', dict(champion=champion, criterion=config['primary_metric'], frozen_at=store.timestamp(), source='validation_only'))
    progress(0.72, 'Selección congelada · Evaluando prueba reservada')
    test_curves, subgroup_rows = [], []
    for repetition, state in enumerate(states):
        test = state['test']
        references[repetition]['test'] = metrics(test.error, np.full(len(test), references[repetition]['probability_error']))
        for name, model in state['models'].items():
            started = time.perf_counter()
            p = probability(model, test)
            elapsed = time.perf_counter() - started
            row = next(row for row in all_metrics if row['repetition'] == repetition and row['model'] == name)
            row.update(test=metrics(test.error, p), predict_ms_per_row=elapsed * 1000 / len(test))
            append_prediction(test_predictions[name], prediction_record(test, p, repetition))
            pd.DataFrame({'participant_id': test.participant_id, 'round': test['round'], 'y': test.error, 'probability_error': p}).to_csv(path / f'predictions-r{repetition}-{name}-test.csv', index=False)
            if repetition == 0:
                test_curves.append(dict(model=name, **curves(test.error, p)))
                if name == champion:
                    subgroup_rows = segments(test, p, metrics)
    summary = []
    for name in MODEL_IDS:
        rows = [row for row in all_metrics if row['model'] == name]
        summary.append(dict(model=name, **CATALOG[name], validation_score=float(np.mean([r['validation_score'] for r in rows])), validation_std=float(np.std([r['validation_score'] for r in rows], ddof=1)) if len(rows) > 1 else 0.0, train=aggregate(rows, 'train'), validation=aggregate(rows, 'validation'), test=aggregate(rows, 'test'), fit_seconds=float(np.mean([r['fit_seconds'] for r in rows])), predict_ms_per_row=float(np.mean([r['predict_ms_per_row'] for r in rows]))))
    progress(0.76, 'Comparaciones pareadas y referencia de riesgo constante')
    stats = compare(validation_predictions, config['primary_metric'], config['bootstrap_samples'], dataset['config']['seed'])
    final_stats = compare(test_predictions, config['primary_metric'], config['bootstrap_samples'], dataset['config']['seed'] + 1)
    final_stats['scope'] = 'Comparaciones en prueba reservada posteriores a congelar configuraciones y ganador. No se utilizan para volver a seleccionar. No demuestran eficacia humana.'
    reference = dict(label='Riesgo constante aprendido en entrenamiento', eligible=False, validation=aggregate(references, 'validation'), test=aggregate(references, 'test'), repetitions=references)
    state = states[0]
    pd.DataFrame(split_rows).to_csv(path / 'splits.csv', index=False)
    joblib.dump(state['models'], path / 'models.joblib', compress=3)
    progress(0.8, 'Curvas de aprendizaje · Configuraciones congeladas')
    learning = learning_curves(state['models'], state['parameters'], state['train'], state['validation'], config, state['seed'], metrics, lambda: progress(0.8, 'Curvas de aprendizaje por tamaño de entrenamiento')) if config['learning_curves'] else []
    progress(0.86, 'Sensibilidad ante mecanismos y ruido sintéticos')
    robustness = stress_tests(state['models'], dataset['config'], metrics, lambda: progress(0.86, 'Evaluando mecanismos y ruido · Sin reajustar ni seleccionar')) if config['robustness'] else []
    progress(0.9, 'Importancia por permutación repetida en validación')
    model, validation = state['models'][champion], state['validation']
    baseline = primary(validation.error, probability(model, validation), config['primary_metric'])
    rng = np.random.default_rng(dataset['config']['seed'])
    importance = []
    for feature in FEATURES:
        decreases = []
        for _ in range(5):
            progress(0.9, 'Importancia de variables · Cinco permutaciones por variable')
            changed = validation.copy()
            changed[feature] = rng.permutation(changed[feature].to_numpy())
            decreases.append(baseline - primary(validation.error, probability(model, changed), config['primary_metric']))
        importance.append(dict(feature=feature, decrease=float(np.mean(decreases)), std=float(np.std(decreases, ddof=1))))
    result = dict(protocol_version=PROTOCOL_VERSION, champion=champion, champion_label=CATALOG[champion]['label'], selection='Mayor puntuación media de validación; Brier se transforma a -Brier. Empates: orden fijo del catálogo. El ganador se congela antes de calcular predicciones de prueba. Diagnósticos posteriores no modifican la selección.', deployment_replica=0, dataset_id=dataset['id'], dataset_sha256=dataset['sha256'], generator_version=VERSION, config=config, replicas=replicas, summary=summary, repetitions=all_metrics, statistics=stats, test_statistics=final_stats, reference=reference, studies=study_summaries, searches=searches, model_sheets=MODEL_SHEETS, learning_curves=learning, robustness=robustness, segments=subgroup_rows, curves=test_curves, importance=importance, environment={'python': platform.python_version(), **{name: version(name) for name in ('numpy', 'pandas', 'scipy', 'scikit-learn', 'joblib', 'optuna')}}, hardware={'system': platform.system(), 'machine': platform.machine(), 'native_threads': 1}, protocol={'target_split': [0.7, 0.15, 0.15], 'cv': 'GroupKFold de 3 folds' if config['split'] == 'participants' else 'Origen expansivo con hasta 3 folds; Stacking necesita 3 rondas previas', 'threshold': 0.5, 'sampler': 'TPESampler con semilla', 'pruner': 'MedianPruner entre folds; 5 ensayos iniciales, 1 paso de calentamiento', 'timeout': 'Límite por estudio comprobado entre ensayos; no interrumpe un fit en curso', 'hybrids': 'Búsqueda conjunta de bases y combinador; OOF de Stacking dentro de cada fold de entrenamiento'}, limitations=['Todos los comportamientos son sintéticos; no demuestra mejora de detección en personas.', 'Las conclusiones dependen del mecanismo generador y de sus parámetros; las pruebas de sensibilidad tampoco son validación humana.', 'El presupuesto Optuna es un límite de búsqueda, no una garantía de óptimo global.', 'Las estadísticas de validación son exploratorias; la prueba final no vuelve a elegir al ganador.', 'Las curvas de aprendizaje usan configuraciones ya seleccionadas y una validación compartida; son diagnósticos descriptivos.', 'El modelo desplegable es la réplica 0 del ganador medio, entrenado solo con su partición de entrenamiento.', 'Con pocas réplicas o pocos participantes los intervalos y rankings pueden ser inestables.', 'Los tamaños temporales se redondean a rondas completas y pueden diferir de 70/15/15.'])
    result['code_manifest'] = code_manifest
    store.write_json(path / 'results.json', result)
    store.update('runs', identifier, champion=champion, champion_label=result['champion_label'], model_sha256=store.checksum(path / 'models.joblib'), protocol_version=PROTOCOL_VERSION)
    progress(0.96, 'Artefactos, búsquedas y protocolo científico guardados')
