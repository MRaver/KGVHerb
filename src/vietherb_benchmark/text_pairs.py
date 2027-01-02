"""Plants and compounds that a title or abstract names together, with and without a record.

Group V of docs/BENCHMARK_DESIGN.md asks whether a source states that a compound occurs in a
plant. If the yes questions are recorded pairs whose paper names both, and the no questions
are pairs without a record, then a search for the two names answers nearly all of them. So
the pairs are sorted first, and the questions can be drawn from every kind:

    recorded    a paper recorded for the pair names both
    elsewhere   the pair is recorded, but the papers that name both are others
    unrecorded  a paper names both and there is no record: a trap when the text does not
                state the pair, a gap in LOTUS when it does

A fourth kind catches a system that trusts every record. No text names the two together, and

    otherSpecies    no paper recorded for the pair names the plant, but one names the compound
                    and another species of the genus (docs/PAPER_SPECIES_CHECK.md)

A system that uses the same rule to check a record gets this kind right by construction. The
questions show what trusting the records costs the others, not how good such a check is.

What a text states only a reader can tell. A name inside a longer one does not count
(pinocembrin-7-O-rutinoside is not pinocembrin); solvents, elements and names of whole
classes are left out. Stereoisomers count as one compound.

    counts  offline, from the abstracts of both snapshots in data/raw/papers: writes
            data/profiles/<id>.json and every pair named together to data/derived/<id>.tsv
    sample  offline: a mixed list of pairs with their texts for a reader who does not see
            the kind, and the key apart. Both go to .tmp: abstracts are not redistributed.
            Only pairs with a single text are drawn: otherwise a "no" for one text would not
            answer the question, and a system could cite a text that nobody has read.
            How to read: docs/annotation/SOURCE_LABEL_GUIDE.md; its examples are not drawn.
            --part trial takes plants that will hardly be in the pilot, so that trying out the
            guide and the method uses up no question of the test. --part benchmark takes the
            plants of the pilot, and for otherSpecies every plant that is not for the trial. Texts
            of the sheets in --shown are not drawn again.
    reread  a seeded fifth of a finished sheet, blank again and in another order, in .tmp: for
            the same reader to answer at least 14 days later
    second  a blank copy of a sheet in another random order, for a second person. The first need not be
            done. The second may stop anywhere: what they have read by then is a random part of the list
    agree   compares two sheets, of two readers or of one reader twice: kappa, where they
            differ, what is kept. The second may hold only a part of the first
    questions  the pairs that one finished sheet, or both sheets, answer "có" or "không", as a
            question file for vietherb_benchmark.evaluate and vietherb_graphrag. Without sheets:
            every otherSpecies pair of --part, unread, taken as "no": only to try out a method,
            never to report a result.
"""
import argparse
import collections
import csv
import functools
import json
import random
import re
from pathlib import Path

from vietherb_enrichment.acquire import _hashes
from vietherb_enrichment.book_sheet import SHEET as PILOT, read_table
from vietherb_enrichment.pilot_pool import SHEET_COLUMNS
from vietherb_enrichment.vho_taxa import VHO_NS, rank_heuristic
from vietherb_ontology.pipeline import IntegrityError

from . import graph_questions as gq
from . import paper_species as ps
from .evaluate import PRESENCE, load_trial_plants, twin_groups, write_lines
from .feasibility import MIN_ABSTRACT, ROOT, SEED, _dump, plain
from .metrics import cohen_kappa

SNAPSHOTS = {'europepmc': 'pilot-papers-europepmc-20261228', 'openalex': 'pilot-papers-20261228'}
SYNONYMS = ROOT / 'tools/paper_species_checks_20261228/ambiguous_synonyms.tsv'
FIRST = (48, 32)        # rows of pool A and B: the pilot if the book had every plant of them
LIST_SIZE = 2, 10       # compounds of one plant in one paper, for a question that asks for all
KINDS = ('recorded', 'elsewhere', 'unrecorded')
DRAWN = ('recorded', 'unrecorded', 'otherSpecies')
LABELS = ('có', 'không', 'không rõ')
EXAMPLES = ROOT / 'data/annotation/source-label-examples.tsv'
LIMITS = {'plant': 4, 'compound': 2, 'text': 2}     # most pairs of one kind in a reading list
SHEET = ('item', 'compound', 'plant', 'plant_in_text', 'doi', 'title', 'abstract', 'answer', 'note')
KEY = ('item', 'kind', 'compound_key', 'plant_id')
QUESTION = ('Theo tóm tắt các bài báo mà KGVHerb dẫn, chất {} có được tìm thấy trong cây {} không? '
            'Nếu có thì nêu bài báo.')
# Asking whether a plant contains one of these makes no sense: abstracts name them as
# solvents, salts or metals.
NOT_ASKED = set('''methanol ethanol butanol 1-butanol propanol 2-propanol isopropanol hexane n-hexane
pentane cyclohexane cyclopentane heptane chloroform dichloromethane benzene toluene acetone
acetonitrile pyridine tetrahydrofuran water methane oxygen nitrogen hydrogen carbon sodium potassium
calcium magnesium iron copper zinc lead manganese cadmium mercury silver gold nickel cobalt
aluminum chlorine iodine phosphorus sulfur'''.split()) | {
    'ethyl acetate', 'acetic acid', 'formic acid', 'hydrogen peroxide', 'carbon dioxide', 'ammonia'} | {
    # groups or mixtures that LOTUS lists under one structure
    'saponin', 'triglyceride', 'proanthocyanidin', 'procyanidin', 'ellagitannin', 'ginsenosides', 'pectin',
    'silymarin', 'hexose', 'acetal', 'benzofuran', 'isoflavan', '7-o-beta-d-glucopyranoside'}

_H = r'‐‑‒–−\-'         # hyphens and dashes, for use inside [...]
_STEREO = re.compile(rf"(?:\((?:alpha|beta|[0-9rsez,'\s+±/{_H}])+\)|\b(?:dl?|l|r|s|e|z|cis|trans|rac|ent))[{_H}]\s?$")
_ENZYME = ('synth|synthet|reduct|transfer|oxid|oxygen|hydrol|hydroxyl|kin|phosphat|phosphoryl|ester|isomer|lig|'
           'mut|carboxyl|cycl|hydrogen|ly|glucosid|galactosid')
_LONGER = re.compile(rf"""
    [{_H}](?!(?:induced|treated|stimulated|challenged|rich|enriched|containing|producing|free|deficient)\b)[a-z0-9(\[]
    | \s?\d[\d,'′\s]*[{_H}]                                   # quercetin 3-O-glucoside
    | \s(?:\w*yl\s)?(?:alkaloid|(?:mono|sesqui|di|tri)terpen|terpenoid|steroid|derivative|analog|glycoside
        |glucoside|ester|ether|skeleton|moiet|nucle|dinucle|ring|unit|residue|backbone|type|famil|pathway
        |(?:mono|di|tri)phosphate)[a-z]*\b                  # indole alkaloids, limonexic acid methyl ether
    | \s(?:(?:hydroper|per|ep|di)?oxide|(?:mono|di|tri|tetra)?acetate|\w*oside|glucuronide)s?\b      # ergosterol peroxide
    | (?:\s?\([^()]{{1,15}}\))?[\s{_H}]+(?:[\w-]+\s+)?[\w-]*(?:{_ENZYME})ases?\b     # glutathione (GSH) S-transferase
    """, re.VERBOSE)


# --- names in texts ----------------------------------------------------------

def stands_alone(text, start, end):
    """The name at text[start:end] is not part of a longer chemical name. text: plain()."""
    before = text[max(0, start - 40):start]
    while (shorter := _STEREO.sub('', before)) != before:
        before = shorter
    # feruloyl octopamine, cyclic adenosine monophosphate
    return not re.search(rf'(?:[{_H}\])]|yl\s|\bcyclic\s)$', before) and not _LONGER.match(text, end)


def is_generic(name, class_names, genera=()):
    """A solvent or element, the name of a whole class ('Flavonol', 'Abietane') or of a genus: a
    text that names the plant Senna sophera does not name the compound 'Senna'."""
    word = plain(name).strip()
    return word in NOT_ASKED or word.removesuffix('s') in class_names or word.capitalize() in genera


def class_words(names):
    """Class names in the singular, and the first word of longer ones: 'Carbazole alkaloids'
    makes both 'carbazole alkaloid' and 'carbazole' names of a class."""
    out = set()
    for name in map(plain, names):
        out |= {name.removesuffix('s'), name.split()[0].removesuffix('s')}
    return out


class CompoundNames:
    """Finds compounds by name. names: (compound, name) pairs; a name that fits several
    compounds is left out."""

    def __init__(self, names):
        by_key = collections.defaultdict(dict)
        for compound, name in names:
            tokens = re.findall('[a-z0-9]+', plain(name))
            if tokens:
                by_key[''.join(tokens)].setdefault(compound, (name, re.compile(
                    '(?<![a-z0-9])' + '[^a-z0-9]*'.join(tokens) + '(?![a-z0-9])')))
        self.by_key = {k: v for k, v in by_key.items() if len(v) == 1}
        self.shared = len(by_key) - len(self.by_key)
        self.longest = max(map(len, self.by_key), default=0)

    def __call__(self, text):
        """{compound: name} for the names that stand alone somewhere in the text."""
        text, found = plain(text), {}
        tokens = re.findall('[a-z0-9]+', text)
        keys = set()
        for i in range(len(tokens)):
            key = ''
            for token in tokens[i:]:
                key += token
                if len(key) > self.longest:
                    break
                if key in self.by_key:
                    keys.add(key)
        for key in sorted(keys):
            for compound, (name, pattern) in self.by_key[key].items():
                if any(stands_alone(text, *m.span()) for m in pattern.finditer(text)):
                    found.setdefault(compound, name)
        return found


def written_names(text, own, known):
    """The binomials of the text that mean this plant: one of its names `own`, or a misspelling
    of one that is no other species."""
    return {(g, e) for g, e in ps.species_in(text, {g for g, _ in own}, known, own)
            if (g, e) in own or (e not in known.get(g, ()) and any(
                g == h and ps.same_epithet(e, f) for h, f in own))}


class PlantNames:
    """Finds plants by name. own: {plant id: {(genus, epithet)}}"""

    def __init__(self, own, known):
        self.own, self.known = own, known
        self.genera = collections.defaultdict(set)
        for plant, names in own.items():
            for genus, _ in names:
                self.genera[genus.lower()].add(plant)

    def __call__(self, text):
        low = text.lower()
        near = set().union(*(plants for genus, plants in self.genera.items() if genus in low))
        return {p for p in near if written_names(text, self.own[p], self.known)}


# --- pairs -------------------------------------------------------------------

def named_together(texts, find_compounds, find_plants):
    """{(compound, plant): {DOI: compound name as listed}}; texts: {DOI: text}."""
    out = collections.defaultdict(dict)
    for doi, text in texts.items():
        plants = find_plants(text)
        for compound, name in (find_compounds(text) if plants else {}).items():
            for plant in plants:
                out[compound, plant][doi] = name
    return dict(out)


def sort_pairs(together, papers):
    """{pair: kind}. papers: {(compound, plant): DOIs of its records}."""
    return {pair: 'unrecorded' if pair not in papers else
            'recorded' if papers[pair] & dois.keys() else 'elsewhere'
            for pair, dois in together.items()}


def complete_lists(together, papers):
    """{(plant, DOI): compounds} where the text names every compound recorded for them."""
    recorded = collections.defaultdict(set)
    for (compound, plant), dois in papers.items():
        for doi in dois:
            recorded[plant, doi].add(compound)
    return {at: compounds for at, compounds in recorded.items()
            if LIST_SIZE[0] <= len(compounds) <= LIST_SIZE[1]
            and all(at[1] in together.get((c, at[0]), ()) for c in compounds)}


def about_another_species(papers, sort, names_in):
    """{(compound, plant): {DOI: compound name as listed}} of the records without a paper that
    names the plant, for the papers that name the compound, if one of them names another
    species of the genus. A paper that names no species counts as a text of the pair too: it
    may call the plant by its common name, so a reader would have to see it.
    sort: {(plant, DOI): own, other, none or noText}, as in paper_species; names_in(DOI):
    {compound: name} in that text."""
    out = {}
    for (compound, plant), cited in papers.items():
        if all(sort.get((plant, p)) in ('other', 'none') for p in cited):
            texts = {doi: names_in(doi)[compound] for doi in cited if compound in names_in(doi)}
            if any(sort[plant, doi] == 'other' for doi in texts):
                out[compound, plant] = texts
    return out


def with_one_text(together, shown=()):
    """{pair: (DOI, compound name)} of the pairs with a single text that is not in `shown`."""
    return {pair: next(iter(dois.items())) for pair, dois in together.items()
            if len(dois) == 1 and not dois.keys() & set(shown)}


def in_parts(texts, trial):
    """The pairs of with_one_text by part. A text that also holds a pair of the benchmark is
    not shown in the trial."""
    benchmark = {pair: x for pair, x in texts.items() if pair[1] not in trial}
    kept = {doi for doi, _ in benchmark.values()}
    return {'trial': {pair: x for pair, x in texts.items() if pair[1] in trial and x[0] not in kept},
            'benchmark': benchmark}


def for_the_benchmark(texts, kind, pilot):
    """What the reading list is drawn from: questions about a plant are about the pilot; records
    whose paper is about another species are too few there and come from every plant of the test."""
    return {pair: x for pair, x in texts.items() if kind[pair] == 'otherSpecies' or pair[1] in pilot}


def silent_partners(pairs, papers, close):
    """{(compound, plant): [plants close to it without a record of the compound]}. Question
    type K1 asks the same question about one of those."""
    has = collections.defaultdict(set)
    for compound, plant in papers:
        has[compound].add(plant)
    return {(c, t): sorted(close[t] - has[c]) for c, t in pairs}


def size(pairs):
    return {'pairs': len(pairs), 'compounds': len({c for c, _ in pairs}), 'plants': len({t for _, t in pairs})}


def counts(together, papers, close):
    kind = sort_pairs(together, papers)
    lists = complete_lists(together, papers)
    out = {k: size([p for p, x in kind.items() if x == k]) for k in KINDS}
    partners = silent_partners([p for p, x in kind.items() if x == 'recorded'], papers, close)
    silent = {(c, x) for (c, _), xs in partners.items() for x in xs}
    out['papersNamingEveryRecordedCompound'] = {
        'plantPaperPairs': len(lists), 'plants': len({t for t, _ in lists}),
        'bySize': dict(sorted(collections.Counter(map(len, lists.values())).items()))}
    out['silentPartnersOfTheRecorded'] = {
        'recordedPairsWithOne': sum(map(bool, partners.values())), 'pairs': len(silent),
        'ofThemNamedTogether': sum(p in together for p in silent)}
    return out


def draw(pairs, sizes, seed=SEED):
    """A mixed, seeded list; pairs: {(compound, plant): (kind, DOI of its text)}, sizes: {kind:
    how many}. No plant, compound or text may fill a kind: a few plants hold a quarter of the
    pairs without a record, an assay reagent that is always a trap gives the answer away, and
    LOTUS cites one paper on Euphorbia micractina for 31 species of the genus."""
    rng = random.Random(seed)
    out = []
    for kind, size in sizes.items():
        used, chosen = collections.Counter(), []
        candidates = sorted(p for p, (x, _) in pairs.items() if x == kind)
        for c, t in rng.sample(candidates, len(candidates)):
            holds = {'plant': t, 'compound': c, 'text': pairs[c, t][1]}.items()
            if len(chosen) < size and all(used[x] < LIMITS[x[0]] for x in holds):
                chosen.append(((c, t), kind))
                used.update(holds)
        if len(chosen) < size:
            raise IntegrityError(f'Only {len(chosen)} of {size} {kind} pairs fit the limits {LIMITS}')
        out += chosen
    rng.shuffle(out)
    return out


def finished(rows):
    """The rows, if every item has one of the labels."""
    if odd := {r['item']: r['answer'] for r in rows if r['answer'].casefold() not in LABELS}:
        raise IntegrityError(f"Mục nào cũng phải có nhãn {' / '.join(LABELS)}. Còn thiếu hoặc ghi khác: {odd}")
    return rows


def reread(rows, seed=SEED):
    """A fifth of a finished sheet, without its answers and in another order."""
    rows = sorted(finished(rows), key=lambda r: r['item'])
    return [{**r, 'answer': '', 'note': ''} for r in random.Random(seed).sample(rows, -(-len(rows) // 5))]


def second_reader(rows, size=None, seed=SEED):
    """All rows, or `size` of them, blank and in another order. Says nothing about the first reader."""
    rows = sorted(rows, key=lambda r: int(r['item']))
    return [{**r, 'answer': '', 'note': ''} for r in random.Random(seed).sample(rows, size or len(rows))]


def agreement(first, second, kinds):
    """Two readings of one list. first, second: sheet rows, the second may lack items; kinds:
    {item: kind}. A pair is kept when both gave the same answer; blank items do not count."""
    a, b = ({r['item']: r for r in rows} for rows in (first, second))
    if any(len(x) != len(rows) for x, rows in ((a, first), (b, second))) or not b.keys() <= a.keys() or any(
            a[i][c] != b[i][c] for i in b for c in ('compound', 'plant', 'doi')) or not a.keys() <= kinds.keys():
        raise IntegrityError('The sheets and the key do not hold the same list of pairs')
    given = {i: (a[i]['answer'].casefold(), b[i]['answer'].casefold()) for i in b}
    odd = {i: x for i, x in given.items() if not set(x) <= {'', *LABELS}}
    if odd:
        raise IntegrityError(f"Nhãn phải là {' / '.join(LABELS)}. Các mục ghi khác: {odd}")
    both = {i: x for i, x in given.items() if all(x)}
    kept = collections.defaultdict(collections.Counter)
    for i, (x, y) in both.items():
        if x == y:
            kept[x][kinds[i]] += 1
    return {**cohen_kappa(both.values()), 'notInSecond': len(a) - len(b),
            'blank': [i for i in given if i not in both],
            'differ': {i: list(x) for i, x in both.items() if x[0] != x[1]},
            'kept': {answer: dict(n) for answer, n in sorted(kept.items())}}


def as_questions(pairs, plant_name, twins):
    """pairs: (compound, plant, name of the compound in the text, DOI, kind, a text states it).
    The type tells whether the KG has a record that no paper supports (V2) or not (V1)."""
    out, number = [], collections.Counter()
    for compound, plant, name, doi, kind, stated in pairs:
        type_ = 'V2' if kind == 'otherSpecies' else 'V1'
        number[type_] += 1
        out.append({'id': f'{type_}-{number[type_]:03}', 'type': type_,
                    'question': QUESTION.format(name, plant_name[plant]),
                    'parameters': {'compound': compound, 'taxon': plant},
                    'names': {'compound': name, 'taxon': plant_name[plant]}, 'subject': twins.get(plant, plant),
                    'asksFor': 'yes', 'gold': True if stated else None, 'papers': {'yes': [doi]} if stated else {}})
    return out


def read_alike(first, second, key):
    """The input of as_questions, from the sheets of two readers and the key. With one reader,
    first and second are the same sheet."""
    if len(first) != len(second):
        raise IntegrityError('Both readers must have read the whole list')
    key = {r['item']: r for r in key}
    agreement(first, second, {i: r['kind'] for i, r in key.items()})        # refuses odd sheets
    other = {r['item']: r['answer'].casefold() for r in second}
    return [(key[i]['compound_key'], key[i]['plant_id'], r['compound'], r['doi'], key[i]['kind'], label == 'có')
            for r in first for i, label in [(r['item'], r['answer'].casefold())]
            if label == other[i] and label in ('có', 'không')]


# --- inputs ------------------------------------------------------------------

def load_texts():
    """{DOI: (title, abstract)}, one text per paper: from Europe PMC when it has an abstract,
    else from OpenAlex."""
    lotus = json.loads((ROOT / 'data/manifests' / f"{SNAPSHOTS['openalex']}.json")
                       .read_text(encoding='utf-8'))['inputs']['lotusFrozenSha256']
    texts = {}
    for source in ('openalex', 'europepmc'):
        for doi, found in ps.load_abstracts(SNAPSHOTS[source], lotus).items():
            title, abstract = found[source]
            if doi and (doi not in texts or len(abstract) >= MIN_ABSTRACT):
                texts[doi] = title, abstract
    return texts


def plant_names(plants):
    """{plant id: names}: the LOTUS name and the synonyms GBIF gives to that species only."""
    out = {}
    for plant, name in plants.items():
        own = ps.binomial(name)
        out[plant] = {own} if own else set()
    with open(SYNONYMS, encoding='utf-8', newline='') as fh:
        safe = [r for r in csv.DictReader(fh, delimiter='\t') if r['verdict'] == 'thisSpeciesOnly']
    rows = {r['row']: f'wikidata:{q}' for q, r in ps._taxa().items()}
    for r in safe:
        if rows[r['row']] in out:
            out[rows[r['row']]].add(ps.binomial(r['synonym_in_text']))
    return out


class Pool:
    """Everything the two commands need, for the sheet species or the first rows only."""

    def __init__(self, limits, texts, known):
        plan, facts, (_, merged, *_) = gq.load(True, limits)
        doi = {r: d.lower() for r, d in merged.doi.items()}
        self.name = facts.name
        self.papers = {pair: {doi.get(r, r) for r in refs} for pair, refs in merged.papers.items()}
        cited = set().union(*self.papers.values())
        self.texts = {d: t for d, t in texts.items() if d in cited}
        classes = class_words(e['name'] for e in plan.entities if e['kind'] == 'ChemicalClass')
        names = {(gq.skeleton(c), facts.name[c]) for c in facts.of_compound if facts.readable([c])}
        generic = {n for _, n in names if is_generic(n, classes, known)}
        self.asked = CompoundNames(sorted(n for n in names if n[1] not in generic))
        self.generic = sorted(generic)
        self.plants = PlantNames(plant_names({t: facts.name[t] for t in facts.of_taxon}), known)
        text = {d: '. '.join(t) for d, t in self.texts.items()}
        compounds_in, plants_in = functools.cache(self.asked), functools.cache(self.plants)
        self.together = named_together(text, compounds_in, plants_in)
        family = {t: {v for v in facts.vho[t] if v.startswith(VHO_NS)
                      and rank_heuristic(v[len(VHO_NS):]) == 'family'} for t in facts.of_taxon}
        self.close = {t: {x for x in family if x != t and family[x] & family[t]} for t in family}
        self.sort = _papers_sorted() | {(t, d): 'own' for d, x in text.items() for t in plants_in(x)}
        self.twins = twin_groups(plan)
        # For twins and unresolved names it is open whether the other name is another species.
        self.unclear = self.twins.keys() | {t for t in family if not facts.vho[t]}
        found = about_another_species(self.papers, self.sort, lambda d: compounds_in(text[d]))
        self.other_species = {(c, t): dois for (c, t), dois in found.items()
                              if t not in self.unclear and (c, t) not in self.together}
        self.kind = sort_pairs(self.together, self.papers) | dict.fromkeys(self.other_species, 'otherSpecies')
        self.texts_of = self.together | self.other_species

    def other_names(self, plant, doi):
        """What the text calls the plant, when it does not use the name in the KG."""
        found = written_names('. '.join(self.texts[doi]), self.plants.own[plant], self.plants.known)
        return '' if ps.binomial(self.name[plant]) in found else '; '.join(sorted(map(' '.join, found)))

    def counts(self):
        return {'plants': len(self.close), 'papers': len(self.texts),
                'papersWithAnAbstract': sum(len(a) >= MIN_ABSTRACT for _, a in self.texts.values()),
                'names': {'askedFor': len(self.asked.by_key), 'sharedByTwoCompounds': self.asked.shared,
                          'generic': len(self.generic)}, **counts(self.together, self.papers, self.close),
                'otherSpecies': size(self.other_species), 'withOneText': self.by_kind(with_one_text(self.texts_of))}

    def by_kind(self, pairs):
        return {k: size([p for p in pairs if self.kind[p] == k]) for k in DRAWN}

    def parts(self, shown=()):
        return in_parts(with_one_text(self.texts_of, shown), load_trial_plants(self.twins))


def _papers_sorted():
    """{(plant id, DOI): kind}, as paper_species sorted them by the texts of OpenAlex."""
    with open(gq.PAPERS, encoding='utf-8', newline='') as fh:
        return {(f"wikidata:{r['qid']}", r['doi'].lower()): r['kind'] for r in csv.DictReader(fh, delimiter='\t')}


def _examples():
    """DOIs of the texts that the guide shows."""
    with open(EXAMPLES, encoding='utf-8', newline='') as fh:
        return {r['doi'] for r in csv.DictReader(fh, delimiter='\t')}


def _pool(limits):
    csv.field_size_limit(1 << 30)
    _, organisms, _, _ = ps._lotus({})
    own, _ = ps._own_names()
    known = ps.known_epithets(organisms | {' '.join(b) for names in own.values() for b in names})
    return Pool(limits, load_texts(), known)


def main(argv=None):
    from concurrent.futures import ProcessPoolExecutor
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('counts', 'sample', 'reread', 'second', 'agree', 'questions'))
    parser.add_argument('--id', help='for counts, sample and reread, e.g. text-pairs-20261228')
    parser.add_argument('--sizes', nargs=3, type=int, default=(10, 34, 6),
                        metavar=('RECORDED', 'UNRECORDED', 'OTHER_SPECIES'), help='for sample')
    parser.add_argument('--part', choices=('trial', 'benchmark'), default='trial',
                        help='for sample, and for questions without sheets: which plants')
    parser.add_argument('--seed', type=int, default=SEED, help='for sample, reread and second')
    parser.add_argument('--sheets', nargs='+', type=Path, metavar='CSV', default=[],
                        help='two for agree, one or two for questions, one for reread and second')
    parser.add_argument('--out', type=Path, help='second: new file')
    parser.add_argument('--size', type=int, help='second: only so many items')
    parser.add_argument('--shown', nargs='+', type=Path, metavar='CSV', default=[],
                        help='for sample: sheets that were read before')
    parser.add_argument('--key', type=Path, help='for agree and questions')
    parser.add_argument('--questions', type=Path, help='for questions: the file to write, JSON Lines')
    args = parser.parse_args(argv)
    sheets = [read_table(p, SHEET) for p in args.sheets]
    if args.command == 'agree':
        if len(sheets) != 2 or not args.key:
            parser.error('agree needs two --sheets and --key')
        kinds = {r['item']: r['kind'] for r in read_table(args.key, KEY)}
        print(json.dumps(agreement(*sheets, kinds), ensure_ascii=False, indent=2))
        return
    if args.command == 'questions':
        if not args.questions or bool(sheets) != bool(args.key) or len(sheets) > 2:
            parser.error('questions needs --questions, and one or two --sheets and --key together')
        if len(sheets) == 1:
            sheets.append(finished(sheets[0]))
        pairs = read_alike(*sheets, read_table(args.key, KEY)) if sheets else None
        pool = _pool(None)
        if pairs is None:
            pairs = [(c, t, name, doi, 'otherSpecies', False)
                     for (c, t), (doi, name) in sorted(pool.parts(_examples())[args.part].items())
                     if pool.kind[c, t] == 'otherSpecies']
        out = as_questions(pairs, pool.name, pool.twins)
        write_lines(args.questions, out)
        print(json.dumps(collections.Counter(f"{q['type']} {'yes' if q['gold'] else 'no'}" for q in out)))
        return
    if args.command == 'second':
        if len(sheets) != 1 or not args.out:
            parser.error('second needs one sheet in --sheets, and --out')
        rows = second_reader(sheets[0], args.size, args.seed)
        with args.out.open('x', encoding='utf-8-sig', newline='') as fh:
            w = csv.DictWriter(fh, SHEET)
            w.writeheader()
            w.writerows(rows)
        print(f'{len(rows)} of {len(sheets[0])} items in {args.out.name}')
        return
    if not re.fullmatch('[a-z0-9-]+', args.id or ''):
        raise IntegrityError('Id must be lowercase letters, digits and dashes')
    if args.command == 'reread':
        if len(sheets) != 1:
            parser.error('reread needs one sheet in --sheets')
        rows = reread(sheets[0], args.seed)
        with (ROOT / '.tmp' / f'{args.id}-sheet.csv').open('x', encoding='utf-8-sig', newline='') as fh:
            w = csv.DictWriter(fh, SHEET)
            w.writeheader()
            w.writerows(rows)
        print(f'{len(rows)} of {len(sheets[0])} items in {args.id}-sheet.csv')
        return
    if args.command == 'counts':
        with ProcessPoolExecutor(2) as pool:
            every, first = pool.map(_pool, (None, FIRST))
        inputs = {f'{source}ManifestSha256': _hashes(ROOT / 'data/manifests' / f'{s}.json')['sha256']
                  for source, s in SNAPSHOTS.items()}
        result = {'inputs': {**inputs, 'synonymsSha256': _hashes(SYNONYMS)['sha256'],
                             'pilotPapersSha256': _hashes(gq.PAPERS)['sha256'],
                             'vietnamPresenceSha256': _hashes(PRESENCE)['sha256']},
                  'all300': every.counts(), 'first80': first.counts(),
                  'withOneTextByPart': {part: every.by_kind(pairs)
                                        for part, pairs in every.parts(_examples()).items()}}
        _dump(ROOT / 'data/profiles' / f'{args.id}.json', result)
        rows = {r['name']: r['row'] for r in ps._taxa().values()}
        with open(ROOT / 'data/derived' / f'{args.id}.tsv', 'w', encoding='utf-8', newline='') as fh:
            w = csv.writer(fh, delimiter='\t', lineterminator='\n')
            w.writerow(('row', 'organism_name', 'compound', 'compound_name', 'kind', 'dois'))
            for (c, t), dois in sorted(every.together.items()):
                w.writerow((rows[every.name[t]], every.name[t], c, min(dois.values()), every.kind[c, t],
                            ' '.join(sorted(dois))))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    pool = _pool(None)
    text = pool.parts(_examples() | {r['doi'] for p in args.shown for r in read_table(p, SHEET)})[args.part]
    if args.part == 'benchmark':
        text = for_the_benchmark(text, pool.kind, {f"wikidata:{r['qid']}" for r in read_table(PILOT, SHEET_COLUMNS)})
    chosen = draw({p: (pool.kind[p], doi) for p, (doi, _) in text.items()}, dict(zip(DRAWN, args.sizes)), args.seed)
    sheet, key = ((ROOT / '.tmp' / f'{args.id}-{part}.csv').open('x', encoding='utf-8-sig', newline='')
                  for part in ('sheet', 'key'))
    with sheet, key:
        read, answer = csv.writer(sheet), csv.writer(key)
        read.writerow(SHEET)
        answer.writerow(KEY)
        for i, ((c, t), k) in enumerate(chosen, start=1):
            doi, name = text[c, t]
            read.writerow((i, name, pool.name[t], pool.other_names(t, doi), doi, *pool.texts[doi], '', ''))
            answer.writerow((i, k, c, t))
    print(f'{len(chosen)} items in {Path(sheet.name).name}, their kinds in {Path(key.name).name}')


if __name__ == '__main__':
    main()
