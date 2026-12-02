from itertools import combinations
import numpy as np
from sklearn.metrics import f1_score, balanced_accuracy_score, brier_score_loss


def primary(y, probability, name):
    if name == 'brier':
        return -float(brier_score_loss(y, probability))
    prediction = np.asarray(probability) >= 0.5
    if name == 'balanced_accuracy':
        return float(balanced_accuracy_score(y, prediction))
    return float(f1_score(y, prediction, average='macro', labels=[0, 1], zero_division=0))


def holm(p_values):
    order = np.argsort(p_values)
    corrected = np.empty(len(p_values))
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (len(p_values) - rank) * p_values[index]))
        corrected[index] = running
    return corrected.tolist()


def compare(predictions, metric, samples, seed):
    """Paired cluster bootstrap and group-level swaps on validation predictions.

    Groups are repetition + participant, preserving dependence of their decisions.
    These comparisons are exploratory: validation is also used for selection.
    """
    names = list(predictions)
    first = predictions[names[0]]
    y = np.asarray(first['y'])
    groups = np.asarray(first['groups'])
    unique = np.unique(groups)
    indices = [np.flatnonzero(groups == group) for group in unique]
    rng = np.random.default_rng(seed)
    # Reuse paired resamples for every model and every comparison.
    boot = [np.concatenate([indices[i] for i in rng.integers(0, len(indices), len(indices))]) for _ in range(samples)]
    swaps = rng.integers(0, 2, (samples, len(unique)), dtype=np.int8)
    group_index = np.searchsorted(unique, groups)
    probabilities = {name: np.asarray(predictions[name]['p']) for name in names}
    intervals = {}
    for name, p in probabilities.items():
        distribution = [primary(y[ix], p[ix], metric) for ix in boot]
        low, high = np.quantile(distribution, [0.025, 0.975])
        intervals[name] = {'low': float(low), 'high': float(high)}
    comparisons = []
    for left, right in combinations(names, 2):
        a, b = probabilities[left], probabilities[right]
        difference = primary(y, a, metric) - primary(y, b, metric)
        differences = [primary(y[ix], a[ix], metric) - primary(y[ix], b[ix], metric) for ix in boot]
        low, high = np.quantile(differences, [0.025, 0.975])
        exceed = 0
        for swap in swaps:
            mask = swap[group_index].astype(bool)
            permuted_a, permuted_b = np.where(mask, b, a), np.where(mask, a, b)
            delta = primary(y, permuted_a, metric) - primary(y, permuted_b, metric)
            exceed += abs(delta) >= abs(difference) - 1e-12
        comparisons.append(dict(left=left, right=right, difference=float(difference), ci_low=float(low), ci_high=float(high), p_value=(exceed + 1) / (samples + 1)))
    for row, corrected in zip(comparisons, holm([row['p_value'] for row in comparisons])):
        row['p_holm'] = corrected
    return dict(method='Bootstrap pareado por participante y repetición; permutación por intercambio de predicciones de grupos completos; ajuste Holm.', scope='Comparaciones exploratorias en validación, no confirmatorias de eficacia humana. Si se usa Brier, la puntuación comparada es -Brier (mayor es mejor).', samples=samples, groups=len(unique), intervals=intervals, comparisons=comparisons)
