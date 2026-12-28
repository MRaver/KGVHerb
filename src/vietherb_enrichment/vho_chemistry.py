"""Chemical classes of VHO's phytochemical_classification branch, for name-level matching.

VHO names 93 classes there and defines none of them, so a match with a class of another
scheme can rest on the name only. It is a candidate, never written back to the ontology.
"""
import re

from rdflib import RDFS, URIRef

from vietherb_ontology.pipeline import BASELINE_SHA256, IntegrityError, parse_source

from .vho_taxa import VHO_NS, label_key

CHEMICAL_ROOT = URIRef(VHO_NS + 'phytochemical_classification')
CLASS_NAME_METHOD = ('vho_chemistry.class_key v1: same name in lower case, "_" read as a space, '
                     'text in parentheses dropped')


def class_key(name):
    """'steroidal_alkaloids' -> 'steroidal alkaloids'; 'Phenylpropanoids (C6-C3)' ->
    'phenylpropanoids' (NPClassifier puts the carbon skeleton in parentheses)."""
    return label_key(re.sub(r'\([^()]*\)', ' ', name.replace('_', ' ')))


def chemical_classes(graph):
    """{class_key: IRI} of every class below phytochemical_classification."""
    out = {}
    for node in graph.transitive_subjects(RDFS.subClassOf, CHEMICAL_ROOT):
        iri = str(node)
        if node == CHEMICAL_ROOT or not iri.startswith(VHO_NS):
            continue
        if out.setdefault(class_key(iri[len(VHO_NS):]), iri) != iri:
            raise IntegrityError('Two VHO chemical classes have the same name')
    return out


def load_chemical_classes(source='src/VHO.owl'):
    graph, _ = parse_source(source, expected_sha256=BASELINE_SHA256)
    return chemical_classes(graph)
