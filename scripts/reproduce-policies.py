"""Re-evaluate an archived policy study using a locally reproduced training run."""
import argparse
import json
from pathlib import Path
import sys
import hashlib
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--training-output',required=True,type=Path)
    parser.add_argument('--evaluation-dir',required=True,type=Path)
    args=parser.parse_args()
    from app.config import settings
    from app.lab import store
    from app.lab.engine import simulate
    settings().lab_storage_dir=str(args.training_output.resolve())
    runs=[r for r in store.listing('runs') if r['status']=='completed']
    if len(runs)!=1:
        parser.error('Indica una salida de reproducción con un único entrenamiento completado.')
    expected=json.loads((args.evaluation_dir/'results.json').read_text(encoding='utf-8'))
    for name, checksum in expected['code_manifest'].items():
        local=ROOT/'backend'/'app'/'lab'/name
        if not local.exists() or hashlib.sha256(local.read_bytes()).hexdigest()!=checksum:
            parser.error('El código de políticas no coincide con la instantánea: '+name)
    # Only trusted, locally generated models from the training reproducer.
    run=runs[0]
    identifier=store.new_id()
    destination=store.folder('simulations',identifier,create=True)
    store.write_json(destination/'metadata.json',dict(id=identifier,run_id=run['id'],created_at=store.timestamp(),config=expected['config'],status='running'))
    last=[None]
    def progress(fraction,message):
        percent=int(fraction*10)
        if percent!=last[0]:
            print(f'{fraction:.0%} {message}',flush=True);last[0]=percent
    simulate(identifier,progress)
    store.update('simulations',identifier,status='completed')
    observed=store.read_json(destination/'results.json')
    for row in expected['policies']:
        match=next(r for r in observed['policies'] if r['policy']==row['policy'])
        for key in ('pre_accuracy','post_accuracy','gain'):
            assert abs(row[key]-match[key])<1e-10, f'Difiere {row["policy"]}/{key}'
    keys=['repetition','mechanism','participant_id','policy','round']
    original=pd.read_csv(args.evaluation_dir/'interactions.csv').sort_values(keys).reset_index(drop=True)
    reproduced=pd.read_csv(destination/'interactions.csv').sort_values(keys).reset_index(drop=True)
    pd.testing.assert_frame_equal(original[keys+['scenario','variant','difficulty','is_legitimate','error']],reproduced[keys+['scenario','variant','difficulty','is_legitimate','error']])
    np.testing.assert_allclose(original.estimated_risk,reproduced.estimated_risk,atol=1e-10,rtol=1e-10,equal_nan=True)
    print('Reproducción de políticas verificada:',destination)


if __name__=='__main__':
    main()
