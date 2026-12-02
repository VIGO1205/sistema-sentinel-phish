import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, spearmanr
from . import store
from .synthetic import generate, VERSION, FEATURES, NUMERIC, CATEGORICAL, DICTIONARY, ASSUMPTIONS


def create_dataset(config, actor):
    identifier = store.new_id()
    path = store.folder('datasets', identifier, create=True)
    frame = generate(config)
    frame.to_csv(path / 'data.csv', index=False, float_format='%.12g', lineterminator='\n')
    meta = dict(id=identifier, name=config.name, created_at=store.timestamp(), actor=actor, source='synthetic', generator_version=VERSION, config=config.model_dump(), rows=len(frame), participants=config.participants, error_rate=float(frame.error.mean()), sha256=store.checksum(path / 'data.csv'), assumptions=ASSUMPTIONS, dictionary=DICTIONARY, features=FEATURES)
    store.write_json(path / 'metadata.json', meta)
    return meta


def load_dataset(identifier):
    path = store.folder('datasets', identifier)
    meta = store.metadata('datasets', identifier)
    if store.checksum(path / 'data.csv') != meta['sha256']:
        raise ValueError('El checksum del dataset cambió. Genera una nueva versión.')
    return pd.read_csv(path / 'data.csv')


def describe(frame):
    columns = NUMERIC + ['error']
    numeric = frame[columns]
    matrix = numeric.corr(method='spearman').fillna(0)
    correlations = []
    for name in NUMERIC:
        if frame[name].nunique() < 2:
            correlations.append(dict(variable=name, rho=0.0, p_value=None))
        else:
            stat = spearmanr(frame[name], frame.error)
            correlations.append(dict(variable=name, rho=float(stat.statistic), p_value=float(stat.pvalue)))
    associations = []
    for name in CATEGORICAL:
        table = pd.crosstab(frame[name], frame.error)
        if min(table.shape) < 2:
            associations.append(dict(variable=name, cramers_v=0.0, p_value=None))
            continue
        chi, p, _, expected = chi2_contingency(table)
        associations.append(dict(variable=name, cramers_v=float(np.sqrt(chi / (table.values.sum() * (min(table.shape) - 1)))), p_value=float(p), minimum_expected=float(expected.min())))
    summary = frame.groupby(['scenario', 'difficulty', 'is_legitimate'], observed=True).agg(rows=('error', 'size'), error_rate=('error', 'mean')).reset_index()
    return dict(rows=len(frame), participants=frame.participant_id.nunique(), missing=int(frame.isna().sum().sum()), duplicates=int(frame.duplicated(['participant_id', 'round']).sum()), target_counts={str(k): int(v) for k, v in frame.error.value_counts().items()}, statistics=numeric.describe().fillna(0).reset_index(names='statistic').to_dict('records'), correlation=matrix.to_dict(), target_correlations=correlations, associations=associations, groups=summary.to_dict('records'), rounds=frame.groupby('round').agg(error_rate=('error', 'mean'), rows=('error', 'size')).reset_index().to_dict('records'), preview=frame.head(100).to_dict('records'), note='EDA descriptivo del dataset sintético completo. Los predictores están predefinidos; no se seleccionan variables usando la prueba. Los p-valores del EDA no corrigen dependencia longitudinal y son solo exploratorios; correlación no implica causalidad.')
