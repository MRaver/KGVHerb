"""The evidence on "does this compound occur in this plant?", the same for every system.

records  the papers that the KG cites for the pair. Each has a level, which comes from matching
         names in its title and abstract, without a language model:
             toRead        names the compound: only reading tells what it says about the plant
             rightPlant    names the plant, not the compound
             otherSpecies  of the plant's genus only another species: no support for the record
             open          no text, no species named, or a synonym that may mean another species
search   what every system that reads texts gets: first the texts that name both, then those that
         BM25 finds, up to SEARCHED. Questions of group V were chosen with the same matching, so
         this search never misses their text. A system with another search would look worse for
         that reason alone (docs/METHOD_DESIGN.md, section 5).

A pack holds all of this for one question as plain JSON data. It contains abstracts, which are
not redistributed: keep packs in .tmp.
"""
from vietherb_benchmark.bm25 import Bm25

SEARCHED = 10
CITED = 10          # texts of cited papers at most; those that name the compound come first


class Evidence:
    def __init__(self, pool, searched=SEARCHED):
        """pool: vietherb_benchmark.text_pairs.Pool. A compound is an InChIKey skeleton there."""
        self.pool, self.searched = pool, searched
        self.text = {doi: '. '.join(t) for doi, t in pool.texts.items()}
        self.bm25 = Bm25(self.text)

    def names(self, compound, plant, doi):
        """(the text names the compound, it names the plant)"""
        text = self.text[doi]
        return compound in self.pool.asked(text), plant in self.pool.plants(text)

    def level(self, compound, plant, paper):
        if paper not in self.text:
            return 'open'
        the_compound, the_plant = self.names(compound, plant, paper)
        if the_plant:
            return 'toRead' if the_compound else 'rightPlant'
        if self.pool.sort.get((plant, paper)) == 'other' and plant not in self.pool.unclear:
            return 'otherSpecies'
        return 'toRead' if the_compound else 'open'

    def search(self, compound, plant, name):
        both = self.pool.together.get((compound, plant), {})
        found = [doi for doi, _ in self.bm25.search(f'{name} {self.pool.name[plant]}', self.searched + len(both))]
        place = {doi: i for i, doi in enumerate(found)}
        first = sorted(both, key=lambda doi: (place.get(doi, len(place)), doi))
        return (first + [doi for doi in found if doi not in both])[:self.searched]

    def pack(self, question):
        """question: as written by text_pairs, with the names of the compound and the plant
        already resolved to ids. That step is the same for all systems."""
        compound, plant = question['parameters']['compound'], question['parameters']['taxon']
        name = question['names']['compound']
        records = {p: self.level(compound, plant, p) for p in sorted(self.pool.papers.get((compound, plant), ()))}
        order = 'toRead', 'otherSpecies', 'rightPlant', 'open'
        cited = sorted((p for p in records if p in self.text), key=lambda p: (order.index(records[p]), p))[:CITED]
        searched = self.search(compound, plant, name)
        shown = list(dict.fromkeys(cited + searched))
        called = {self.pool.other_names(plant, doi) for doi in shown} - {''}
        return {'id': question['id'], 'question': question['question'], 'compound': name,
                'plant': self.pool.name[plant],
                'plantAlsoCalled': sorted({n for names in called for n in names.split('; ')}),
                'records': [{'paper': p, 'level': level} for p, level in records.items()],
                'texts': [{'doi': doi, 'title': self.pool.texts[doi][0], 'abstract': self.pool.texts[doi][1],
                           'cited': doi in cited, 'searched': doi in searched,
                           **dict(zip(('namesCompound', 'namesPlant'), self.names(compound, plant, doi)))}
                          for doi in shown]}
