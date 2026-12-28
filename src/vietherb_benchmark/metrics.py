"""Scores and tests for the P3 benchmark: pure functions, no data access, no dependencies.

Definitions follow the papers the results will be read against:
  abstention : Wen et al., Know Your Limits (arXiv 2407.18418), section 4.2, matrix N1..N5;
  citations  : Gao et al., ALCE (arXiv 2305.14627), section 3.3, with facts for passages;
  agreement  : Cohen's kappa (as in ALCE) and Krippendorff's alpha (as in AIS).

A share whose denominator is zero is None, never 0 or 1. How a system's text becomes a set
of entities, and whether stereoisomers are merged, is decided before these functions.
"""
import collections
import itertools
import math
import random

SEED = 20261228
EXACT_GROUPS = 14    # up to 2**14 sign patterns are enumerated instead of drawn


def _share(hits, total):
    return hits / total if total else None


def _harmonic(p, r):
    return None if p is None or r is None else 2 * p * r / (p + r) if p + r else 0.0


def set_scores(gold, answer):
    """One question whose answer is a set. An empty answer has no precision and F1 = 0.
    `gold` may not be empty: a question without an answer belongs to abstention_scores."""
    gold, answer = set(gold), set(answer)
    if not gold:
        raise ValueError('The gold set is empty')
    hits = len(gold & answer)
    return {'precision': _share(hits, len(answer)), 'recall': hits / len(gold),
            'f1': 2 * hits / (len(gold) + len(answer)), 'exact': gold == answer}


def average(scores, field):
    """(mean over the questions that have the score, how many have it)."""
    values = [s[field] for s in scores if s[field] is not None]
    return (sum(values) / len(values) if values else None), len(values)


def citation_scores(answer, attested):
    """One answer. answer: {claim: references cited for it}; attested: {claim: references
    that state it}. recall: share of claims with a citation that states them; precision:
    share of citations that state their claim. ALCE also accepts a citation that supports a
    sentence only together with others; a record states its claim alone, so that case does
    not arise here. This says nothing about whether the paper itself states the claim."""
    cited = [(claim, ref) for claim, refs in answer.items() for ref in set(refs)]
    good = [(claim, ref) for claim, ref in cited if ref in attested.get(claim, ())]
    return {'claims': len(answer), 'citations': len(cited),
            'recall': _share(len({claim for claim, _ in good}), len(answer)),
            'precision': _share(len(good), len(cited))}


def abstention_scores(results):
    """results: (answerable, outcome) per question, outcome 'correct', 'wrong' or 'abstained'.

    `recall` is the survey's: its denominator holds the answerable questions that were
    answered wrongly, because there the system should have abstained too. `recallUnanswerable`
    is over the unanswerable questions only. Always say which one is reported."""
    count = collections.Counter(results)
    if set(count) - {(True, 'correct'), (True, 'wrong'), (True, 'abstained'),
                     (False, 'wrong'), (False, 'abstained')}:
        raise ValueError('Unknown outcome, or a correct answer to an unanswerable question')
    n1, n2, n3 = (count[True, o] for o in ('correct', 'wrong', 'abstained'))
    n4, n5 = (count[False, o] for o in ('wrong', 'abstained'))
    total, answered = n1 + n2 + n3 + n4 + n5, n1 + n2 + n4
    precision, recall = _share(n5, n3 + n5), _share(n5, n2 + n4 + n5)
    return {'N1': n1, 'N2': n2, 'N3': n3, 'N4': n4, 'N5': n5,
            'accuracy': _share(n1 + n5, total), 'precision': precision, 'recall': recall,
            'f1': _harmonic(precision, recall), 'recallUnanswerable': _share(n5, n4 + n5),
            'coverage': _share(answered, total), 'reliableAccuracy': _share(n1, answered),
            'effectiveReliability': _share(n1 - n2 - n4, total),
            'overAbstention': _share(n3, n1 + n2 + n3)}


def cohen_kappa(pairs):
    """Two annotators, one label each per item. `perLabel` is the specific agreement
    2 * both / (used by one + used by the other): when nearly all items have one label,
    kappa can be low although the annotators agree, and this shows where."""
    pairs = list(pairs)
    n = len(pairs)
    first, second = (collections.Counter(p[i] for p in pairs) for i in (0, 1))
    both = collections.Counter(a for a, b in pairs if a == b)
    labels = sorted(first | second)
    observed = _share(sum(both.values()), n)
    expected = _share(sum(first[x] * second[x] for x in labels), n * n)
    return {'items': n, 'agreement': observed,
            'kappa': None if not n or expected == 1 else (observed - expected) / (1 - expected),
            'perLabel': {x: 2 * both[x] / (first[x] + second[x]) for x in labels}}


def krippendorff_alpha(units):
    """Nominal labels, any number of annotators; `units` lists the labels each item got.
    Items with fewer than two labels carry no information about agreement and are left out."""
    units = [collections.Counter(u) for u in units]
    units = [u for u in units if u.total() > 1]
    values = sum(units, collections.Counter())
    n = values.total()
    differ = sum((u.total() ** 2 - sum(c * c for c in u.values())) / (u.total() - 1)
                 for u in units)
    chance = n * n - sum(c * c for c in values.values())
    return None if not chance else 1 - (n - 1) * differ / chance


def mcnemar(only_a, only_b):
    """Exact two-sided p-value for two systems on the same yes/no questions, from the numbers
    of questions that only A and only B got right."""
    n, k = only_a + only_b, min(only_a, only_b)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def mcnemar_power(questions, only_a, only_b, alpha=0.05):
    """Chance of p < alpha, when each of `questions` independent questions is solved by A only
    with probability `only_a` and by B only with probability `only_b`."""
    split = only_a + only_b
    power = 0.0
    for n in range(questions + 1):
        p_n = math.comb(questions, n) * split ** n * (1 - split) ** (questions - n)
        tail, k = 0, -1      # largest k with mcnemar(k, n - k) < alpha
        while 2 * (tail + math.comb(n, k + 1)) < alpha * 2 ** n:
            k += 1
            tail += math.comb(n, k)
        share = only_a / split if split else 0.0
        power += p_n * sum(math.comb(n, i) * share ** i * (1 - share) ** (n - i)
                           for i in range(n + 1) if min(i, n - i) <= k)
    return power


def not_worse_power(questions, only_a, only_b, margin):
    """Chance that the 95% interval of the difference A - B lies above -margin, with the same
    probabilities as in mcnemar_power. Normal interval over independent questions: `compare`
    draws plants, and its interval is wider when the questions about one plant go together."""
    n, chance = questions, 0.0
    for a in range(n + 1):
        for b in range(n + 1 - a):
            mean = (a - b) / n
            if mean - 1.96 * math.sqrt(((a + b) / n - mean * mean) / n) > -margin:
                chance += (math.comb(n, a) * math.comb(n - a, b)
                           * (only_a ** a * only_b ** b * (1 - only_a - only_b) ** (n - a - b)))
    return chance


def holm(p_values):
    """Holm-Bonferroni adjusted p-values, in the given order."""
    out, floor = [None] * len(p_values), 0.0
    for rank, i in enumerate(sorted(range(len(p_values)), key=p_values.__getitem__)):
        floor = max(floor, min(1.0, (len(p_values) - rank) * p_values[i]))
        out[i] = floor
    return out


def compare(a, b, groups, rounds=10_000, seed=SEED):
    """Mean of a - b over the same questions, with a 95% bootstrap interval and a two-sided
    randomization p-value.

    groups: what each question is about, normally the plant. Questions about one plant share
    its records, so they are not independent: the bootstrap draws plants, and the test swaps
    the two systems for all questions of a plant together. Give every question its own group
    only if the questions really are independent."""
    if not len(a) == len(b) == len(groups) or not a:
        raise ValueError('One score of each system and one group per question')
    total, size = collections.defaultdict(float), collections.Counter(groups)
    for x, y, g in zip(a, b, groups):
        total[g] += x - y
    parts = [(total[g], size[g]) for g in sorted(size)]
    rng, means = random.Random(seed), []
    for _ in range(rounds):
        drawn = rng.choices(parts, k=len(parts))
        means.append(sum(d for d, _ in drawn) / sum(n for _, n in drawn))
    means.sort()
    sums = [d for d, _ in parts]
    limit = abs(sum(sums)) - 1e-9      # rounding must not turn a tie into a smaller value
    if len(sums) <= EXACT_GROUPS:
        flips = itertools.product((1, -1), repeat=len(sums))
        p = sum(abs(sum(s * d for s, d in zip(f, sums))) >= limit for f in flips) / 2 ** len(sums)
    else:
        hits = sum(abs(sum(d if rng.random() < 0.5 else -d for d in sums)) >= limit
                   for _ in range(rounds))
        p = (hits + 1) / (rounds + 1)
    return {'questions': len(a), 'groups': len(parts), 'difference': sum(sums) / len(a),
            'ci95': [means[int(0.025 * rounds)], means[math.ceil(0.975 * rounds) - 1]], 'p': p}
