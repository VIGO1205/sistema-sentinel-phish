"""Reproduce an exported experiment using this checkout; never loads uploaded models."""
import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path
from importlib.metadata import version

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', required=True, type=Path)
    parser.add_argument('--output', default=ROOT / '.local' / 'reproduction', type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists() and any(output.iterdir()):
        parser.error('El directorio de salida debe estar vacío. Elige otro para conservar los experimentos existentes.')
    with zipfile.ZipFile(args.bundle) as archive:
        original = json.loads(archive.read('experiment/results.json'))
        dataset = json.loads(archive.read('dataset-metadata.json'))
        config = original['config']
        searches = json.loads(archive.read('experiment/searches.json')) if original.get('protocol_version') else None
        source = archive.read('source-data.csv')
        if hashlib.sha256(source).hexdigest() != dataset['sha256']:
            parser.error('El checksum del dataset original no coincide.')
        for name, expected in original['environment'].items():
            if name != 'python' and version(name) != expected:
                parser.error(f'Versión distinta de {name}: instala {expected}.')
        for name in archive.namelist():
            if name.startswith('code/app/lab/') and name.endswith('.py'):
                local = ROOT / 'backend' / name.removeprefix('code/')
                if not local.is_file() or local.read_bytes() != archive.read(name):
                    parser.error(f'El código {local.name} no coincide con el experimento. Utiliza la versión archivada del proyecto.')
    from app.config import settings
    from app.lab import store
    from app.lab.schemas import DatasetConfig, TrainingConfig
    from app.lab.training import run_training
    DatasetConfig(**dataset['config'])
    TrainingConfig(**config)
    settings().lab_storage_dir = str(output)
    source_path = store.folder('datasets', dataset['id'], create=True)
    (source_path / 'data.csv').write_bytes(source)
    store.write_json(source_path / 'metadata.json', dataset)
    identifier = store.new_id()
    destination = store.folder('runs', identifier, create=True)
    store.write_json(destination / 'metadata.json', dict(id=identifier, created_at=store.timestamp(), status='running', dataset_id=dataset['id'], config=config, source='synthetic', name='Reproducción'))
    if searches is not None:
        # Replay the archived trial proposals; time limits can stop studies at
        # different counts on different hardware. Test data never guides replay.
        store.write_json(destination / 'replay-searches.json', searches)
    run_training(identifier, lambda progress, text: print(f'{progress:.0%} {text}', flush=True))
    store.update('runs', identifier, status='completed')
    reproduced = store.read_json(destination / 'results.json')
    assert [item['sha256'] for item in reproduced['replicas']] == [item['sha256'] for item in original['replicas']], 'Los datasets de réplica cambiaron.'
    assert reproduced['champion'] == original['champion'], 'La selección cambió.'
    for new, old in zip(reproduced['summary'], original['summary']):
        assert abs(new['validation_score'] - old['validation_score']) < 1e-10, f'Cambió la puntuación de {new["model"]}'
    print(f'Reproducción verificada. Resultados: {destination}')


if __name__ == '__main__':
    main()
