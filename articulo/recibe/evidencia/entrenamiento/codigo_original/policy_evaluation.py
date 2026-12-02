"""Paired evaluation of frozen strategies across seeds and mechanisms."""
import shutil
from pathlib import Path
import numpy as np
import pandas as pd
from . import store
from .schemas import SimulationConfig
from .statistics import holm
from .synthetic import VERSION, candidates, latent_person, error_probability, learn, SCENARIO_IDS, history_features
from .estimators import probability
from .policies import POLICY_VERSION, POLICY_LABELS, rank, rank_legacy, reference_choice

SIMULATION_VERSION = '2.0'


def paired_comparisons(evaluated, policies, seed):
    keys = ['repetition', 'mechanism', 'participant_id']
    adaptive = evaluated[evaluated.policy == 'adaptive'].set_index(keys).post_accuracy
    rng = np.random.default_rng(seed)
    rows = []
    for baseline in policies:
        if baseline == 'adaptive':
            continue
        other = evaluated[evaluated.policy == baseline].set_index(keys).post_accuracy.reindex(adaptive.index)
        # Mechanisms reuse latent people. Average within person before bootstrap
        # and sign swaps, so conditions are not counted as independent subjects.
        differences = (adaptive - other).groupby(level=['repetition', 'participant_id']).mean().to_numpy()
        boot = rng.choice(differences, size=(1000, len(differences)), replace=True).mean(axis=1)
        low, high = np.quantile(boot, [0.025, 0.975])
        mean = float(differences.mean())
        swapped = (rng.choice([-1, 1], size=(1000, len(differences))) * differences).mean(axis=1)
        p = float((1 + np.sum(np.abs(swapped) >= abs(mean) - 1e-12)) / 1001)
        rows.append(dict(baseline=baseline, difference=mean, ci_low=float(low), ci_high=float(high), p_value=p, profiles=len(differences)))
    for row, adjusted in zip(rows, holm([row['p_value'] for row in rows])):
        row['p_holm'] = adjusted
    return rows


def coverage_tables(frame):
    keys = ['repetition', 'mechanism', 'participant_id', 'policy']
    sizes = frame.groupby(keys).size().rename('practices')
    unique = frame.groupby(keys).scenario.nunique().rename('scenarios_seen')
    per_person = pd.concat([sizes, unique], axis=1).reset_index()
    per_person['full_coverage'] = per_person.scenarios_seen == len(SCENARIO_IDS)
    summary = per_person.groupby('policy').agg(mean_scenarios=('scenarios_seen', 'mean'), full_coverage_rate=('full_coverage', 'mean'), evaluations=('participant_id', 'size')).reset_index().to_dict('records')
    distribution = frame.groupby(['policy', 'scenario']).size().rename('practices').reset_index()
    distribution['share'] = distribution.practices / distribution.groupby('policy').practices.transform('sum')
    return per_person, summary, distribution.to_dict('records')


def run(identifier, progress, selected_model, post_test):
    meta = store.metadata('simulations', identifier)
    config = SimulationConfig(**meta['config']).model_dump()
    model, training = selected_model(meta['run_id'])
    path = store.folder('simulations', identifier)
    snapshot = path / 'code'
    snapshot.mkdir(exist_ok=True)
    for module in Path(__file__).parent.glob('*.py'):
        shutil.copyfile(module, snapshot / module.name)
    manifest = {module.name: store.checksum(module) for module in sorted(snapshot.glob('*.py'))}
    store.write_json(path / 'code-manifest.json', manifest)
    policies = ['random', 'rules', 'coverage', 'adaptive'] + (['adaptive_legacy'] if config['include_legacy'] else [])
    mechanisms = ['heterogeneous', 'nonlinear', 'shift'] if config['all_mechanisms'] else [config['mechanism']]
    records, outcomes, conditions = [], [], []
    total = config['repetitions'] * len(mechanisms) * config['participants']
    completed = 0
    for repetition in range(config['repetitions']):
        seed = (config['seed'] + 1009 * repetition) % (2**31 - 1)
        for mechanism in mechanisms:
            conditions.append(dict(repetition=repetition, seed=seed, mechanism=mechanism, participants=config['participants']))
            cohort = []
            options = candidates()
            model_policies = [policy for policy in policies if policy in ('adaptive', 'adaptive_legacy')]
            for participant in range(config['participants']):
                rng = np.random.default_rng(seed + participant * 307)
                original = latent_person(rng)
                pre_uniforms, post_uniforms = rng.random(20), rng.random(20)
                actions = rng.random(config['rounds'])
                random_indices = rng.integers(0, len(options), config['rounds'])
                cohort.append(dict(original=original, post_uniforms=post_uniforms, actions=actions, random_indices=random_indices, before=post_test(original, mechanism, config['noise'], pre_uniforms), histories={policy: [] for policy in policies}, people={policy: {key: value.copy() if isinstance(value, np.ndarray) else value for key, value in original.items()} for policy in policies}))
            for number in range(config['rounds']):
                fraction = (completed + config['participants'] * number / config['rounds']) / total * 0.88
                message = f'Réplica {repetition + 1}/{config["repetitions"]} · {mechanism} · Ronda {number + 1}/{config["rounds"]} · {config["participants"]} perfiles'
                progress(fraction, message)
                # Preprocessing and estimators are fitted and row-independent.
                # Batch the same 90 risks per history, before any response in
                # this round. Chunking bounds memory and cancellation latency.
                features = pd.DataFrame([history_features(person['histories'][policy], option) for person in cohort for policy in model_policies for option in options])
                chunks = []
                for offset in range(0, len(features), 4096):
                    progress(fraction, message)
                    chunks.append(probability(model, features.iloc[offset:offset + 4096]))
                risks = np.concatenate(chunks).reshape(len(cohort), len(model_policies), len(options))
                for participant, entry in enumerate(cohort):
                    context = dict(repetition=repetition, seed=seed, mechanism=mechanism, participant_id=f'E{participant + 1:04d}')
                    for policy in policies:
                        person = entry['people'][policy]
                        history = entry['histories'][policy]
                        if policy == 'adaptive':
                            candidate = rank(model, history, risks=risks[participant, model_policies.index(policy)])[0]
                        elif policy == 'adaptive_legacy':
                            candidate = rank_legacy(model, history, risks=risks[participant, model_policies.index(policy)])[0]
                        else:
                            candidate = reference_choice(policy, history, number, entry['random_indices'][number])
                        p = error_probability(person, candidate, number + 1, mechanism, config['noise'])
                        error = int(entry['actions'][number] < p)
                        key = ('scenario', 'variant', 'difficulty', 'is_legitimate')
                        records.append({**context, 'policy': policy, 'round': number + 1, **{name: candidate[name] for name in key}, 'error': error, 'estimated_risk': candidate.get('probability_error'), 'phase': candidate['phase'], 'selection_reason': candidate['selection_reason'], 'scenarios_seen_before': len({row['scenario'] for row in history}), 'scenario_count_before': sum(row['scenario'] == candidate['scenario'] for row in history), 'exact_repeat': int(any(all(row[name] == candidate[name] for name in key) for row in history)), 'source': 'synthetic'})
                        history.append({**candidate, 'error': error})
                        learn(person, candidate, error, config['learning_rate'])
            for participant, entry in enumerate(cohort):
                context = dict(repetition=repetition, seed=seed, mechanism=mechanism, participant_id=f'E{participant + 1:04d}')
                for policy in policies:
                    after = post_test(entry['people'][policy], mechanism, config['noise'], entry['post_uniforms'])
                    outcomes.append({**context, 'policy': policy, 'pre_accuracy': entry['before'], 'post_accuracy': after, 'gain': after - entry['before']})
            completed += config['participants']
    progress(0.9, 'Calculando cobertura y comparaciones pareadas por perfil')
    frame, evaluated = pd.DataFrame(records), pd.DataFrame(outcomes)
    frame.to_csv(path / 'interactions.csv', index=False)
    evaluated.to_csv(path / 'post-test.csv', index=False)
    per_person, coverage, distribution = coverage_tables(frame)
    per_person.to_csv(path / 'coverage.csv', index=False)
    summaries = evaluated.groupby('policy').agg(pre_accuracy=('pre_accuracy', 'mean'), post_accuracy=('post_accuracy', 'mean'), gain=('gain', 'mean')).reset_index().to_dict('records')
    condition_summary = evaluated.groupby(['repetition', 'seed', 'mechanism', 'policy']).agg(pre_accuracy=('pre_accuracy', 'mean'), post_accuracy=('post_accuracy', 'mean'), gain=('gain', 'mean')).reset_index().to_dict('records')
    comparisons = paired_comparisons(evaluated, policies, config['seed'])
    result = dict(simulation_version=SIMULATION_VERSION, policy_version=POLICY_VERSION, run_id=training['id'], model=training['champion_label'], model_sha256=training['model_sha256'], generator_version=VERSION, code_manifest=manifest, source='synthetic', config=config, conditions=conditions, condition_summary=condition_summary, profiles=config['participants'] * config['repetitions'], evaluations=total, policy_labels={key: POLICY_LABELS[key] for key in policies}, policies=summaries, comparisons=comparisons, coverage=coverage, composition=distribution, rounds=frame.groupby(['policy', 'round']).error.mean().reset_index().to_dict('records'), statistics=dict(samples=1000, method='Bootstrap percentil del 95% y permutación de signos pareada por perfil; condiciones promediadas dentro de persona; ajuste Holm entre referencias.', scope='Evaluación computacional exploratoria. IC del 95% por comparación sin ajuste simultáneo; p_holm corrige las comparaciones. No se utilizan estos resultados para reajustar las estrategias.'), assumptions=['Simulación contrafactual con los mismos perfiles latentes y números aleatorios comunes entre políticas y mecanismos.', 'Postest fijo de 20 ejercicios con la misma composición en todas las estrategias. No se usa para elegir prácticas.', 'Motor y referencia sin IA comparten cobertura, refuerzo observado, progresión, cuota de controles y penalización de repetición. La referencia sustituye los riesgos del modelo por una constante de 0.5, sin consultar al modelo.', 'Se cubren los cinco escenarios antes de reforzar. Después se limita el desequilibrio de exposición a dos prácticas y se priorizan errores observados y riesgos estimados.', 'Dos aciertos consecutivos al nivel actual permiten subir; un error reduce un nivel con mínimo 1. Son reglas propuestas, no una ley educativa validada.', 'La ganancia depende de la ley de aprendizaje supuesta, que permanece sin cambios. No estima un efecto educativo en humanos.', 'Las semillas y mecanismos se guardan antes de la evaluación; se reportan todas las condiciones. No se fuerza una ventaja de la IA.'], result_note='La referencia sin IA permite examinar el valor adicional de las probabilidades del modelo sobre las mismas reglas observables.')
    store.write_json(path / 'results.json', result)
    pd.DataFrame(condition_summary).to_csv(path / 'conditions.csv', index=False)
    store.update('simulations', identifier, simulation_version=SIMULATION_VERSION, policy_version=POLICY_VERSION)
    progress(0.98, 'Resultados, cobertura y código de estrategias guardados')
