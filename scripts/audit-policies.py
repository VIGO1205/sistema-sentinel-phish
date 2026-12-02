"""Evaluate frozen policy v2 through FastAPI without changing the active model."""
import argparse
import getpass
import io
import json
import os
from pathlib import Path
import sys
import time
import zipfile
import requests


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://localhost:8000')
    parser.add_argument('--email', default='admin@admin.com')
    parser.add_argument('--run-id')
    parser.add_argument('--participants', type=int, default=12)
    parser.add_argument('--repetitions', type=int, default=3)
    parser.add_argument('--seed', type=int, default=9001)
    parser.add_argument('--simulation-id', help='Continúa una verificación ya iniciada.')
    parser.add_argument('--output', type=Path, default=Path('.local/policy-v2-qa'))
    args = parser.parse_args()
    session = requests.Session()
    password = os.environ.get('SENTINEL_SMOKE_PASSWORD') or getpass.getpass('Contraseña de Sentinel: ')

    def request(method, path, data=None, binary=False):
        response = session.request(method, args.url.rstrip('/') + '/api' + path, json=data, timeout=180)
        response.raise_for_status()
        return response.content if binary else response.json()

    request('POST', '/auth/login', dict(email=args.email, password=password))
    overview = request('GET', '/lab/overview')
    before = dict(campaigns=len(request('GET', '/campaigns')), participants=request('GET', '/participants?limit=1')['total'])
    active = overview['active']
    existing = request('GET', '/lab/simulations/' + args.simulation_id) if args.simulation_id else None
    run_id = existing['run_id'] if existing else args.run_id or (active or {}).get('run_id')
    if not run_id:
        raise RuntimeError('Indica un entrenamiento completado con --run-id o activa un modelo.')
    training = request('GET', '/lab/runs/' + run_id)
    config = dict(participants=args.participants, rounds=6, seed=args.seed, mechanism='heterogeneous', learning_rate=0.12, noise=0.08, repetitions=args.repetitions, all_mechanisms=True, include_legacy=True)
    job = existing or request('POST', f'/lab/runs/{run_id}/simulate', config)
    identifier = job['id']
    print('Evaluación', identifier, '· Modelo fijo', run_id, flush=True)
    last = None
    while True:
        state = request('GET', '/lab/simulations/' + identifier)
        marker = (state['status'], round(state['progress'], 1))
        if marker != last:
            print(state['status'], f'{state["progress"]:.0%}', state['message'], flush=True)
            last = marker
        if state['status'] == 'completed':
            break
        if state['status'] not in ('queued', 'running'):
            raise RuntimeError(state['message'])
        time.sleep(2)
    result = request('GET', f'/lab/simulations/{identifier}/results')
    assert result['policy_version'] == '2.0'
    assert result['model_sha256'] == training['model_sha256']
    assert len(result['policies']) == 5
    assert all(row['full_coverage_rate'] == 1 for row in result['coverage'] if row['policy'] in ('adaptive', 'coverage'))
    trace = request('GET', f'/lab/simulations/{identifier}/trace?participant_id=E0001&repetition=0&mechanism=heterogeneous')['rows']
    for policy in ('adaptive', 'coverage'):
        assert len({row['scenario'] for row in trace if row['policy'] == policy and row['round'] <= 5}) == 5
    archive = request('GET', f'/lab/simulations/{identifier}/download', binary=True)
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
        assert {'coverage.csv', 'conditions.csv', 'code/app/lab/policies.py'}.issubset(bundle.namelist())
    after = dict(campaigns=len(request('GET', '/campaigns')), participants=request('GET', '/participants?limit=1')['total'])
    assert before == after
    assert request('GET', '/lab/overview')['active'] == active
    assert request('GET', '/lab/runs/' + run_id)['model_sha256'] == training['model_sha256']
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    (output / 'evaluation.zip').write_bytes(archive)
    (output / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    evidence = dict(simulation_id=identifier, run_id=run_id, policy_version=result['policy_version'], profiles=result['profiles'], conditions=len(result['conditions']), policies=result['policies'], comparisons=result['comparisons'], coverage=result['coverage'], unchanged_counts=after, active_model_preserved=True)
    (output / 'verification.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(evidence, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
