import unittest

from rdflib import RDFS, Graph, URIRef

from vietherb_enrichment import vho_chemistry as vc
from vietherb_ontology.pipeline import IntegrityError


def graph(*pairs):
    g = Graph()
    for child, parent in pairs:
        g.add((URIRef(vc.VHO_NS + child), RDFS.subClassOf, URIRef(vc.VHO_NS + parent)))
    return g


class VhoChemistryTests(unittest.TestCase):
    def test_class_key(self):
        self.assertEqual(vc.class_key('steroidal_alkaloids'), 'steroidal alkaloids')
        self.assertEqual(vc.class_key('Phenylpropanoids (C6-C3)'), 'phenylpropanoids')
        self.assertNotEqual(vc.class_key('Flavan-3-ols'), vc.class_key('flavanols'))

    def test_only_classes_below_the_chemical_root(self):
        g = graph(('phenolics', 'phytochemical_classification'), ('flavonoids', 'phenolics'),
                  ('euphorbia', 'plantae_family'))
        self.assertEqual(vc.chemical_classes(g), {'phenolics': vc.VHO_NS + 'phenolics',
                                                  'flavonoids': vc.VHO_NS + 'flavonoids'})
        g += graph(('Flavonoids', 'phenolics'))
        with self.assertRaises(IntegrityError):
            vc.chemical_classes(g)

    def test_the_ontology_names_93_chemical_classes(self):
        classes = vc.load_chemical_classes()
        self.assertEqual(len(classes), 93)
        self.assertEqual(classes['steroidal alkaloids'], vc.VHO_NS + 'steroidal_alkaloids')


if __name__ == '__main__':
    unittest.main()
