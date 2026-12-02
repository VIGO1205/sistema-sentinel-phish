import json
from pathlib import Path
from zipfile import ZipFile
import pandas as pd

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
with ZipFile(ROOT/'articulo/evidencia_final/Evidencia_cientifica_Sentinel.zip') as z:
    for name in z.namelist():
        if name.startswith(('entrenamiento/','evaluacion_politicas/','datos/','tablas/')):
            z.extract(name,HERE/'evidencia')
r=json.loads((HERE/'evidencia/entrenamiento/results.json').read_text(encoding='utf-8'))
e=json.loads((HERE/'evidencia/evaluacion_politicas/results.json').read_text(encoding='utf-8'))
print('TRAIN KEYS',list(r))
for key in ('summary','reference','statistics','test_statistics','replicas','learning_curves','robustness','search_summary','limitations'):
    value=r.get(key)
    if value is not None:
        print('\n'+key.upper(),json.dumps(value,ensure_ascii=False)[:10000])
print('\nEVAL KEYS',list(e))
for key in ('policies','comparisons','coverage','config','conditions','limitations'):
    print('\n'+key.upper(),json.dumps(e.get(key),ensure_ascii=False)[:7000])
print('DATA',pd.read_csv(HERE/'evidencia/datos/dataset_original.csv').agg({'error':['sum','mean'],'is_legitimate':['sum','mean']}).to_string())
