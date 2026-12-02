"""Bounded, persisted Optuna studies using TRAIN folds only."""
import time
import optuna
from . import store
from .estimators import fit_candidate, probability, folds, FitRejected
from .statistics import primary

optuna.logging.set_verbosity(optuna.logging.WARNING)

MODEL_SHEETS = [
    dict(model='logistic', label='Regresión logística', purpose='Referencia lineal interpretable', search='C: 0.001–100, escala logarítmica', stopping='Convergencia o máximo de iteraciones; se rechazan ajustes sin convergencia.'),
    dict(model='forest', label='Random Forest', purpose='Interacciones y relaciones no lineales', search='50–200 árboles; profundidad 3, 6, 10 o sin límite; hoja 2–12; variables 0.5, 0.8 o 1.0', stopping='Cantidad finita de árboles y profundidad/hojas controladas; sin early stopping por épocas.'),
    dict(model='svm', label='SVM calibrada', purpose='Fronteras no lineales con probabilidades calibradas', search='C: 0.05–30 log; gamma: scale, 0.01, 0.05 o 0.1', stopping='Tolerancia del solver y límite de iteraciones. Calibración sigmoide en grupos o rondas separados.'),
    dict(model='voting', label='Voting heterogéneo', purpose='Promedio ponderado de LR, RF y SVM', search='Configuraciones de las tres bases y pesos enteros 1–4', stopping='Presupuesto Optuna; cada ensayo valida el ensamble completo.'),
    dict(model='stacking', label='Stacking RF + SVM → LR', purpose='Combinar riesgos mediante predicciones OOF', search='Configuraciones de RF y SVM; C del combinador: 0.001–100 log', stopping='OOF dentro de cada fold de entrenamiento; límite de iteraciones del combinador.'),
]


def suggest_base(trial, name, prefix=''):
    if name == 'logistic':
        return {'C': trial.suggest_float(prefix + 'C', 0.001, 100, log=True)}
    if name == 'forest':
        return dict(n_estimators=trial.suggest_int(prefix + 'n_estimators', 50, 200, step=50), max_depth=trial.suggest_categorical(prefix + 'max_depth', [3, 6, 10, None]), min_samples_leaf=trial.suggest_int(prefix + 'min_samples_leaf', 2, 12), max_features=trial.suggest_categorical(prefix + 'max_features', [0.5, 0.8, 1.0]))
    return dict(C=trial.suggest_float(prefix + 'C', 0.05, 30, log=True), gamma=trial.suggest_categorical(prefix + 'gamma', ['scale', 0.01, 0.05, 0.1]))


def suggest(trial, name):
    if name in ('logistic', 'forest', 'svm'):
        return suggest_base(trial, name)
    names = ['logistic', 'forest', 'svm'] if name == 'voting' else ['forest', 'svm']
    params = {'base': {base: suggest_base(trial, base, base + '.') for base in names}}
    if name == 'voting':
        params['weights'] = [trial.suggest_int('weight.' + base, 1, 4) for base in names]
    else:
        params['C'] = trial.suggest_float('meta.C', 0.001, 100, log=True)
    return params


def initial_trial(name):
    values = {'logistic': {'C': 1.0}, 'forest': dict(n_estimators=100, max_depth=6, min_samples_leaf=6, max_features=0.8), 'svm': dict(C=1.0, gamma='scale')}
    if name in values:
        return values[name]
    bases = ['logistic', 'forest', 'svm'] if name == 'voting' else ['forest', 'svm']
    trial = {base + '.' + key: value for base in bases for key, value in values[base].items()}
    trial.update({'weight.' + base: 1 for base in bases} if name == 'voting' else {'meta.C': 1.0})
    return trial


def tune(name, frame, config, seed, progress, path, repetition):
    # Stacking requires at least three earlier rounds to form its inner OOF.
    cv = folds(frame, config['split'], minimum_rounds=3 if name == 'stacking' else 2)
    if not cv:
        raise FitRejected('No hay suficientes rondas para validar el modelo completo.')
    study = optuna.create_study(storage='sqlite:///' + (path / 'optimization.sqlite3').as_posix(), study_name=f'r{repetition}-{name}', direction='maximize', sampler=optuna.samplers.TPESampler(seed=seed), pruner=optuna.pruners.MedianPruner(n_startup_trials=5, n_warmup_steps=1), load_if_exists=True)
    replay_path = path / 'replay-searches.json'
    replay = [row for row in store.read_json(replay_path) if row['model'] == name and row['repetition'] == repetition] if replay_path.exists() else None
    if not study.trials:
        for params in ([row['search_parameters'] for row in replay] if replay is not None else [initial_trial(name)]):
            study.enqueue_trial(params)
    live_path = path / 'search-live.json'

    def objective(trial):
        params = suggest(trial, name)
        trial.set_user_attr('parameters', params)
        values = []
        for step, (left, right) in enumerate(cv):
            tick = lambda: progress(trial.number, step, len(cv))
            tick()
            model = fit_candidate(name, frame.iloc[left].reset_index(drop=True), params, config, seed, tick)
            values.append(primary(frame.iloc[right].error, probability(model, frame.iloc[right]), config['primary_metric']))
            trial.set_user_attr('fold_scores', values)
            trial.report(sum(values) / len(values), step)
            if trial.should_prune():
                raise optuna.TrialPruned('Poda entre folds; no interrumpe épocas de un estimador.')
        return sum(values) / len(values)

    def save(study, trial):
        store.write_json(live_path, dict(repetition=repetition, model=name, trials=[record(t) for t in study.trials]))

    started = time.perf_counter()
    study.optimize(objective, n_trials=len(replay) if replay is not None else config['search_budget'], timeout=None if replay is not None else config['timeout_seconds'], callbacks=[save], catch=(FitRejected,), gc_after_trial=True)
    complete = [trial for trial in study.trials if trial.state == optuna.trial.TrialState.COMPLETE]
    if not complete:
        raise FitRejected(f'Ningún ensayo válido para {name}. Revisa convergencia y tamaño de datos.')
    best = study.best_trial
    return best.user_attrs['parameters'], [record(t) for t in study.trials], dict(completed=len(complete), pruned=sum(t.state == optuna.trial.TrialState.PRUNED for t in study.trials), failed=sum(t.state == optuna.trial.TrialState.FAIL for t in study.trials), seconds=time.perf_counter() - started, stop='Presupuesto de ensayos' if len(study.trials) >= config['search_budget'] else 'Tiempo máximo entre ensayos', best_trial=best.number)


def record(trial):
    return dict(trial=trial.number, state=trial.state.name, parameters=trial.user_attrs.get('parameters', {}), search_parameters=trial.params, cv_score=trial.value if trial.state == optuna.trial.TrialState.COMPLETE else None, fold_scores=trial.user_attrs.get('fold_scores', []), seconds=trial.duration.total_seconds() if trial.duration else 0.0)
