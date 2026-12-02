import io
import zipfile
import numpy as np
import pandas as pd
import pytest
from fastapi import HTTPException
from app.config import settings
from app.lab import store
from app.lab.schemas import DatasetConfig, TrainingConfig
from app.lab.synthetic import generate, FEATURES, history_features
from app.lab.data import create_dataset, load_dataset, describe
from app.lab.training import partition, folds, calibration_partition, run_training, MODEL_IDS
from app.lab.statistics import holm
from app.lab.engine import selected_model, rank, simulate
from app.lab.artifacts import bundle


@pytest.fixture(scope='module')
def laboratory(tmp_path_factory):
    cfg = settings()
    previous = cfg.lab_storage_dir
    cfg.lab_storage_dir = str(tmp_path_factory.mktemp('synthetic-lab'))
    yield
    cfg.lab_storage_dir = previous


def test_generator_is_reproducible_and_history_has_no_current_label():
    config = DatasetConfig(participants=60, rounds=8)
    frame = generate(config)
    pd.testing.assert_frame_equal(frame, generate(config))
    assert not frame.equals(generate(config.model_copy(update={'seed': 22})))
    assert len(frame) == 480 and frame.source.eq('synthetic').all()
    assert {'error', 'decision', 'participant_id', 'round'}.isdisjoint(FEATURES)
    assert not any(name in frame.columns for name in ('skill', 'affinity', 'password', 'email'))
    for _, person in frame.groupby('participant_id'):
        assert person.iloc[0].prior_error_rate == 0.5
        for index in range(1, len(person)):
            current, previous = person.iloc[index], person.iloc[:index]
            assert current.prior_count == len(previous)
            assert current.prior_error_rate == pytest.approx((previous.error.sum() + 1) / (len(previous) + 2))


@pytest.mark.parametrize('strategy', ['participants', 'temporal'])
def test_partitions_and_inner_folds_respect_generalization(strategy):
    frame = generate(DatasetConfig(participants=60, rounds=10))
    parts = partition(frame, strategy, 2026)
    assert set(parts[0]).isdisjoint(parts[1]) and set(parts[0]).isdisjoint(parts[2]) and set(parts[1]).isdisjoint(parts[2])
    assert set(np.concatenate(parts)) == set(range(len(frame)))
    train, validation, test = [frame.iloc[ix] for ix in parts]
    if strategy == 'participants':
        assert set(train.participant_id).isdisjoint(validation.participant_id)
        assert set(train.participant_id).isdisjoint(test.participant_id)
    else:
        assert train['round'].max() < validation['round'].min() <= validation['round'].max() < test['round'].min()
    for a, b in folds(train.reset_index(drop=True), strategy):
        left, right = train.iloc[a], train.iloc[b]
        if strategy == 'participants':
            assert set(left.participant_id).isdisjoint(right.participant_id)
        else:
            assert left['round'].max() < right['round'].min()
        x, y = calibration_partition(left.reset_index(drop=True), strategy, 2026)
        if strategy == 'participants':
            assert set(left.iloc[x].participant_id).isdisjoint(left.iloc[y].participant_id)
        else:
            assert left.iloc[x]['round'].max() < left.iloc[y]['round'].min()


def test_eda_and_checksum(laboratory):
    meta = create_dataset(DatasetConfig(participants=60, rounds=8), 'test')
    summary = describe(load_dataset(meta['id']))
    assert summary['rows'] == 480 and summary['missing'] == summary['duplicates'] == 0
    file = store.folder('datasets', meta['id']) / 'data.csv'
    file.write_text(file.read_text() + '\n')
    with pytest.raises(ValueError, match='checksum'):
        load_dataset(meta['id'])


@pytest.fixture(scope='module')
def trained(laboratory):
    dataset = create_dataset(DatasetConfig(name='Prueba automática aislada', participants=60, rounds=8, seed=808), 'test')
    identifier = store.new_id()
    store.write_json(store.folder('runs', identifier, create=True) / 'metadata.json', dict(id=identifier, created_at=store.timestamp(), dataset_id=dataset['id'], config=TrainingConfig(repetitions=1, search_budget=1, bootstrap_samples=100).model_dump(), status='running', source='synthetic'))
    run_training(identifier, lambda *_: None)
    store.update('runs', identifier, status='completed')
    return dataset, identifier, store.read_json(store.folder('runs', identifier) / 'results.json')


def test_all_five_models_and_frozen_validation_selection(trained):
    dataset, identifier, result = trained
    assert {row['model'] for row in result['summary']} == set(MODEL_IDS)
    assert result['champion'] == max(result['summary'], key=lambda row: row['validation_score'])['model']
    assert len(result['statistics']['comparisons']) == 10
    assert all(0 <= row['p_value'] <= row['p_holm'] <= 1 for row in result['statistics']['comparisons'])
    assert result['dataset_sha256'] == dataset['sha256']
    model, _ = selected_model(identifier)
    ranked = rank(model, [], 0.35)
    assert len(ranked) == 90 and all(0 <= row['probability_error'] <= 1 for row in ranked)
    assert all(ranked[i]['policy_score'] <= ranked[i + 1]['policy_score'] for i in range(89))
    assert len(result['importance']) == len(FEATURES)
    assert result['protocol_version'] == '2.0'
    assert len(result['test_statistics']['comparisons']) == 10
    assert result['reference']['eligible'] is False
    assert len(result['studies']) == 5
    assert all(row['completed'] >= 1 for row in result['studies'])
    assert all('std' in row for row in result['importance'])


def test_batched_predictions_preserve_fitted_model_risks_and_policy_choices(trained):
    from app.lab.synthetic import candidates
    from app.lab.training import probability
    dataset, identifier, _ = trained
    model, _ = selected_model(identifier)
    source = load_dataset(dataset['id'])
    history = source[source.participant_id == source.participant_id.iloc[0]].head(5).to_dict('records')
    features = pd.DataFrame([history_features(history, item) for item in candidates()])
    single = probability(model, features)
    batched = probability(model, pd.concat([features, features, features], ignore_index=True))[:len(features)]
    np.testing.assert_allclose(single, batched, atol=1e-12, rtol=1e-12)
    plain = rank(model, history)
    grouped = rank(model, history, risks=batched)
    assert [(r['scenario'], r['variant'], r['difficulty'], r['is_legitimate']) for r in plain] == [(r['scenario'], r['variant'], r['difficulty'], r['is_legitimate']) for r in grouped]


def test_temporal_training_five_models(laboratory):
    dataset = create_dataset(DatasetConfig(participants=60, rounds=10, seed=13), 'test')
    identifier = store.new_id()
    store.write_json(store.folder('runs', identifier, create=True) / 'metadata.json', dict(id=identifier, created_at=store.timestamp(), dataset_id=dataset['id'], config=TrainingConfig(split='temporal', repetitions=1, search_budget=1, bootstrap_samples=100).model_dump(), status='running'))
    run_training(identifier, lambda *_: None)
    result = store.read_json(store.folder('runs', identifier) / 'results.json')
    assert len(result['summary']) == 5
    manifest = pd.read_csv(store.folder('runs', identifier) / 'splits.csv')
    assert manifest[manifest.split == 'train'].last_round.max() < manifest[manifest.split == 'validation'].first_round.min()


def test_export_contains_computed_tables_figures_and_provenance(trained):
    _, identifier, result = trained
    with zipfile.ZipFile(io.BytesIO(bundle(identifier))) as archive:
        names = archive.namelist()
        assert len([name for name in names if name.startswith('tables/')]) == 6
        figures = [name for name in names if name.startswith('figures/')]
        assert len(figures) == 6
        assert all(archive.read(name).startswith(b'\x89PNG') for name in figures)
        assert 'experiment/splits.csv' in names
        assert 'code/app/lab/training.py' in names
        assert 'protocol.json' in names
        assert 'diagnostics/robustness.csv' in names
        assert 'experiment/optimization.sqlite3' in names
        assert 'experiment/cv-r0.csv' in names
        assert 'experiment/code-manifest.json' in names
        assert archive.read('code/app/lab/training.py') == (store.folder('runs', identifier) / 'code' / 'training.py').read_bytes()


def test_policy_comparison_uses_common_posttest_and_preserves_training(trained):
    dataset, run_id, _ = trained
    before = store.metadata('runs', run_id)['model_sha256']
    identifier = store.new_id()
    config = dict(participants=12, rounds=3, seed=88, mechanism='nonlinear', learning_rate=0.12, noise=0.08)
    store.write_json(store.folder('simulations', identifier, create=True) / 'metadata.json', dict(id=identifier, run_id=run_id, created_at=store.timestamp(), config=config, status='running'))
    simulate(identifier, lambda *_: None)
    result = store.read_json(store.folder('simulations', identifier) / 'results.json')
    posttest = pd.read_csv(store.folder('simulations', identifier) / 'post-test.csv')
    assert posttest.groupby('participant_id').pre_accuracy.nunique().eq(1).all()
    assert len(posttest) == 48 and len(result['comparisons']) == 3
    assert store.metadata('runs', run_id)['model_sha256'] == before
    assert {item['policy'] for item in result['policies']} == {'random', 'rules', 'coverage', 'adaptive'}


def test_no_policy_advantage_is_invented_when_learning_is_zero(trained):
    _, run_id, _ = trained
    identifier = store.new_id()
    config = dict(participants=12, rounds=3, seed=88, mechanism='nonlinear', learning_rate=0.0, noise=0.08)
    store.write_json(store.folder('simulations', identifier, create=True) / 'metadata.json', dict(id=identifier, run_id=run_id, created_at=store.timestamp(), config=config, status='running'))
    simulate(identifier, lambda *_: None)
    posttest = pd.read_csv(store.folder('simulations', identifier) / 'post-test.csv')
    assert posttest.groupby('participant_id').post_accuracy.nunique().eq(1).all()


def test_holm_and_path_restrictions(laboratory):
    assert holm([0.01, 0.04, 0.2]) == pytest.approx([0.03, 0.08, 0.2])
    with pytest.raises(HTTPException):
        store.folder('runs', '../../secrets')


def test_lab_api_auth_limits_and_campaign_isolation(admin, db, laboratory):
    from sqlalchemy import select, func
    from app.models import Participant, Campaign, Result
    counts = [db.scalar(select(func.count()).select_from(model)) for model in (Participant, Campaign, Result)]
    response = admin.post('/api/lab/datasets', json={'name': 'Dataset API aislado', 'participants': 60, 'rounds': 8})
    assert response.status_code == 201, response.text
    identifier = response.json()['id']
    assert admin.get(f'/api/lab/datasets/{identifier}/eda').status_code == 200
    assert admin.get(f'/api/lab/datasets/{identifier}/partitions?split=temporal').status_code == 200
    assert len(admin.get(f'/api/lab/datasets/{identifier}/participants').json()) == 60
    assert admin.post('/api/lab/datasets', json={'participants': 100000}).status_code == 422
    assert admin.post('/api/lab/recommend', json={'dataset_id': identifier, 'participant_id': 'S00001'}).status_code == 409
    assert counts == [db.scalar(select(func.count()).select_from(model)) for model in (Participant, Campaign, Result)]
    cookies = dict(admin.cookies)
    admin.cookies.clear()
    assert admin.get('/api/lab/overview').status_code == 401
    admin.cookies.update(cookies)


def test_streamlit_six_phases_render_without_exceptions(trained):
    import sys
    from pathlib import Path
    AppTest = pytest.importorskip('streamlit.testing.v1', reason='La prueba de interfaz requiere el entorno de desarrollo con Streamlit.').AppTest
    from app.lab.training import CATALOG
    dataset, identifier, result = trained
    ui = Path(__file__).resolve().parents[2] / 'lab_ui'
    sys.path.insert(0, str(ui))

    class LocalApi:
        def get(self, path):
            if path == '/lab/overview':
                run = {**store.metadata('runs', identifier), 'name': dataset['name']}
                return dict(datasets=[dataset], runs=[run], simulations=[], active=dict(run_id=identifier, label=result['champion_label']), models=[dict(id=key, **value) for key, value in CATALOG.items()])
            if path.endswith('/eda'):
                from app.lab.interpretations import dataset_notes
                eda=describe(load_dataset(dataset['id']))
                return {**eda, 'interpretations':dataset_notes(eda)}
            if '/partitions?' in path:
                frame = load_dataset(dataset['id'])
                parts = partition(frame, path.split('split=')[1], dataset['config']['seed'])
                return dict(parts=[dict(split=name, rows=len(ix)) for name, ix in zip(('train', 'validation', 'test'), parts)], features=FEATURES, excluded=['participant_id', 'decision', 'error'], note='Sin fuga del objetivo')
            if path.endswith('/results'):
                from app.lab.interpretations import training_notes
                return {**result,'interpretations':training_notes(result)}
            if path.endswith('/participants'):
                return load_dataset(dataset['id']).groupby('participant_id').agg(practices=('error', 'size'), errors=('error', 'sum')).reset_index().to_dict('records')
            raise AssertionError('Unexpected API request ' + path)

    at = AppTest.from_file(ui / 'app.py', default_timeout=30)
    at.session_state['api_client'] = LocalApi()
    at.run()
    assert not at.exception, [item.value for item in at.exception]
    phases = list(at.sidebar.radio[0].options)
    for phase in phases[1:]:
        at.sidebar.radio[0].set_value(phase).run()
        assert not at.exception, [item.value for item in at.exception]
    assert any(item.value == 'Modelo activo y simulación' for item in at.title)
    at.sidebar.toggle[0].set_value(True).run()
    assert not at.exception


def test_streamlit_login_without_shared_cookie(monkeypatch):
    import sys
    from pathlib import Path
    AppTest = pytest.importorskip('streamlit.testing.v1').AppTest
    ui = Path(__file__).resolve().parents[2] / 'lab_ui'
    sys.path.insert(0, str(ui))
    from client import Client, ApiError
    assert not Client(object()).session.cookies
    assert not Client('invalid-cookie').session.cookies

    def unauthenticated(*args):
        raise ApiError('Sesión no disponible', 401)

    monkeypatch.setattr(Client, 'get', unauthenticated)
    at = AppTest.from_file(ui / 'app.py', default_timeout=15).run()
    assert not at.exception, [item.value for item in at.exception]
    assert [item.label for item in at.text_input] == ['Correo electrónico', 'Contraseña']


def test_protocol_exact_group_split_and_temporal_rounding():
    frame = generate(DatasetConfig(participants=160, rounds=20))
    for strategy in ('participants', 'temporal'):
        sizes = [len(ix) for ix in partition(frame, strategy, 2026)]
        assert sizes == [2240, 480, 480]
    defaults = TrainingConfig()
    assert defaults.primary_metric == 'brier' and defaults.search_budget > 6


def test_optuna_persistence_and_archived_trial_replay(tmp_path):
    from app.lab.optimization import tune
    frame = generate(DatasetConfig(participants=60, rounds=8))
    train = frame.iloc[partition(frame, 'participants', 2026)[0]].reset_index(drop=True)
    config = TrainingConfig(search_budget=6, repetitions=1, timeout_seconds=60).model_dump()
    first, second = tmp_path / 'first', tmp_path / 'second'
    first.mkdir()
    second.mkdir()
    params, records, stats = tune('logistic', train, config, 2026, lambda *_: None, first, 0)
    assert (first / 'optimization.sqlite3').is_file()
    assert len(records) == 6 and stats['completed'] > 0
    assert records[0]['parameters']['C'] == 1.0
    assert all(row['cv_score'] is None or -1 <= row['cv_score'] <= 0 for row in records)
    store.write_json(second / 'replay-searches.json', [dict(model='logistic', repetition=0, **r) for r in records])
    again, replayed, _ = tune('logistic', train, config, 2026, lambda *_: None, second, 0)
    assert params == again
    assert [r['state'] for r in records] == [r['state'] for r in replayed]
    assert [r['cv_score'] for r in records] == pytest.approx([r['cv_score'] for r in replayed])


@pytest.mark.parametrize('strategy', ['participants', 'temporal'])
def test_stacking_oof_never_predicts_fitted_groups_or_future_rounds(monkeypatch, strategy):
    from app.lab import estimators
    frame = generate(DatasetConfig(participants=60, rounds=8))
    fit_original, probability_original = estimators.fit_base, estimators.probability
    fitted, checked = {}, []

    def fit(name, data, *args):
        model = fit_original(name, data, *args)
        fitted[id(model)] = data.copy()
        return model

    def predict(model, data):
        previous = fitted[id(model)]
        if strategy == 'participants':
            assert set(previous.participant_id).isdisjoint(data.participant_id)
        else:
            assert previous['round'].max() < data['round'].min()
        checked.append(True)
        return probability_original(model, data)

    monkeypatch.setattr(estimators, 'fit_base', fit)
    monkeypatch.setattr(estimators, 'probability', predict)
    params = dict(base={'forest': dict(max_depth=3, min_samples_leaf=6, n_estimators=50), 'svm': dict(C=1, gamma='scale')}, C=1)
    estimators.fit_candidate('stacking', frame, params, TrainingConfig(split=strategy).model_dump(), 2026)
    assert checked


def test_reference_learning_and_sensitivity_are_computed(trained):
    dataset, identifier, result = trained
    frame = load_dataset(dataset['id'])
    train_ix, val_ix, test_ix = partition(frame, 'participants', dataset['config']['seed'])
    expected = frame.iloc[train_ix].error.mean()
    reference = result['reference']['repetitions'][0]
    assert reference['probability_error'] == pytest.approx(expected)
    assert reference['test']['brier'] == pytest.approx(np.mean((frame.iloc[test_ix].error - expected) ** 2))
    assert len(result['learning_curves']) == 15
    assert {r['fraction'] for r in result['learning_curves']} == {0.4, 0.7, 1.0}
    assert len(result['robustness']) == 30
    assert len({r['seed'] for r in result['robustness']}) == 1
    assert sum(r['rows'] for r in result['segments']) == len(test_ix)
    for r in result['segments']:
        assert 0 <= r['classification_error'] <= 1 and 0 <= r['estimated_error'] <= 1


def test_flipping_only_test_labels_cannot_change_winner_or_search(trained):
    original_dataset, _, original = trained
    dataset = create_dataset(DatasetConfig(**original_dataset['config']), 'test-counterfactual')
    path = store.folder('datasets', dataset['id'])
    frame = load_dataset(dataset['id'])
    test_ix = partition(frame, 'participants', dataset['config']['seed'])[2]
    frame.loc[test_ix, 'error'] = 1 - frame.loc[test_ix, 'error']
    frame.to_csv(path / 'data.csv', index=False, float_format='%.12g', lineterminator='\n')
    store.update('datasets', dataset['id'], sha256=store.checksum(path / 'data.csv'))
    identifier = store.new_id()
    config = {**original['config'], 'learning_curves': False, 'robustness': False}
    store.write_json(store.folder('runs', identifier, create=True) / 'metadata.json', dict(id=identifier, dataset_id=dataset['id'], config=config, status='running'))
    run_training(identifier, lambda *_: None)
    changed = store.read_json(store.folder('runs', identifier) / 'results.json')
    assert changed['champion'] == original['champion']
    for left, right in zip(original['repetitions'], changed['repetitions']):
        assert left['parameters'] == right['parameters']
        assert left['validation_score'] == pytest.approx(right['validation_score'])
    assert original['searches'] and [r['parameters'] for r in original['searches']] == [r['parameters'] for r in changed['searches']]


def test_interpretations_use_actual_values_and_preserve_uncertainty(trained):
    from app.lab.interpretations import dataset_notes, training_notes, policy_notes
    dataset, _, result = trained
    eda = describe(load_dataset(dataset['id']))
    notes = dataset_notes(eda)
    assert notes['summary']['evidence']['rows'] == 480
    assert notes['summary']['evidence']['participants'] == 60
    interpreted = training_notes(result)
    winner = next(row for row in result['summary'] if row['model'] == result['champion'])
    assert interpreted['comparison']['evidence']['test_brier'] == winner['test']['brier']
    assert interpreted['confusion']['evidence']['matrix'] == next(row for row in result['repetitions'] if row['model'] == result['champion'])['test']['confusion_matrix']
    policies = dict(config={'participants':24},policies=[dict(policy='adaptive',pre_accuracy=.5,post_accuracy=.52,gain=.02)],comparisons=[dict(baseline='random',difference=-.01,ci_low=-.03,ci_high=.01)])
    text = policy_notes(policies)['comparisons']
    assert 'incluye cero' in text['observation'] and 'favorece descriptivamente a la referencia' in text['observation']
    assert 'no demuestra equivalencia' in text['limitation']


@pytest.fixture(scope='module')
def unified_study(trained):
    dataset, run_id, training = trained
    identifier = store.new_id()
    config = dict(participants=12,rounds=6,seed=19001,mechanism='heterogeneous',learning_rate=.12,noise=.08,repetitions=1,all_mechanisms=False,include_legacy=True)
    store.write_json(store.folder('simulations',identifier,create=True)/'metadata.json',dict(id=identifier,run_id=run_id,created_at=store.timestamp(),config=config,status='running'))
    simulate(identifier,lambda *_:None)
    store.update('simulations',identifier,status='completed')
    return run_id,identifier


def test_unified_package_integrity_coverage_and_interpretations(unified_study):
    import hashlib,json
    from app.lab.scientific_report import unified_bundle
    run_id, simulation_id = unified_study
    blob = unified_bundle(run_id,simulation_id)
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        manifest=json.loads(archive.read('manifiesto_sha256.json'))
        assert manifest['run_id']==run_id and manifest['simulation_id']==simulation_id
        assert manifest['figure_count']>=25 and manifest['table_count']>=30
        assert all(hashlib.sha256(archive.read(name)).hexdigest()==row['sha256'] for name,row in manifest['files'].items())
        assert archive.read('informe_interpretado.pdf').startswith(b'%PDF')
        assets=json.loads(archive.read('indice_salidas.json'))
        assert all(a['interpretation']['observation'] and a['interpretation']['interpretation'] and a['interpretation']['limitation'] for a in assets)
        assert all(a['path'] in archive.namelist() for a in assets)
        assert all(a['vector_path'] in archive.namelist() for a in assets if a['kind']=='figure')
        assert json.loads(archive.read('auditoria.json'))['passed'] is True
        assert 'reproducibilidad/entrenamiento_original.zip' in archive.namelist()
    assert unified_bundle(run_id,simulation_id)==blob


def test_unified_export_rejects_unlinked_evaluation(admin,unified_study):
    from copy import deepcopy
    run_id,simulation_id=unified_study
    wrong=store.new_id()
    meta=deepcopy(store.metadata('simulations',simulation_id));meta['id']=wrong
    result=deepcopy(store.read_json(store.folder('simulations',simulation_id)/'results.json'));result['run_id']=store.new_id()
    folder=store.folder('simulations',wrong,create=True)
    store.write_json(folder/'metadata.json',meta);store.write_json(folder/'results.json',result)
    response=admin.get(f'/api/lab/runs/{run_id}/scientific-package?simulation_id={wrong}')
    assert response.status_code==409 and 'pertenece' in response.json()['detail']
