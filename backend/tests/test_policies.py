import numpy as np
import pandas as pd
import pytest
from app.config import settings
from app.lab import engine, store
from app.lab.schemas import SimulationConfig
from app.lab.synthetic import SCENARIO_IDS, candidates
from app.lab.policies import rank, level_for


class ConstantRisk:
    def predict_proba(self, frame):
        return np.tile([0.5, 0.5], (len(frame), 1))


class DocumentBias:
    def predict_proba(self, frame):
        p = np.where(frame.scenario.eq('document'), 0.35, 0.9)
        return np.column_stack([1 - p, p])


@pytest.mark.parametrize('model', [ConstantRisk(), DocumentBias(), None])
def test_all_topics_precede_reinforcement_and_exposure_stays_bounded(model):
    history = []
    for number in range(30):
        choice = rank(model, history)[0]
        if number < 5:
            assert choice['scenario'] not in {row['scenario'] for row in history}
            assert choice['difficulty'] == 1
        history.append({**choice, 'error': int(number % 3 == 0)})
        counts = [sum(row['scenario'] == scenario for row in history) for scenario in SCENARIO_IDS]
        assert max(counts) - min(counts) <= 2
        assert 1 <= choice['difficulty'] <= 3
        controls = sum(row['is_legitimate'] for row in history)
        assert controls == round(len(history) * 0.3)
    assert {row['scenario'] for row in history[:5]} == set(SCENARIO_IDS)


def test_progression_requires_successes_and_recovers_after_error():
    scenario = SCENARIO_IDS[0]
    history = []
    assert level_for(history, scenario) == 1
    for error, level, expected in [(0, 1, 1), (0, 1, 2), (0, 2, 2), (0, 2, 3), (1, 3, 2), (1, 2, 1), (1, 1, 1)]:
        history.append(dict(scenario=scenario, error=error, difficulty=level))
        assert level_for(history, scenario) == expected


def test_no_ml_reference_is_the_exact_constant_risk_ablation():
    history = [{**next(item for item in candidates() if item['scenario'] == scenario), 'error': int(index == 2)} for index, scenario in enumerate(SCENARIO_IDS)]
    keys = ('scenario', 'variant', 'difficulty', 'is_legitimate')
    with_model = rank(ConstantRisk(), history)
    without_model = rank(None, history)
    assert [[row[k] for k in keys] for row in with_model] == [[row[k] for k in keys] for row in without_model]
    assert with_model[0]['scenario'] == SCENARIO_IDS[2]
    assert without_model[0]['phase'] == 'reinforcement'
    assert all(row['probability_error'] is None for row in without_model)


@pytest.fixture
def simulation(tmp_path, monkeypatch):
    monkeypatch.setattr(settings(), 'lab_storage_dir', str(tmp_path))
    model = DocumentBias()
    training = dict(id=store.new_id(), champion_label='Modelo congelado de prueba', model_sha256='unchanged-test-checksum')
    monkeypatch.setattr(engine, 'selected_model', lambda *_: (model, training))

    def run(**changes):
        config = SimulationConfig(participants=12, rounds=6, **changes).model_dump()
        identifier = store.new_id()
        path = store.folder('simulations', identifier, create=True)
        store.write_json(path / 'metadata.json', dict(id=identifier, run_id=training['id'], created_at=store.timestamp(), config=config, status='running'))
        engine.simulate(identifier, lambda *_: None)
        store.update('simulations', identifier, status='completed')
        return identifier, store.read_json(path / 'results.json'), pd.read_csv(path / 'interactions.csv'), pd.read_csv(path / 'post-test.csv')
    return run


def test_multi_condition_pairing_coverage_and_zero_learning_control(simulation):
    identifier, result, trace, post = simulation(repetitions=2, all_mechanisms=True, include_legacy=True, learning_rate=0)
    assert len(result['policies']) == 5 and len(result['comparisons']) == 4
    assert result['profiles'] == 24 and result['evaluations'] == 72
    assert len(result['conditions']) == 6
    keys = ['repetition', 'mechanism', 'participant_id']
    assert post.groupby(keys).pre_accuracy.nunique().eq(1).all()
    assert post.groupby(keys).post_accuracy.nunique().eq(1).all()
    assert all(row['difference'] == 0 and row['p_holm'] == 1 and row['profiles'] == 24 for row in result['comparisons'])
    for policy in ('adaptive', 'coverage'):
        seen = trace[(trace.policy == policy) & (trace['round'] <= 5)].groupby(keys).scenario.nunique()
        assert seen.eq(5).all()
    assert len(trace) == 2 * 3 * 12 * 5 * 6
    assert result['model_sha256'] == 'unchanged-test-checksum'
    assert (store.folder('simulations', identifier) / 'code' / 'policies.py').exists()
    assert {row['seed'] for row in result['conditions']} == {8128, 9137}


def test_batching_preserves_sequential_reference_decisions_and_outcomes(simulation):
    import hashlib
    _, _, trace, post = simulation(seed=9001, repetitions=2, all_mechanisms=True, include_legacy=True)
    def checksum(frame, interaction=False):
        keys = ['repetition', 'mechanism', 'participant_id', 'policy'] + (['round'] if interaction else [])
        canonical = frame.sort_values(keys).reset_index(drop=True).to_json(orient='records')
        return hashlib.sha256(canonical.encode()).hexdigest()
    # Golden values captured from the sequential v2 implementation before the
    # batching change; includes risks, choices, errors and paired post-tests.
    assert checksum(trace, True) == '9b883a5dc1cad059c28a8e5fe7b5f2bee4a2f44ba86612d80e2b3b0e38db59e6'
    assert checksum(post) == '45511c9781f686258c4a93ae61530b93cbaa4201b933be634c7ce102ee6b18af'


def test_conditions_are_reproducible_and_model_is_not_refitted(simulation):
    _, result, trace, post = simulation(seed=9001)
    _, again, repeated_trace, repeated_post = simulation(seed=9001)
    pd.testing.assert_frame_equal(trace, repeated_trace)
    pd.testing.assert_frame_equal(post, repeated_post)
    assert result['comparisons'] == again['comparisons']
    assert set(trace.policy) == {'adaptive', 'coverage', 'random', 'rules'}


def test_trace_and_export_api_validate_profiles_and_include_frozen_source(admin, simulation):
    import io
    import zipfile
    identifier, _, _, _ = simulation()
    response = admin.get(f'/api/lab/simulations/{identifier}/trace?participant_id=E0001')
    assert response.status_code == 200, response.text
    assert len(response.json()['rows']) == 24
    assert admin.get(f'/api/lab/simulations/{identifier}/trace?participant_id=E9999').status_code == 404
    assert admin.get(f'/api/lab/simulations/{identifier}/trace?repetition=9').status_code == 422
    exported = admin.get(f'/api/lab/simulations/{identifier}/download')
    assert exported.status_code == 200
    with zipfile.ZipFile(io.BytesIO(exported.content)) as archive:
        assert 'coverage.csv' in archive.namelist()
        assert archive.read('code/app/lab/policies.py') == (store.folder('simulations', identifier) / 'code' / 'policies.py').read_bytes()


def test_completed_simulation_renders_coverage_trace_and_both_themes(simulation):
    import sys
    import json
    from pathlib import Path
    AppTest = pytest.importorskip('streamlit.testing.v1').AppTest
    identifier, result, trace, _ = simulation()
    metadata = store.metadata('simulations', identifier)
    run = dict(id=result['run_id'], name='Evaluación de estrategias', created_at=store.timestamp(), status='completed', champion_label=result['model'])
    ui = Path(__file__).resolve().parents[2] / 'lab_ui'
    sys.path.insert(0, str(ui))

    class LocalApi:
        def get(self, path):
            if path == '/lab/overview':
                return dict(datasets=[], runs=[run], simulations=[metadata], active=None)
            if '/trace?' in path:
                # All result tabs execute during a rerun; the default trace is E0001.
                return dict(rows=json.loads(trace[trace.participant_id == 'E0001'].to_json(orient='records')))
            if path.endswith('/results'):
                from app.lab.interpretations import policy_notes
                return {**result,'interpretations':policy_notes(result)}
            if path == '/lab/simulations/' + identifier:
                return metadata
            raise AssertionError(path)

    at = AppTest.from_file(ui / 'app.py', default_timeout=30)
    at.session_state['api_client'] = LocalApi()
    at.session_state['phase'] = '06 · Despliegue'
    at.run()
    assert not at.exception, [item.value for item in at.exception]
    at.sidebar.toggle[0].set_value(True).run()
    assert not at.exception, [item.value for item in at.exception]
