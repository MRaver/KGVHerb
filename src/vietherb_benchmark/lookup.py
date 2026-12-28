"""A reference system without a language model: it looks up the names a question contains.

It finds the plants, compounds, chemical classes, families and DOIs that occur in the question
under a name the KG knows, and returns what is joined to all of them by a record or a class.
Of the wording it reads two things: "cây nào" asks for plants and "bao nhiêu" for a number;
anything else asks for compounds.

A question type that this answers needs no reasoning, only the right names. Results on such a
type say little about how well a method reasons (docs/BENCHMARK_DESIGN.md, section 4).
"""
import collections
import re

from .feasibility import plain


def name_key(text):
    """'β-Amyrin' and 'beta-amyrin' give one key: letters and digits only, Greek spelled out."""
    return ' '.join(re.findall('[a-z0-9]+', plain(text)))


def species_key(name):
    """name_key of a scientific name without its author. The hybrid sign is dropped; the part
    after 'var.' or 'subsp.' is kept, because it may name another plant."""
    words = [w for w in name.split() if w not in ('×', 'x')]
    words = words[:2] + [x for rank, epithet in zip(words[2:], words[3:])
                         if rank in ('var.', 'subsp.', 'ssp.', 'f.') and epithet.islower()
                         for x in (rank, epithet)]
    return name_key(' '.join(words))


class Linker:
    """The entities that a text names: {kind: [ids one name may mean, for each name found]}, with
    the kinds 'compounds', 'taxa', 'classes' (NPClassifier or VHO) and 'papers'. Names are
    compared by letters and digits only, and the longest one wins."""

    def __init__(self, facts, other_names=None):
        """other_names: {taxon id: synonyms}, used where no plant of the KG has that name."""
        self.index = {}
        self.papers = {doi.lower(): r for r, doi in facts.doi.items()}
        classes = set().union(*facts.classes.values(), *facts.vho.values())
        synonyms = [(species_key(n), 'taxa', t) for t in facts.of_taxon for n in (other_names or {}).get(t, ())]
        for names in ([(species_key(facts.name[t]), 'taxa', t) for t in facts.of_taxon]
                      + [(name_key(facts.name[c]), 'compounds', c) for c in facts.of_compound if c in facts.name]
                      + [(name_key(facts.label(k)), 'classes', k) for k in classes], synonyms):
            new = collections.defaultdict(lambda: collections.defaultdict(set))
            for key, kind, entity in names:
                if key:
                    new[tuple(key.split())][kind].add(entity)
            self.index = {**new, **self.index}
        self.longest = max(map(len, self.index), default=0)

    def __call__(self, text):
        found = collections.defaultdict(list)
        for doi in re.findall(r'10\.\d{4,9}/\S+', text):
            text = text.replace(doi, ' ')
            while doi and doi.lower() not in self.papers and doi[-1] in '.,;:?!)':
                doi = doi[:-1]
            if doi.lower() in self.papers:
                found['papers'].append({self.papers[doi.lower()]})
        words, i = name_key(text).split(), 0
        while i < len(words):
            size = next((n for n in range(min(self.longest, len(words) - i), 0, -1)
                         if tuple(words[i:i + n]) in self.index), 0)
            for kind, ids in self.index[tuple(words[i:i + size])].items() if size else ():
                found[kind].append(ids)
            i += size or 1
        return found


def look_up(text, facts, link):
    """{entity asked for: papers of its records}; empty when the text names no starting point."""
    found, plants = link(text), 'cây nào' in text
    start, near = ('compounds', facts.of_compound) if plants else ('taxa', facts.of_taxon)
    joined = []
    for ids in found[start]:
        joined.append(collections.defaultdict(set))
        for named in ids:
            for x in near[named]:
                papers = facts.papers[(named, x) if plants else (x, named)]
                for cited in found['papers']:
                    papers = papers & cited
                belongs = facts.vho.get(x, set()) | facts.classes.get(x, set())
                if papers and all(belongs & group for group in found['classes']):
                    joined[-1][x] |= papers
    everywhere = set.intersection(*map(set, joined)) if joined else ()
    return {x: set().union(*(records[x] for records in joined)) for x in everywhere}


def answer_lookup(questions, facts, other_names=None):
    link, out = Linker(facts, other_names), []
    for q in questions:
        found = look_up(q['question'], facts, link)
        if 'bao nhiêu' in q['question']:
            out.append({'id': q['id'], 'answer': len(found) or None})
        else:
            out.append({'id': q['id'], 'answer': sorted(found) or None,
                        'citations': {x: sorted(papers) for x, papers in sorted(found.items())}})
    return out
