"""Independent probabilistic data-generating mechanisms, not fitted model outputs.

Latent traits are used only by the simulator. They are never exported as predictors.
Histories are updated AFTER the current row and therefore contain no current label.
"""
import numpy as np
import pandas as pd
from ..scenarios import SCENARIOS
from .schemas import DatasetConfig

VERSION = '1.0.0'
SCENARIO_IDS = list(SCENARIOS)
NUMERIC = ['prior_count', 'prior_error_rate', 'prior_false_alarm_rate', 'scenario_count', 'scenario_error_rate', 'recent_error_rate', 'difficulty', 'is_legitimate', 'repeat_count']
CATEGORICAL = ['scenario', 'variant']
FEATURES = NUMERIC + CATEGORICAL
DICTIONARY = {
    'participant_id': 'Identificador sintético; agrupación, nunca predictor.',
    'round': 'Orden temporal de la práctica; permite separar pasado y futuro.',
    'prior_count': 'Número de decisiones observadas antes del ejercicio.',
    'prior_error_rate': 'Errores previos suavizados con prior Beta(1,1).',
    'prior_false_alarm_rate': 'Falsas alarmas entre controles previos, suavizadas.',
    'scenario_count': 'Decisiones anteriores del mismo escenario.',
    'scenario_error_rate': 'Errores previos del escenario, suavizados.',
    'recent_error_rate': 'Errores de las últimas tres decisiones; 0.5 sin historial.',
    'difficulty': 'Nivel de diseño del ejercicio (1–3); no dificultad humana validada.',
    'is_legitimate': '1: control legítimo; 0: phishing simulado.',
    'repeat_count': 'Veces que ya se presentó esa combinación de escenario, variante, nivel y tipo.',
    'scenario': 'Documento, aprobación, cuenta, encuesta o notificación.',
    'variant': 'Variante A, B o C.',
    'decision': 'Decisión sintética generada; no es predictor.',
    'error': 'Objetivo: 1 = decisión incorrecta; 0 = correcta.',
    'source': 'synthetic; origen explícito en todas las filas.',
}
ASSUMPTIONS = [
    'No contiene observaciones de personas reales ni credenciales.',
    'La habilidad y las afinidades por escenario son variables latentes del simulador, excluidas del dataset predictivo.',
    'La respuesta es Bernoulli con probabilidad logística y contaminación aleatoria configurable.',
    'La retroalimentación aumenta la habilidad del escenario según una tasa supuesta, no estimada en humanos.',
    'Se incluyen mecanismos heterogéneo, no lineal y con cambio de distribución para estudiar sensibilidad.',
    'Las etiquetas nunca se obtienen del modelo que se está evaluando.',
]


def history_features(history, candidate):
    same = [h for h in history if h['scenario'] == candidate['scenario']]
    controls = [h for h in history if h['is_legitimate']]
    key = ('scenario', 'variant', 'difficulty', 'is_legitimate')
    return {
        'prior_count': len(history),
        'prior_error_rate': (sum(h['error'] for h in history) + 1) / (len(history) + 2),
        'prior_false_alarm_rate': (sum(h['error'] for h in controls) + 1) / (len(controls) + 2),
        'scenario_count': len(same),
        'scenario_error_rate': (sum(h['error'] for h in same) + 1) / (len(same) + 2),
        'recent_error_rate': np.mean([h['error'] for h in history[-3:]]).item() if history else 0.5,
        'repeat_count': sum(all(h[k] == candidate[k] for k in key) for h in history),
        **candidate,
    }


def latent_person(rng):
    return {'skill': rng.normal(0, 0.9), 'affinity': rng.normal(0, 0.55, 5), 'caution': rng.normal(0, 0.55), 'learning': np.zeros(5)}


def error_probability(person, candidate, round_number, mechanism, noise):
    index = SCENARIO_IDS.index(candidate['scenario'])
    level = candidate['difficulty']
    legitimate = candidate['is_legitimate']
    signal = -0.8 + 0.62 * (level - 1) - person['skill'] - person['affinity'][index] - person['learning'][index]
    signal += person['caution'] if legitimate else -person['caution'] * 0.35
    signal += [0.1, 0.4, 0.15, -0.1, 0][index]
    signal += {'a': -0.1, 'b': 0.05, 'c': 0.15}[candidate['variant']]
    if mechanism in ('nonlinear', 'shift'):
        signal += 0.65 * np.sin(person['skill'] * 1.7 + index) + 0.45 * (level == 3 and index in (1, 2))
        signal += 0.4 * legitimate * (person['caution'] > 0.2)
    if mechanism == 'shift' and round_number >= 6:
        signal += 0.65 if index in (1, 4) else -0.2
    probability = 1 / (1 + np.exp(-np.clip(signal, -20, 20)))
    return float((1 - noise) * probability + noise * 0.5)


def decision_for(candidate, error):
    if candidate['is_legitimate']:
        return 'report' if error else {'document': 'acknowledge', 'approval': 'approve', 'account': 'acknowledge', 'survey': 'submit', 'notice': 'acknowledge'}[candidate['scenario']]
    return {'document': 'submit', 'approval': 'approve', 'account': 'submit', 'survey': 'submit', 'notice': 'acknowledge'}[candidate['scenario']] if error else 'report'


def learn(person, candidate, error, rate):
    index = SCENARIO_IDS.index(candidate['scenario'])
    # This learning law is an experimental assumption, never evidence of human improvement.
    gain = rate * (0.6 + 0.4 * error) / (1 + person['learning'][index] * 0.5)
    person['learning'][index] += gain


def generate(config: DatasetConfig):
    rng = np.random.default_rng(config.seed)
    rows = []
    for index in range(config.participants):
        person = latent_person(rng)
        history = []
        for round_number in range(1, config.rounds + 1):
            candidate = {'scenario': str(rng.choice(SCENARIO_IDS)), 'variant': str(rng.choice(['a', 'b', 'c'])), 'difficulty': int(rng.integers(1, 4)), 'is_legitimate': int(rng.random() < config.legitimate_ratio)}
            features = history_features(history, candidate)
            probability = error_probability(person, candidate, round_number, config.mechanism, config.noise)
            error = int(rng.random() < probability)
            row = {'participant_id': f'S{index + 1:05d}', 'round': round_number, **features, 'decision': decision_for(candidate, error), 'error': error, 'source': 'synthetic'}
            rows.append(row)
            history.append({**candidate, 'error': error})
            learn(person, candidate, error, config.learning_rate)
    return pd.DataFrame(rows)


def candidates():
    return [{'scenario': scenario, 'variant': variant, 'difficulty': level, 'is_legitimate': kind} for scenario in SCENARIO_IDS for variant in ('a', 'b', 'c') for level in (1, 2, 3) for kind in (0, 1)]
