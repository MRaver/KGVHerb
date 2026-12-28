"""Independent recount of VHO.owl facts quoted in docs (plain rdflib, no project imports)."""
import collections
import hashlib
import json
import sys

from rdflib import OWL, RDF, RDFS, Graph, Literal, URIRef

path, lotus_names = sys.argv[1], sys.argv[2]
data = open(path, 'rb').read()
g = Graph()
g.parse(data=data, format='xml', publicID='http://www.semanticweb.org/metruoi/ontologies/2017/2/VHO')
NS = 'http://www.semanticweb.org/metruoi/ontologies/2017/2/VHO#'
out = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'triples': len(g)}
out['owlClass'] = len(set(g.subjects(RDF.type, OWL.Class)))
out['subClassOf'] = len(list(g.triples((None, RDFS.subClassOf, None))))
out['annotationProperty'] = len(set(g.subjects(RDF.type, OWL.AnnotationProperty)))
out['objectProperty'] = len(set(g.subjects(RDF.type, OWL.ObjectProperty)))
out['datatypeProperty'] = len(set(g.subjects(RDF.type, OWL.DatatypeProperty)))
inds = set(g.subjects(RDF.type, OWL.NamedIndividual))
out['namedIndividual'] = sorted(str(i).split('#')[-1] for i in inds)
out['labelled'] = len(set(g.subjects(RDFS.label, None)))
lits = [o for o in g.objects() if isinstance(o, Literal)]
out['literalOccurrences'] = len(lits)
out['literalDistinct'] = len(set(lits))
out['literalLang'] = dict(collections.Counter(l.language for l in lits))
has_herb = [(s, o) for s, p, o in g if str(p).endswith('has_herb')]
out['has_herb'] = [(str(s).split('#')[-1], str(o).split('#')[-1]) for s, o in has_herb]

parents = collections.defaultdict(set)
for c, p in g.subject_objects(RDFS.subClassOf):
    parents[c].add(p)


def ancestors(n):
    seen, stack = set(), [n]
    while stack:
        for p in parents.get(stack.pop(), ()):
            if p not in seen:
                seen.add(p)
                stack.append(p)
    return seen


ROOT = URIRef(NS + 'plantae_family')
EUPH = URIRef(NS + 'euphorbiaceae')
plant = [n for n in parents if ROOT in ancestors(n)]
locs = {str(n)[len(NS):] for n in plant if str(n).startswith(NS)}
out['plantDescendants'] = len(plant)
aceae = {l for l in locs if l.lower().endswith('aceae')}
species = {l for l in locs if '_' in l}
other = locs - aceae - species
out['plant_aceae'] = len(aceae)
out['plant_species'] = sorted(species)
out['plant_other_count'] = len(other)
out['plant_other_not_simple'] = sorted(l for l in other if not l.isalpha() or not l.islower())
alt = {'compositae', 'cruciferae', 'gramineae', 'guttiferae', 'labiatae', 'leguminosae', 'palmae', 'umbelliferae'}
out['plant_other_altFamily'] = sorted(l for l in other if l.lower() in alt)
# genera under euphorbiaceae
under_euph = {str(n)[len(NS):] for n in plant if EUPH in ancestors(n)}
euph_genera = {l for l in under_euph if '_' not in l and not l.lower().endswith('aceae') and l.lower() not in alt}
out['euphorbiaceaeDescendants'] = len(under_euph)
out['euphorbiaceaeGenera'] = len(euph_genera)
genera_all = {l.lower() for l in other if l.lower() not in alt}
out['generaAll'] = len(genera_all)
names = json.load(open(lotus_names, encoding='utf-8'))
lg = set(names['genus'])
lf = set(names['family'])
out['generaMatchedLotus'] = len(genera_all & lg)
out['euphGeneraMatchedLotus'] = len({x.lower() for x in euph_genera} & lg)
out['euphGeneraUnmatchedSample'] = sorted({x.lower() for x in euph_genera} - lg)[:40]
fams = {l.lower() for l in aceae} | {l.lower() for l in other if l.lower() in alt}
out['familiesAll'] = len(fams)
out['familiesMatchedLotus'] = len(fams & lf)
for fam in ('zygophyllaceae', 'nitrariaceae', 'tetradiclidaceae', 'scrophulariaceae',
            'orobanchaceae', 'rehmanniaceae', 'plantaginaceae'):
    out['has_' + fam] = fam in {l.lower() for l in locs}
# euphorbia_hira context: every triple mentioning it
H = URIRef(NS + 'euphorbia_hira')
T = URIRef(NS + 'euphorbia_thymifolia')
out['hira_triples'] = [(str(s).split('#')[-1], str(p).split('#')[-1], str(o).split('#')[-1])
                       for s, p, o in g if H in (s, o)]
out['thymifolia_triples'] = [(str(s).split('#')[-1], str(p).split('#')[-1], str(o).split('#')[-1])
                             for s, p, o in g if T in (s, o)]
hirta_like = sorted(str(s) for s in set(g.subjects()) | set(g.objects())
                    if isinstance(s, URIRef) and 'hirt' in str(s).lower())
out['iri_with_hirt'] = hirta_like
out['literals_with_hir'] = sorted(str(l) for l in set(lits) if 'hir' in str(l).lower())
print(json.dumps(out, ensure_ascii=False, indent=1))
