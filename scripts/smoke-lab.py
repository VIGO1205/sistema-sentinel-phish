"""Exercise the deployed lab over HTTP, preserving existing campaign records."""
import argparse
import getpass
import io
import json
import os
import sys
import time
import zipfile
from pathlib import Path
import requests


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://localhost:8000')
    parser.add_argument('--email', default='admin@admin.com')
    parser.add_argument('--output', type=Path, default=Path('.local/lab-qa'))
    parser.add_argument('--quick', action='store_true', help='Una réplica y dos ensayos por modelo para verificar el circuito.')
    parser.add_argument('--dataset-id', help='Usa un dataset sintético existente para un entrenamiento nuevo.')
    parser.add_argument('--run-id', help='Continúa la verificación de un entrenamiento existente, sin duplicar datos.')
    args = parser.parse_args()
    password = os.environ.get('SENTINEL_SMOKE_PASSWORD') or getpass.getpass('Contraseña de Sentinel: ')
    session = requests.Session()

    def request(method, path, data=None, binary=False):
        response = session.request(method, args.url.rstrip('/') + '/api' + path, json=data, timeout=180)
        response.raise_for_status()
        return response.content if binary else response.json()

    def poll(kind, identifier):
        deadline = time.monotonic() + 900
        last = None
        while time.monotonic() < deadline:
            meta = request('GET', f'/lab/{kind}/{identifier}')
            key = (meta['status'], meta['message'])
            if key != last:
                print(meta['status'], meta['progress'], meta['message'], flush=True)
                last = key
            if meta['status'] == 'completed':
                return meta
            if meta['status'] not in ('queued', 'running'):
                raise RuntimeError(meta['message'])
            time.sleep(1)
        raise TimeoutError('El experimento continúa. Consulta su estado desde el laboratorio.')

    request('POST', '/auth/login', dict(email=args.email, password=password))
    before = dict(campaigns=len(request('GET', '/campaigns')), participants=request('GET', '/participants?limit=1')['total'])
    previous_active = request('GET', '/lab/overview')['active']
    run = request('GET', '/lab/runs/' + args.run_id) if args.run_id else None
    dataset = request('GET', '/lab/datasets/' + (run['dataset_id'] if run else args.dataset_id)) if run or args.dataset_id else request('POST', '/lab/datasets', dict(name='Protocolo 2.0 · Verificación Docker', participants=160, rounds=10, seed=2026, mechanism='heterogeneous', legitimate_ratio=0.3, noise=0.08, learning_rate=0.12))
    assert dataset['rows'] == 1600
    assert request('GET', f'/lab/datasets/{dataset["id"]}/eda')['missing'] == 0
    preview = request('GET', f'/lab/datasets/{dataset["id"]}/partitions?split=participants')
    assert [row['rows'] for row in preview['parts']] == [1120, 240, 240]
    run = run or request('POST', f'/lab/datasets/{dataset["id"]}/train', dict(split='participants', repetitions=1 if args.quick else 3, search_budget=2 if args.quick else 12, primary_metric='brier', bootstrap_samples=200, timeout_seconds=60 if args.quick else 300, learning_curves=True, robustness=True))
    poll('runs', run['id'])
    results = request('GET', f'/lab/runs/{run["id"]}/results')
    assert len(results['summary']) == 5 and len(results['statistics']['comparisons']) == 10
    assert results['protocol_version'] == '2.0'
    assert len(results['test_statistics']['comparisons']) == 10
    assert len(results['robustness']) == 30 and len(results['learning_curves']) == 15
    try:
        request('POST', f'/lab/runs/{run["id"]}/activate')
        recommendation = request('POST', '/lab/recommend', dict(dataset_id=dataset['id'], participant_id='S00001', target_error=0.35))
        assert len(recommendation['recommendations']) == 5
    finally:
        if previous_active:
            request('POST', f'/lab/runs/{previous_active["run_id"]}/activate')
        else:
            request('POST', '/lab/deactivate')
    simulation = request('POST', f'/lab/runs/{run["id"]}/simulate', dict(participants=24, rounds=6, seed=8128, mechanism='heterogeneous', learning_rate=0.12, noise=0.08))
    poll('simulations', simulation['id'])
    policies = request('GET', f'/lab/simulations/{simulation["id"]}/results')
    assert len(policies['policies']) == 4
    assert policies['policy_version'] == '2.0'
    assert all(row['full_coverage_rate'] == 1 for row in policies['coverage'] if row['policy'] in ('coverage', 'adaptive'))
    archive_bytes = request('GET', f'/lab/runs/{run["id"]}/bundle', binary=True)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    (output / 'experiment.zip').write_bytes(archive_bytes)
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        figures = [name for name in archive.namelist() if name.startswith('figures/')]
        tables = [name for name in archive.namelist() if name.startswith('tables/')]
        assert len(figures) == len(tables) == 6
        for name in figures:
            (output / Path(name).name).write_bytes(archive.read(name))
    (output / 'policies.zip').write_bytes(request('GET', f'/lab/simulations/{simulation["id"]}/download', binary=True))
    after = dict(campaigns=len(request('GET', '/campaigns')), participants=request('GET', '/participants?limit=1')['total'])
    assert before == after, 'El laboratorio no debe modificar campañas ni participantes.'
    evidence = dict(dataset_id=dataset['id'], run_id=run['id'], simulation_id=simulation['id'], champion=results['champion_label'], protocol_version=results['protocol_version'], primary_metric=results['config']['primary_metric'], summary=results['summary'], reference=results['reference'], source='synthetic', unchanged_counts=after, figures=6, tables=6, policies=policies['policies'])
    (output / 'verification.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(evidence, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
