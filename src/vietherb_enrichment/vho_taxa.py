"""Plant taxa named in VHO's plantae_family branch, for name-level matching.

Rank is not asserted by VHO; it is inferred here from the local name and is
recorded as a heuristic (rankHeuristic), never written back as ontology fact.
"""
import re

from rdflib import RDFS, URIRef

from vietherb_ontology.pipeline import BASELINE_SHA256, parse_source

VHO_NS = 'http://www.semanticweb.org/metruoi/ontologies/2017/2/VHO#'
PLANT_ROOT = URIRef(VHO_NS + 'plantae_family')
# Conserved family names without the -aceae ending (ICN Art. 18.5).
ALT_FAMILY_NAMES = {'compositae', 'cruciferae', 'gramineae', 'guttiferae', 'labiatae',
                    'leguminosae', 'palmae', 'papilionaceae', 'umbelliferae'}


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

    taxa = []
    for node in parents:
        iri = str(node)
        if not iri.startswith(VHO_NS) or not under_root(node):
            continue
        local = iri[len(VHO_NS):]
        taxa.append({'iri': iri, 'local': local, 'rankHeuristic': rank_heuristic(local),
                     'matchName': local.replace('_', ' ').lower()})
    return sorted(taxa, key=lambda t: t['iri'])


def load_plant_taxa(source='src/VHO.owl'):
    graph, _ = parse_source(source, expected_sha256=BASELINE_SHA256)
    return plant_taxa(graph)
