"""Which citations of LOTUS should be read first? A score from the table alone, without any text.

A pair of plant and paper is at risk when LOTUS records the same compound and paper for many organisms:
the paper mostly studied a few of them. Three scores, looked at on the pairs of the graph whose text names
some species (paper_species.py: `other` against `own`):

    share   s: every compound of a paper has one vote, shared equally by the organisms that LOTUS lists for it
            with this paper; s is the part of the votes that the plant gets. Nothing is fitted. The shares of
            all organisms of a paper add up to 1
    law     share of records whose paper names other species only = 1 - k/n, for n >= 3 organisms listed for
            the same compound and paper. k is the number of listed species that the paper really names.
            For a pair: 1 - k s, with the same k
    risk    logistic regression (L2) on eight features of a pair, FEATURES

Judged by the area under the ROC curve (AUC): the chance that a wrong pair gets a higher score than a right one,
and by how many wrong pairs are met when the pairs are read in the order of the score.
Standard library only.

    python -m vietherb_benchmark.citation_risk --id citation-risk-20270103 --sample lotus-sample-20270103 \
        --read nhan/nhom-r-key.csv nhan/khoa/nhom-r.20270102.csv ...      offline -> data/profiles/<id>.json
"""
import argparse
import collections
import csv
import json
import math
import random
from pathlib import Path

FEATURES = ('organismsPerCompound', 'organismsOfPaper', 'compoundsOfPair', 'compoundsOfPaper', 'congenersInPaper',
            'sharedWithCongener', 'hasOtherPaper', 'papersOfOrganism')
CUTS = 0.1, 0.3, 0.6                # the first two chosen on the 141 plants of the trial, the third on all 300
CLASSES = 0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 1.01
READ = 5, 10, 20, 30, 40, 50, 75    # percent of the pairs read


def table(rows):
    """Indexes of the records. rows: (compound, organism, genus, paper)"""
    of = collections.namedtuple('Table', 'organisms pair paper listed papers genus')(
        *(collections.defaultdict(set) for _ in range(5)), {})
    for compound, organism, genus, paper in rows:
        of.organisms[compound, paper].add(organism)     # organisms listed for a compound and a paper
        of.pair[organism, paper].add(compound)
        of.paper[paper].add(compound)
        of.listed[paper].add(organism)
        of.papers[compound, organism].add(paper)
        of.genus[organism] = genus
    of.papers[None] = collections.Counter(organism for organism, _ in of.pair)
    return of


def features(of, organism, paper):
    compounds, log = of.pair[organism, paper], math.log2
    near = {o for o in of.listed[paper] if o != organism and of.genus[o] == of.genus[organism]}
    n = len(compounds)
    return [sum(log(len(of.organisms[c, paper])) for c in compounds) / n, log(len(of.listed[paper])), log(n), log(len(of.paper[paper])),
            log(1 + len(near)), sum(bool(of.organisms[c, paper] & near) for c in compounds) / n,
            sum(len(of.papers[c, organism]) > 1 for c in compounds) / n, log(of.papers[None][organism])]


def share(of, organism, paper):
    """s of a pair: 1 for a plant alone in its paper, 1/n when n organisms are listed for every compound"""
    return sum(1 / len(of.organisms[c, paper]) for c in of.pair[organism, paper]) / len(of.paper[paper])


def cuts(shares, ys, at=CUTS):
    """What a cut finds: the pairs below it, how many are wrong, and the part of all wrong and all right pairs"""
    wrong, out = sum(ys), []
    for cut in at:
        below = [y for s, y in zip(shares, ys) if s < cut]
        out.append({'below': cut, 'pairs': len(below), 'wrong': sum(below),
                    'precision': round(100 * sum(below) / len(below), 1) if below else None, 'recall': round(100 * sum(below) / wrong, 1),
                    'pairsPercent': round(100 * len(below) / len(ys), 1),
                    'rightFlagged': round(100 * (len(below) - sum(below)) / (len(ys) - wrong), 1)})
    return out


def gains(scores, ys, read=READ):
    """[percent of the wrong pairs met after reading so many percent of the pairs, highest score first].
    Pairs with the same score come in random order: the expected number is used."""
    of, wrong = collections.defaultdict(lambda: [0, 0]), sum(ys)
    for s, y in zip(scores, ys):
        of[s][0] += 1
        of[s][1] += y
    out = []
    for percent in read:
        left, met = percent * len(ys) / 100, 0.0
        for s in sorted(of, reverse=True):
            n, bad = of[s]
            met += bad * min(1, left / n)
            left -= n
            if left <= 0:
                break
        out.append(round(100 * met / wrong, 1))
    return out


def line(shares, ys, k, classes=CLASSES):
    """Wrong pairs found and expected by 1 - k s, in all and by classes of s"""
    expected = [max(0.0, 1 - k * s) for s in shares]
    out = {'found': sum(ys), 'expected': round(sum(expected), 1), 'classes': []}
    for low, high in zip(classes, classes[1:]):
        part = [(y, e) for s, y, e in zip(shares, ys, expected) if low <= s < high]
        if part:
            out['classes'].append({'share': [low, min(high, 1)], 'pairs': len(part), 'found': round(100 * sum(y for y, _ in part) / len(part), 1),
                                   'expected': round(100 * sum(e for _, e in part) / len(part), 1)})
    return out


def fit_law(bins):
    """k of 1 - k/n by least squares over records. bins: {n: (records naming other species, records decided)}, n >= 3.
    Minimizes the sum of m * (share - 1 + k/n)^2."""
    top = sum(m * (1 - other / m) / n for n, (other, m) in bins.items())
    return top / sum(m / n ** 2 for n, (_, m) in bins.items())


def fit(xs, ys, weight=1.0, rounds=25):
    """Logistic regression by Newton's method on standardized features -> a function from features to a probability"""
    d, n = len(xs[0]), len(xs)
    mean = [sum(x[j] for x in xs) / n for j in range(d)]
    spread = [math.sqrt(sum((x[j] - mean[j]) ** 2 for x in xs) / n) or 1.0 for j in range(d)]

    def row(x):
        return [1.0, *((x[j] - mean[j]) / spread[j] for j in range(d))]
    rows, beta = [row(x) for x in xs], [0.0] * (d + 1)
    for _ in range(rounds):
        slope, curve = [0.0] * (d + 1), [[0.0] * (d + 1) for _ in range(d + 1)]
        for r, y in zip(rows, ys):
            p = _sigmoid(sum(b * v for b, v in zip(beta, r)))
            w, e = p * (1 - p), y - p
            for i, v in enumerate(r):
                slope[i] += e * v
                line, wv = curve[i], w * v
                for j in range(i + 1):
                    line[j] += wv * r[j]
        for i in range(d + 1):
            for j in range(i + 1, d + 1):
                curve[i][j] = curve[j][i]
            if i:                                   # no penalty on the constant
                slope[i] -= weight * beta[i]
                curve[i][i] += weight
        step = solve(curve, slope)
        beta = [b + s for b, s in zip(beta, step)]
        if max(map(abs, step)) < 1e-8:
            break

    def risk(x):
        return _sigmoid(sum(b * v for b, v in zip(beta, row(x))))
    risk.beta = beta
    return risk


def _sigmoid(z):
    return 1 / (1 + math.exp(-z)) if z > -700 else 0.0


def solve(a, b):
    """a x = b by elimination with pivots"""
    n, m = len(b), [[*line, v] for line, v in zip(a, b)]
    for i in range(n):
        at = max(range(i, n), key=lambda k: abs(m[k][i]))
        m[i], m[at] = m[at], m[i]
        for k in range(i + 1, n):
            f = m[k][i] / m[i][i]
            m[k] = [x - f * y for x, y in zip(m[k], m[i])]
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / m[i][i]
    return x


def auc(scores, ys):
    """Ties count half."""
    order, wrong = collections.defaultdict(lambda: [0, 0]), sum(ys)
    for s, y in zip(scores, ys):
        order[s][y] += 1
    below, total = 0, 0.0
    for s in sorted(order):
        right_here, wrong_here = order[s]
        total += wrong_here * (below + right_here / 2)
        below += right_here
    return total / (wrong * (len(ys) - wrong))


def folds(groups, k=10, seed=0):
    """Whole groups (genera) go into one of k parts: [set of positions]"""
    names = sorted(set(groups))
    random.Random(seed).shuffle(names)
    at = {g: i % k for i, g in enumerate(names)}
    return [{i for i, g in enumerate(groups) if at[g] == part} for part in range(k)]


def crossed(xs, ys, groups, weight=1.0):
    """The risk of every pair, by a model that saw no pair of its genus"""
    out = [0.0] * len(xs)
    for part in folds(groups):
        risk = fit([x for i, x in enumerate(xs) if i not in part], [y for i, y in enumerate(ys) if i not in part], weight)
        for i in part:
            out[i] = risk(xs[i])
    return out


# --- command line ------------------------------------------------------------

def law_bins(of, kinds):
    """{n: [records naming other species only, records decided]} by organisms listed for the compound and paper"""
    out = collections.defaultdict(lambda: [0, 0])
    for (organism, paper), kind in kinds.items():
        if kind in ('own', 'other'):
            for compound in of.pair[organism, paper]:
                at = out[len(of.organisms[compound, paper])]
                at[0] += kind == 'other'
                at[1] += 1
    return dict(sorted(out.items()))


def law_table(bins, k, edges=(2, 3, 5, 10, 20, None)):
    """Found and predicted shares by size class"""
    out, low = [], 2
    for high in edges:
        part = {n: v for n, v in bins.items() if n >= low and (high is None or n <= high)}
        m = sum(v[1] for v in part.values())
        if m:
            out.append({'organisms': [low, high], 'records': m, 'found': round(100 * sum(v[0] for v in part.values()) / m, 1),
                        'law': round(100 * sum(v[1] * max(0, 1 - k / n) for n, v in part.items()) / m, 1)})
        low = (high or 0) + 1
    return out


def _kinds(path):
    with open(path, encoding='utf-8', newline='') as fh:
        return {(r['qid'], r['reference']): (r['kind'], r['doi'], r['organism_name']) for r in csv.DictReader(fh, delimiter='\t')}


def main(argv=None):
    from .citation_sample import NO, YES
    from .evaluate import load_trial_plants, twin_groups
    from .feasibility import ROOT, _dump
    from .graph_questions import load, local_id
    from .label_page import read
    from .lotus_sample import _lotus
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--id', required=True)
    parser.add_argument('--pilot', default='pilot-papers-20261228')
    parser.add_argument('--sample', help='of lotus_sample.py')
    parser.add_argument('--read', type=Path, nargs='*', default=[], help='the key of the random sample, then the finished sheets')
    args = parser.parse_args(argv)
    derived = ROOT / 'data/derived'
    pilot = _kinds(derived / f'{args.pilot}.tsv')
    sample = _kinds(derived / f'{args.sample}-kinds.tsv') if args.sample else {}
    rows, _, sha256 = _lotus(metadata=False)
    organisms, papers = ({at[i] for at in (*pilot, *sample)} for i in (0, 1))
    of = table((c, q, name.partition(' ')[0], p) for c, q, name, p, _ in rows if p in papers or q in organisms)
    trial = {local_id(taxon) for taxon in load_trial_plants(twin_groups(load(True)[0]))}
    train = [at for at in pilot if pilot[at][0] in ('own', 'other')]
    xs, ys = [features(of, *at) for at in train], [int(pilot[at][0] == 'other') for at in train]
    genera = [of.genus[q] for q, _ in train]
    bins = law_bins(of, {at: v[0] for at, v in pilot.items()})
    k = fit_law({n: v for n, v in bins.items() if n >= 3})
    risk, held_out = fit(xs, ys), crossed(xs, ys, genera)

    def judged(pairs, wrong, score, fitted=None):
        """fitted: risks made without the genera of the pairs; else `score` gives them"""
        new = [features(of, *at) for at in pairs]
        shares, risks = [share(of, *at) for at in pairs], fitted or [score(x) for x in new]
        orders = {'share': [-s for s in shares], 'risk': risks, 'organismsPerCompound': [x[0] for x in new]}
        several = [i for i, x in enumerate(new) if x[1] > 0]
        return {'pairs': len(pairs), 'wrong': sum(wrong), 'auc': {name: round(auc(o, wrong), 3) for name, o in orders.items()},
                'aucPapersOfSeveralOrganisms': {name: round(auc([o[i] for i in several], [wrong[i] for i in several]), 3) for name, o in orders.items()},
                'cuts': cuts(shares, wrong), 'percentRead': READ, 'percentOfWrongFound': {name: gains(o, wrong) for name, o in orders.items()},
                'line': line(shares, wrong, k)}

    def silent(kinds):
        pairs = [at for at in kinds if kinds[at][0] == 'none']
        return {'pairs': len(pairs), 'meanRisk': round(100 * sum(risk(features(of, *at)) for at in pairs) / len(pairs), 1),
                'meanOfLine': round(100 * sum(max(0, 1 - k * share(of, *at)) for at in pairs) / len(pairs), 1),
                'shareBelow': {str(cut): round(100 * sum(share(of, *at) < cut for at in pairs) / len(pairs), 1) for cut in CUTS}}
    out = {'lotusSha256': sha256, 'genera': len(set(genera)), 'law': {'k': round(k, 3), 'pilot': law_table(bins, k)},
           'coefficients': dict(zip(('constant', *FEATURES), (round(b, 3) for b in risk.beta))),
           'aucOfOneFeature': {f: round(auc([x[i] for x in xs], ys), 3) for i, f in enumerate(FEATURES)},
           'pilot': judged(train, ys, None, held_out), 'silentPairs': {'pilot': silent(pilot)}}
    for name, wanted in (('pilotTrialPlants', True), ('pilotOtherPlants', False)):
        part = [i for i, (q, _) in enumerate(train) if (q in trial) == wanted]
        out[name] = {'plants': len({train[i][0] for i in part}),
                     **judged([train[i] for i in part], [ys[i] for i in part], None, [held_out[i] for i in part])}
    if args.read:
        labels = {(r['doi'], r['plant']): r['answer'] for path in args.read[1:] for r in read(path) if r['answer']}
        by_doi = {(doi, name): at for at, (_, doi, name) in pilot.items()}
        pairs = {by_doi[r['doi'], r['plant']]: labels[r['doi'], r['plant']] for r in read(args.read[0])}
        pairs = {at: label for at, label in pairs.items() if label in (YES, NO)}
        seen = {of.genus[q] for q, _ in pairs}
        other = [i for i, g in enumerate(genera) if g not in seen]
        out['reader'] = judged(list(pairs), [int(v == NO) for v in pairs.values()], fit([xs[i] for i in other], [ys[i] for i in other]))
    if sample:
        new = [at for at in sample if sample[at][0] in ('own', 'other')]
        out['sample'] = judged(new, [int(sample[at][0] == 'other') for at in new], risk)
        found = law_bins(of, {at: v[0] for at, v in sample.items()})
        out['law'] |= {'sample': law_table(found, k), 'sampleOwnK': round(fit_law({n: v for n, v in found.items() if n >= 3}), 3)}
        out['silentPairs']['sample'] = silent(sample)
    _dump(ROOT / 'data/profiles' / f'{args.id}.json', out)
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
