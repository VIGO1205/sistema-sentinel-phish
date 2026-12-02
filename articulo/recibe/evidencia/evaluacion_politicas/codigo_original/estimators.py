"""Leakage-safe estimators. A hybrid trial validates its entire fitting pipeline."""
import warnings
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.frozen import FrozenEstimator
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from .synthetic import FEATURES, NUMERIC, CATEGORICAL


class FitRejected(ValueError):
    """An invalid or unconverged trial must not become the winning model."""


def partition(frame, strategy, seed):
    if strategy == 'participants':
        # Integer counts avoid floating-point ceil turning 30% of 160 into 49.
        total = frame.participant_id.nunique()
        remainder = total - int(total * 0.7)
        train, remaining = next(GroupShuffleSplit(n_splits=1, test_size=remainder, random_state=seed).split(frame, groups=frame.participant_id))
        second = frame.iloc[remaining]
        val, test = next(GroupShuffleSplit(n_splits=1, test_size=remainder - remainder // 2, random_state=seed + 1).split(second, groups=second.participant_id))
        return train, remaining[val], remaining[test]
    rounds = sorted(frame['round'].unique())
    first = max(4, int(len(rounds) * 0.7))
    second = min(len(rounds) - 1, first + max(1, round(len(rounds) * 0.15)))
    return tuple(np.flatnonzero(frame['round'].isin(values)) for values in (rounds[:first], rounds[first:second], rounds[second:]))


def folds(frame, strategy, minimum_rounds=2):
    if strategy == 'participants':
        if frame.participant_id.nunique() < 3:
            raise FitRejected('Se necesitan al menos tres grupos para validación cruzada.')
        return list(GroupKFold(n_splits=3).split(frame, frame.error, frame.participant_id))
    rounds = sorted(frame['round'].unique())
    return [(np.flatnonzero(frame['round'] < value), np.flatnonzero(frame['round'] == value)) for value in rounds[minimum_rounds:][-3:]]


def calibration_partition(frame, strategy, seed):
    if strategy == 'participants':
        return next(GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=seed + 71).split(frame, groups=frame.participant_id))
    last = frame['round'].max()
    return np.flatnonzero(frame['round'] < last), np.flatnonzero(frame['round'] == last)


def preprocessing():
    return ColumnTransformer([('numeric', StandardScaler(), NUMERIC), ('category', OneHotEncoder(handle_unknown='ignore', sparse_output=False), CATEGORICAL)])


def fit_base(kind, frame, params, strategy, seed, controls=None):
    controls = controls or {}
    if frame.error.nunique() < 2:
        raise FitRejected('La partición de entrenamiento necesita ambas clases.')
    with warnings.catch_warnings():
        warnings.simplefilter('error', ConvergenceWarning)
        try:
            if kind == 'logistic':
                estimator = LogisticRegression(C=params['C'], max_iter=controls.get('max_iter', 2000), random_state=seed)
                return make_pipeline(preprocessing(), estimator).fit(frame[FEATURES], frame.error)
            if kind == 'forest':
                estimator = RandomForestClassifier(n_estimators=params.get('n_estimators', 100), max_depth=params['max_depth'], min_samples_leaf=params['min_samples_leaf'], max_features=params.get('max_features', 0.8), n_jobs=1, random_state=seed)
                return make_pipeline(preprocessing(), estimator).fit(frame[FEATURES], frame.error)
            fit, calibration = calibration_partition(frame, strategy, seed)
            if not len(fit) or not len(calibration) or any(frame.iloc[ix].error.nunique() < 2 for ix in (fit, calibration)):
                raise FitRejected('La calibración de SVM necesita ambas clases en grupos o rondas separados.')
            estimator = make_pipeline(preprocessing(), SVC(C=params['C'], gamma=params['gamma'], max_iter=controls.get('svm_max_iter', 50000), random_state=seed, cache_size=256))
            estimator.fit(frame.iloc[fit][FEATURES], frame.iloc[fit].error)
            return CalibratedClassifierCV(FrozenEstimator(estimator), method='sigmoid').fit(frame.iloc[calibration][FEATURES], frame.iloc[calibration].error)
        except ConvergenceWarning as exc:
            raise FitRejected('No convergió dentro del límite de iteraciones.') from exc


def probability(model, frame):
    return np.asarray(model.predict_proba(frame[FEATURES]))[:, 1]


class HybridModel:
    def __init__(self, models, weights=None, meta=None):
        self.models, self.weights, self.meta = models, weights, meta

    def predict_proba(self, frame):
        matrix = np.column_stack([probability(model, frame) for model in self.models])
        p = self.meta.predict_proba(matrix)[:, 1] if self.meta is not None else np.average(matrix, axis=1, weights=self.weights)
        return np.column_stack([1 - p, p])

    def predict(self, frame):
        return (self.predict_proba(frame)[:, 1] >= 0.5).astype(int)


def fit_candidate(kind, frame, params, config, seed, tick=lambda: None):
    strategy = config['split']
    if kind in ('logistic', 'forest', 'svm'):
        return fit_base(kind, frame, params, strategy, seed, config)
    names = ['logistic', 'forest', 'svm'] if kind == 'voting' else ['forest', 'svm']
    bases = {}
    for name in names:
        tick()
        bases[name] = fit_base(name, frame, params['base'][name], strategy, seed, config)
    if kind == 'voting':
        return HybridModel(list(bases.values()), weights=params['weights'])
    # Base hyperparameters are fixed for this trial. Neither this OOF fold nor
    # its preprocessing consults held-out labels to select a base configuration.
    oof = np.full((len(frame), 2), np.nan)
    for left, right in folds(frame, strategy):
        for column, name in enumerate(names):
            tick()
            model = fit_base(name, frame.iloc[left], params['base'][name], strategy, seed, config)
            oof[right, column] = probability(model, frame.iloc[right])
    available = np.isfinite(oof).all(axis=1)
    if not available.any() or frame.loc[available, 'error'].nunique() < 2:
        raise FitRejected('Stacking necesita más rondas o participantes para generar OOF con ambas clases.')
    with warnings.catch_warnings():
        warnings.simplefilter('error', ConvergenceWarning)
        try:
            meta = LogisticRegression(C=params['C'], max_iter=config['max_iter'], random_state=seed).fit(oof[available], frame.loc[available, 'error'])
        except ConvergenceWarning as exc:
            raise FitRejected('El combinador de Stacking no convergió.') from exc
    return HybridModel(list(bases.values()), meta=meta)
