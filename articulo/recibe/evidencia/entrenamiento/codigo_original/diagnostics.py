"""Descriptive diagnostics kept separate from model selection."""
import numpy as np
from .estimators import fit_candidate, probability, FitRejected
from .synthetic import generate
from .schemas import DatasetConfig
from .statistics import primary


def learning_curves(models, parameters, train, validation, config, seed, score, tick):
    rows = []
    for fraction in (0.4, 0.7, 1.0):
        if config['split'] == 'participants':
            groups = np.random.default_rng(seed).permutation(train.participant_id.unique())
            selected = groups[:max(8, int(len(groups) * fraction))]
            sample = train[train.participant_id.isin(selected)].reset_index(drop=True)
        else:
            rounds = sorted(train['round'].unique())
            selected = rounds[:max(2, int(len(rounds) * fraction))]
            sample = train[train['round'].isin(selected)].reset_index(drop=True)
        for name in models:
            tick()
            row = dict(model=name, fraction=fraction, rows=len(sample), participants=int(sample.participant_id.nunique()))
            try:
                model = models[name] if fraction == 1 else fit_candidate(name, sample, parameters[name], config, seed, tick)
                row.update(status='completed', train_score=primary(sample.error, probability(model, sample), config['primary_metric']), validation_score=primary(validation.error, probability(model, validation), config['primary_metric']), train_brier=score(sample.error, probability(model, sample))['brier'], validation_brier=score(validation.error, probability(model, validation))['brier'])
            except FitRejected as exc:
                row.update(status='unavailable', reason=str(exc))
            rows.append(row)
    return rows


def stress_tests(models, dataset_config, score, tick):
    rows = []
    seed = (dataset_config['seed'] + 7907) % (2**31 - 1)
    for mechanism in ('heterogeneous', 'nonlinear', 'shift'):
        for noise in sorted(set((dataset_config['noise'], min(0.3, dataset_config['noise'] + 0.1)))):
            # Independent latent people; the common seed pairs conditions.
            config = DatasetConfig(**{**dataset_config, 'seed': seed, 'mechanism': mechanism, 'noise': noise})
            frame = generate(config)
            for name, model in models.items():
                tick()
                rows.append(dict(model=name, mechanism=mechanism, noise=noise, seed=seed, rows=len(frame), **{k: v for k, v in score(frame.error, probability(model, frame)).items() if k != 'confusion_matrix'}))
    return rows


def segments(frame, p, score):
    result = []
    data = frame.copy()
    data['probability'] = p
    for keys, group in data.groupby(['scenario', 'difficulty', 'is_legitimate']):
        values = score(group.error, group.probability)
        result.append(dict(scenario=keys[0], difficulty=int(keys[1]), is_legitimate=bool(keys[2]), rows=len(group), observed_error=float(group.error.mean()), estimated_error=float(group.probability.mean()), brier=values['brier'], classification_error=1 - values['accuracy']))
    return result
