"""Versioned practice selection. Only observed history and model risks are inputs."""
import numpy as np
import pandas as pd
from ..scenarios import SCENARIOS, design_for
from .estimators import probability
from .synthetic import candidates, history_features, SCENARIO_IDS

POLICY_VERSION = '2.0'
POLICY_LABELS = {'random': 'Asignación aleatoria', 'rules': 'Reglas de referencia', 'coverage': 'Cobertura y refuerzo sin IA', 'adaptive': 'Motor adaptativo · Cobertura y refuerzo', 'adaptive_legacy': 'Motor anterior · Objetivo 35%'}


def level_for(history, scenario):
    previous = [row for row in history if row['scenario'] == scenario]
    if not previous:
        return 1
    last = previous[-1]
    if last['error']:
        return max(1, int(last['difficulty']) - 1)
    # Two successes at the current level are required before advancing.
    if len(previous) >= 2 and all(not row['error'] and row['difficulty'] == last['difficulty'] for row in previous[-2:]):
        return min(3, int(last['difficulty']) + 1)
    return int(last['difficulty'])


def enrich(candidate, **values):
    design = design_for(candidate['scenario'], candidate['variant'], candidate['difficulty'], 'legitimate' if candidate['is_legitimate'] else 'phishing')
    return {**candidate, 'scenario_label': SCENARIOS[candidate['scenario']]['label'], 'brand': design['brand'], 'topic': design['topic'], **values}


def rank(model, history, target_error=0.35, *, risks=None):
    """90 alternatives for the NEXT practice, not a five-step learning plan.

    Eligibility: unseen scenarios first, then a maximum exposure spread of two.
    Level and message-type quotas are identical in the no-ML ablation. Scenario
    need mixes observed errors (70%) and predicted risk (30%); weights are fixed
    a priori, never adjusted from a final post-test.
    """
    options = candidates()
    rows = [history_features(history, item) for item in options]
    p = np.asarray(risks) if risks is not None else probability(model, pd.DataFrame(rows)) if model is not None else np.full(len(options), 0.5)
    counts = {scenario: sum(row['scenario'] == scenario for row in history) for scenario in SCENARIO_IDS}
    unseen = [scenario for scenario in SCENARIO_IDS if not counts[scenario]]
    minimum = min(counts.values())
    eligible = set(unseen or [scenario for scenario in SCENARIO_IDS if counts[scenario] <= minimum + 1])
    levels = {scenario: level_for(history, scenario) for scenario in SCENARIO_IDS}
    # The next decision approaches a 30% control quota; no hidden traits enter.
    controls = sum(bool(row['is_legitimate']) for row in history)
    desired_kind = int(controls < round((len(history) + 1) * 0.3))
    needs = {}
    for scenario in SCENARIO_IDS:
        prior = [row for row in history if row['scenario'] == scenario]
        observed = (sum(row['error'] for row in prior) + 1) / (len(prior) + 2)
        selected = [float(value) for item, value in zip(options, p) if item['scenario'] == scenario and item['difficulty'] == levels[scenario] and item['is_legitimate'] == desired_kind]
        needs[scenario] = 0.7 * observed + 0.3 * float(np.mean(selected))
    ranked = []
    for candidate, features, risk in zip(options, rows, p):
        scenario = candidate['scenario']
        # Stages are strictly ordered: coverage, progression, quota, then need,
        # variety and risk proximity. A low risk cannot bypass an unseen topic.
        stage = 100 * (scenario not in eligible) + 10 * (candidate['difficulty'] != levels[scenario]) + 2 * (candidate['is_legitimate'] != desired_kind)
        variant_count = sum(row['scenario'] == scenario and row['variant'] == candidate['variant'] for row in history)
        score = stage - needs[scenario] + 0.08 * counts[scenario] + 0.12 * features['repeat_count'] + 0.04 * variant_count + 0.08 * abs(float(risk) - target_error)
        phase = 'coverage' if unseen else 'reinforcement'
        short = 'Explorar escenario pendiente' if unseen else 'Reforzar según historial y riesgo' if model is not None else 'Reforzar según historial observado'
        reason = f'{short}. Escenario visto {counts[scenario]} veces; nivel recomendado {levels[scenario]}; se mantiene la cuota de controles y se penaliza repetir experiencias.'
        ranked.append(enrich(candidate, probability_error=float(risk) if model is not None else None, policy_score=float(score), repeat_count=features['repeat_count'], scenario_count=counts[scenario], scenario_priority=needs[scenario], phase=phase, recommended_level=levels[scenario], policy_version=POLICY_VERSION, selection_reason=short, reason=reason))
    return sorted(ranked, key=lambda item: (item['policy_score'], SCENARIO_IDS.index(item['scenario']), item['variant']))


def rank_legacy(model, history, target_error=0.35, *, risks=None):
    """Frozen v1 selection for an optional within-experiment reference."""
    options = candidates()
    rows = pd.DataFrame([history_features(history, item) for item in options])
    risks = probability(model, rows) if risks is None else np.asarray(risks)
    desired_kind = int(sum(h['is_legitimate'] for h in history) / max(len(history), 1) < 0.3)
    ranked = []
    for candidate, features, risk in zip(options, rows.to_dict('records'), risks):
        score = abs(float(risk) - target_error) + 0.06 * min(features['repeat_count'], 3) + 0.025 * (candidate['is_legitimate'] != desired_kind)
        ranked.append(enrich(candidate, probability_error=float(risk), policy_score=score, repeat_count=features['repeat_count'], phase='legacy', selection_reason='Estrategia anterior sin cobertura obligatoria', reason='Objetivo fijo de riesgo; penalización de repetición de la versión 1.'))
    return sorted(ranked, key=lambda item: (item['policy_score'], item['scenario'], item['variant']))


def reference_choice(policy, history, number, random_index):
    if policy == 'random':
        return {**candidates()[random_index], 'phase': 'random', 'selection_reason': 'Elección aleatoria'}
    if policy == 'coverage':
        return rank(None, history)[0]
    rates = {scenario: (sum(row['error'] for row in history if row['scenario'] == scenario) + 1) / (sum(row['scenario'] == scenario for row in history) + 2) for scenario in SCENARIO_IDS}
    scenario = max(SCENARIO_IDS, key=lambda value: (rates[value], -sum(row['scenario'] == value for row in history)))
    return dict(scenario=scenario, variant=('a', 'b', 'c')[number % 3], difficulty=1 if rates[scenario] > 0.5 else 2, is_legitimate=int(number % 3 == 0), phase='rules', selection_reason='Reglas anteriores sobre errores por escenario')
