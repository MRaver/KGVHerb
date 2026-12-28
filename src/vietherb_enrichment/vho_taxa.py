"""Plant taxa named in VHO's plantae_family branch, for name-level matching.

Rank is not asserted by VHO; it is inferred here from the local name and is
recorded as a heuristic (rankHeuristic), never written back as ontology fact.
The same holds for 'family' (nearest family-rank ancestor). Labels are copied
from VHO rdfs:label as they are. Nothing here changes a VHO IRI: a class whose
local name is an outdated or misspelt name (e.g. anabaena, euphorbia_hira) keeps
its IRI; matching code states which name or label it used.
"""
import re

from rdflib import RDFS, Literal, URIRef

from vietherb_ontology.pipeline import BASELINE_SHA256, parse_source

VHO_NS = 'http://www.semanticweb.org/metruoi/ontologies/2017/2/VHO#'
PLANT_ROOT = URIRef(VHO_NS + 'plantae_family')
# Family names of long usage treated as validly published (ICN Art. 18.5).
ALT_FAMILY_NAMES = {'compositae', 'cruciferae', 'gramineae', 'guttiferae', 'labiatae',
                    'leguminosae', 'palmae', 'papilionaceae', 'umbelliferae'}
# Their -aceae nomina alternativa (Art. 18.5; their use is authorized by Art. 18.6),
# for comparing VHO with sources that use the -aceae form (LOTUS and GBIF write
# Asteraceae, Fabaceae). Art. 18.5 also lists Papilionaceae (nom. alt. Fabaceae), but
# for when the Papilionaceae are treated as a family distinct from the rest of the
# Leguminosae: a narrower group than GBIF's Fabaceae, so it is not folded.
CONSERVED_FAMILY_ALTERNATIVES = {
    'compositae': 'asteraceae', 'cruciferae': 'brassicaceae', 'gramineae': 'poaceae',
    'guttiferae': 'clusiaceae', 'labiatae': 'lamiaceae', 'leguminosae': 'fabaceae',
    'palmae': 'arecaceae', 'umbelliferae': 'apiaceae'}


def family_key(name):
    """Lower-case family name, folding the Art. 18.5 names onto their -aceae
    nom. alt., so that 'Compositae' and 'Asteraceae' compare equal."""
    name = (name or '').strip().lower()
    return CONSERVED_FAMILY_ALTERNATIVES.get(name, name)


def label_key(text):
    """Lower-case, whitespace-collapsed form used to compare names with labels."""
    return ' '.join((text or '').split()).lower()


def rank_heuristic(local):
    name = local.lower()
    if name.endswith('aceae') or name in ALT_FAMILY_NAMES:
        return 'family'
    if re.fullmatch(r'[a-z]+_[a-z.-]+(_[a-z.-]+)*', name):
        return 'species'
    if re.fullmatch(r'[a-z-]+', name):
        return 'genus'
    return 'unknown'


def plant_taxa(graph):
    parents = {}
    for child, parent in graph.subject_objects(RDFS.subClassOf):
        parents.setdefault(child, set()).add(parent)

    def under_root(node):
        seen, stack = set(), [node]
        while stack:
            for parent in parents.get(stack.pop(), ()):
                if parent == PLANT_ROOT:
                    return True
                if parent not in seen:
                    seen.add(parent)
                    stack.append(parent)
        return False

    def family_rank(node):
        iri = str(node)
        return (node != PLANT_ROOT and iri.startswith(VHO_NS)
                and rank_heuristic(iri[len(VHO_NS):]) == 'family')

    def nearest_family(node):
        """Lower-case local name of the nearest ancestor-or-self with family rank
        heuristic; '' if there is none, or if two different ones are equally near."""
        level, seen = {node}, set()
        while level:
            found = {str(n)[len(VHO_NS):].lower() for n in level if family_rank(n)}
            if found:
                return found.pop() if len(found) == 1 else ''
            seen |= level
            level = {p for n in level for p in parents.get(n, ())
                     if p not in seen and p != PLANT_ROOT}
        return ''

    taxa = []
    for node in parents:
        iri = str(node)
        if not iri.startswith(VHO_NS) or not under_root(node):
            continue
        local = iri[len(VHO_NS):]
        labels = sorted({(str(o), o.language or '') for o in graph.objects(node, RDFS.label)
                         if isinstance(o, Literal)})
        taxa.append({'iri': iri, 'local': local, 'rankHeuristic': rank_heuristic(local),
                     'matchName': local.replace('_', ' ').lower(),
                     'family': nearest_family(node), 'labels': labels})
    return sorted(taxa, key=lambda t: t['iri'])


def load_plant_taxa(source='src/VHO.owl'):
    graph, _ = parse_source(source, expected_sha256=BASELINE_SHA256)
    return plant_taxa(graph)
