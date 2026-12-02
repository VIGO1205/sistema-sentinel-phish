import io
import json
import zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from . import store
from .data import load_dataset
from .synthetic import NUMERIC, DICTIONARY
from .training import CATALOG


def figure_bytes(draw, title, xlabel='', ylabel='', size=(8, 5)):
    figure = Figure(figsize=size, layout='constrained', facecolor='white')
    axes = figure.subplots()
    draw(axes)
    axes.set_title(title, fontsize=12, pad=18, loc='left')
    axes.set_xlabel(xlabel)
    axes.set_ylabel(ylabel)
    axes.spines[['top', 'right']].set_visible(False)
    buffer = io.BytesIO()
    figure.savefig(buffer, format='png', dpi=240)
    return buffer.getvalue()


def bundle(identifier):
    path = store.folder('runs', identifier)
    meta = store.metadata('runs', identifier)
    result = store.read_json(path / 'results.json')
    data = load_dataset(meta['dataset_id'])
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('README.txt', 'SENTINEL · Experimento con datos enteramente sintéticos\n\n'
            'No demuestra eficacia educativa en personas. La selección usa validación; las métricas de prueba no eligen el ganador.\n'
            'Contiene 6 tablas y 6 figuras calculadas, datasets de cada réplica, predicciones, particiones, búsqueda y código del motor.\n'
            'Instala las versiones de environment.json y las dependencias del repositorio. Desde la raíz del proyecto:\n'
            'python scripts/reproduce-lab.py --bundle RUTA_A_ESTE_ZIP --output .local/reproduction\n'
            'El script verifica hashes y reproduce el entrenamiento con la configuración archivada; los tiempos pueden variar.\n')
        for item in sorted(path.iterdir()):
            if item.suffix in ('.json', '.csv'):
                archive.write(item, f'experiment/{item.name}')
        archive.writestr('environment.json', json.dumps(result['environment'], indent=2))
        if result.get('protocol_version'):
            archive.writestr('protocol.json', json.dumps(dict(version=result['protocol_version'], protocol=result['protocol'], hardware=result['hardware'], model_sheets=result['model_sheets']), ensure_ascii=False, indent=2))
            for key in ('learning_curves', 'robustness', 'segments', 'studies'):
                archive.writestr(f'diagnostics/{key}.csv', pd.DataFrame(result.get(key, [])).to_csv(index=False))
            archive.writestr('diagnostics/reference.json', json.dumps(result['reference'], ensure_ascii=False, indent=2))
            archive.writestr('diagnostics/test-statistics.json', json.dumps(result['test_statistics'], ensure_ascii=False, indent=2))
            if (path / 'optimization.sqlite3').exists():
                archive.write(path / 'optimization.sqlite3', 'experiment/optimization.sqlite3')
            archive.writestr('diagnostics/README.txt', 'Protocolo 2.0: Optuna sobre entrenamiento; ganador congelado antes de prueba.\n'
                'learning_curves.csv: configuraciones congeladas y validación compartida; diagnóstico descriptivo.\n'
                'robustness.csv: réplica 0, nuevos perfiles sintéticos; mecanismos y ruido emparejados por semilla. No selecciona modelos.\n'
                'segments.csv: resultados de prueba por escenario/nivel/tipo; segmentos pequeños tienen alta incertidumbre.\n'
                'reference.json: riesgo constante aprendido solo en entrenamiento; no es un sexto candidato.\n'
                'test-statistics.json: comparaciones posteriores a congelar la selección.\n')
        archive.writestr('dataset-metadata.json', json.dumps(store.metadata('datasets', meta['dataset_id']), ensure_ascii=False, indent=2))
        archive.write(store.folder('datasets', meta['dataset_id']) / 'data.csv', 'source-data.csv')
        pd.DataFrame([dict(variable=k, description=v) for k, v in DICTIONARY.items()]).pipe(lambda df: archive.writestr('tables/01-dictionary.csv', df.to_csv(index=False)))
        rows = []
        for item in result['summary']:
            rows.append(dict(model=item['label'], family=item['family'], selected=item['model'] == result['champion'], validation_score=item['validation_score'], **{f'validation_{k}': v for k, v in item['validation'].items()}, **{f'test_{k}': v for k, v in item['test'].items()}))
        archive.writestr('tables/02-model-comparison.csv', pd.DataFrame(rows).to_csv(index=False))
        archive.writestr('tables/03-hyperparameters.csv', pd.DataFrame([dict(repetition=r['repetition'], model=r['model'], parameters=json.dumps(r['parameters']), fit_seconds=r['fit_seconds']) for r in result['repetitions']]).to_csv(index=False))
        archive.writestr('tables/04-paired-statistics.csv', pd.DataFrame(result['statistics']['comparisons']).to_csv(index=False))
        archive.write(path / 'splits.csv', 'tables/05-splits.csv')
        archive.writestr('tables/06-dataset-summary.csv', data.groupby(['scenario', 'difficulty', 'is_legitimate']).agg(rows=('error', 'size'), error_rate=('error', 'mean')).reset_index().to_csv(index=False))
        grouped = data.groupby('scenario').error.mean()
        archive.writestr('figures/01-synthetic-errors.png', figure_bytes(lambda ax: ax.barh(grouped.index, grouped.values, color='#267760'), 'Errores por escenario · Datos sintéticos', 'Proporción de decisiones incorrectas'))
        correlation = data[NUMERIC + ['error']].corr(method='spearman').fillna(0)
        def heatmap(ax):
            image = ax.imshow(correlation, cmap='BrBG', vmin=-1, vmax=1)
            ax.figure.colorbar(image, ax=ax, label='Spearman ρ', shrink=0.8)
            ax.set_xticks(range(len(correlation)), correlation.columns, rotation=65, ha='right', fontsize=7)
            ax.set_yticks(range(len(correlation)), correlation.columns, fontsize=7)
        archive.writestr('figures/02-spearman.png', figure_bytes(heatmap, 'Correlación de Spearman · Descriptiva', size=(9, 7)))
        labels = [r['label'] for r in result['summary']]
        scores = [r['validation_score'] for r in result['summary']]
        archive.writestr('figures/03-validation.png', figure_bytes(lambda ax: ax.barh(labels, scores, color=['#267760' if r['model'] == result['champion'] else '#a6bdb2' for r in result['summary']]), 'Comparación en validación · ' + result['config']['primary_metric'], 'Puntuación (mayor es mejor)'))
        def roc(ax):
            for item in result['curves']:
                ax.plot([r['fpr'] for r in item['roc']], [r['tpr'] for r in item['roc']], label=CATALOG[item['model']]['label'], linewidth=1.5)
            ax.plot([0, 1], [0, 1], '--', color='#a5aba6')
            ax.legend(fontsize=8, frameon=False)
        archive.writestr('figures/04-test-roc.png', figure_bytes(roc, 'ROC de prueba · Réplica 0 · Sin selección por prueba', 'Tasa de falsos positivos', 'Sensibilidad'))
        def calibration(ax):
            for item in result['curves']:
                ax.plot([r['predicted'] for r in item['calibration']], [r['observed'] for r in item['calibration']], marker='o', markersize=3, label=CATALOG[item['model']]['label'])
            ax.plot([0, 1], [0, 1], '--', color='#a5aba6')
            ax.legend(fontsize=8, frameon=False)
        archive.writestr('figures/05-test-calibration.png', figure_bytes(calibration, 'Calibración de prueba · Réplica 0', 'Probabilidad estimada de error', 'Proporción observada de error sintético'))
        matrix = np.asarray(next(r for r in result['repetitions'] if r['repetition'] == 0 and r['model'] == result['champion'])['test']['confusion_matrix'])
        def confusion(ax):
            ax.imshow(matrix, cmap='Greens')
            ax.set_xticks([0, 1], ['Correcta', 'Incorrecta'])
            ax.set_yticks([0, 1], ['Correcta', 'Incorrecta'])
            for (row, column), value in np.ndenumerate(matrix):
                ax.text(column, row, str(value), ha='center', va='center', fontsize=20, color='white' if value > matrix.max() / 2 else '#243e32')
        archive.writestr('figures/06-test-confusion.png', figure_bytes(confusion, result['champion_label'] + ' · Prueba sintética · Réplica 0', 'Decisión predicha', 'Decisión observada'))
        source = path / 'code' if (path / 'code-manifest.json').exists() else Path(__file__).parent
        if source == path / 'code':
            manifest = store.read_json(path / 'code-manifest.json')
            if any(store.checksum(source / name) != checksum for name, checksum in manifest.items()):
                raise ValueError('El código archivado del experimento cambió; no se puede exportar como reproducible.')
        else:
            archive.writestr('SOURCE-NOTE.txt', 'Ejecución anterior a las instantáneas de código: se incluye el código instalado al exportar. No acredita la versión original del entrenamiento.\n')
        for module in source.glob('*.py'):
            archive.write(module, 'code/app/lab/' + module.name)
    return output.getvalue()
