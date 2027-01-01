import unittest
from types import SimpleNamespace
from unittest import mock

from neo4j.exceptions import CypherSyntaxError

from test_graph_questions import Q1, RUTIN_FLAT, ontology, small_plan
from vietherb_benchmark import graph_questions as gq
from vietherb_graphrag import cypher, lists
from vietherb_ontology.pipeline import IntegrityError


def small_facts():
    return gq.Facts(small_plan(), gq.ancestors(ontology()))


class GraphTests(unittest.TestCase):
    def test_the_records_without_their_provenance(self):
        facts = small_facts()
        graph = cypher.flat(facts)
        self.assertEqual({k: len(v) for k, v in graph.items()},
                         {'Plant': 3, 'Compound': 4, 'Class': 5, 'HAS_COMPOUND': 8, 'IN_CLASS': 10})
        self.assertIn({'name': 'Croton tiglium', 'family': 'euphorbiaceae'}, graph['Plant'])
        self.assertIn({'plant': 'Croton tiglium', 'compound': 'Rutin', 'doi': '10.1/a'}, graph['HAS_COMPOUND'])
        self.assertIn({'plant': 'Croton tiglium', 'compound': 'Rutin', 'doi': 'Q8'}, graph['HAS_COMPOUND'])
        self.assertIn({'name': RUTIN_FLAT}, graph['Compound'])              # a compound without a name
        self.assertIn({'compound': 'Rutin', 'class': 'Flavonols'}, graph['IN_CLASS'])
        self.assertIn({'compound': 'Rutin', 'class': 'flavonoids'}, graph['IN_CLASS'])

    def test_a_plant_without_a_class_has_no_family(self):
        graph = cypher.flat(gq.Facts(small_plan(mapped=('Q1',)), gq.ancestors(ontology())))
        self.assertIn({'name': 'Ricinus communis'}, graph['Plant'])

    def test_two_entities_with_one_name_are_refused(self):
        facts = small_facts()
        facts.name[RUTIN_FLAT] = 'Rutin'
        with self.assertRaises(IntegrityError):
            cypher.flat(facts)

    def test_every_type_has_a_right_query_that_passes_the_check(self):
        self.assertEqual(set(cypher.RIGHT), set(gq.TEMPLATES))
        self.assertTrue(all(cypher.refused(q) is None for q in (*cypher.RIGHT.values(), *cypher.READ.values())))
        self.assertTrue(all(cypher.refused(q) for q in cypher.WRITE.values()))


class LoadTests(unittest.TestCase):
    def test_nothing_is_written_without_the_flag_or_into_a_database_with_data(self):
        with self.assertRaises(IntegrityError):
            cypher.main(['load'])
        session = mock.Mock()
        session.execute_read.return_value = 7
        with self.assertRaises(IntegrityError):
            cypher.load(session, {})
        session.run.assert_not_called()
        session.execute_write.assert_not_called()

    def test_every_row_is_written_once(self):
        session, tx = mock.Mock(), mock.Mock()
        session.execute_read.return_value = 0
        session.execute_write.side_effect = lambda work: work(tx)
        graph = cypher.flat(small_facts())
        with mock.patch.object(cypher, 'BATCH', 3):
            cypher.load(session, graph)
        for kind, query in cypher.WRITE.items():
            written = [row for call in tx.run.call_args_list if call.args[0] == query for row in call.kwargs['rows']]
            self.assertEqual(written, graph[kind], kind)

    def test_a_database_with_something_more_is_not_the_same(self):
        graph = cypher.flat(small_facts())

        def session(extra):
            def run(query):
                for kind, read in cypher.READ.items():
                    if query == read:
                        return [{'row': row} for row in reversed(graph[kind])]
                edges = len(graph['HAS_COMPOUND']) + len(graph['IN_CLASS'])
                n = edges if '-[r]->' in query else sum(map(len, graph.values())) - edges + extra
                return SimpleNamespace(single=lambda: {'n': n})
            return SimpleNamespace(execute_read=lambda work: work(SimpleNamespace(run=run)))
        self.assertTrue(cypher.same(session(0), graph))
        self.assertFalse(cypher.same(session(1), graph))


class QueryTests(unittest.TestCase):
    def test_queries_that_may_do_more_than_read_are_refused(self):
        for query in ('MATCH (n) DELETE n', 'match (n) set n.name = 1', 'MATCH (n) DETACH DELETE n',
                      "LOAD CSV FROM 'file:///x' AS row RETURN row", 'CALL db.labels()', 'CALL apoc.load.json("x")',
                      'MATCH (n) CALL `db`.labels() YIELD label RETURN label', 'USE system MATCH (n) RETURN n',
                      "RETURN apoc.cypher.runFirstColumnMany('MATCH (n) RETURN n', {})",
                      "RETURN `apoc`.cypher.runFirstColumnMany('MATCH (n) RETURN n', {})",
                      'MATCH (n) /* only a \' quote */ REMOVE n.name', 'FOREACH (x IN [1] | CREATE (:Plant))',
                      r"L\u004fAD CSV FROM 'file:///x' AS row RETURN row",       # Neo4j reads it as LOAD
                      r"RETURN '\u0027 AS a, 1 AS b", 'RETURN apoc/* */.version()', "RETURN genai.vector.encode('x')"):
            self.assertIsNotNone(cypher.refused(query), query)

    def test_a_reading_query_passes(self):
        for query in ("MATCH (c:Compound {name: 'Set'}) RETURN c.name // CREATE",
                      'MATCH (p:Plant) CALL { WITH p MATCH (p)-->(c) RETURN c } RETURN c.name',
                      'MATCH (p:Plant) CALL (p) { MATCH (p)-->(c) RETURN c } RETURN c.name',
                      'MATCH (c:Compound) RETURN c.name AS dataset', 'MATCH (db:Plant) WHERE db.name IN ("a") RETURN db.name',
                      "MATCH (c {name: 'load \\' it'}) RETURN c.name"):
            self.assertIsNone(cypher.refused(query), query)

    def test_comments_are_dropped_and_text_in_quotes_stays(self):
        self.assertEqual(cypher.without_comments("RETURN '// a', 1 // b\rLOAD CSV\n, `/* c */` /* d */ , 2"),
                         "RETURN '// a', 1  \n, `/* c */`   , 2")

    def test_the_query_that_runs_is_the_one_that_was_checked(self):
        run = mock.Mock(return_value=[['Rutin']])
        cypher.finish({'id': 'a', 'query': 'MATCH (c) // x\rLOAD CSV\nRETURN c.name'}, lambda q: q, run)
        run.assert_called_once_with('MATCH (c)  \nRETURN c.name')

    def test_names_are_written_as_in_the_graph(self):
        spell = cypher.Speller(small_facts(), {Q1: ['Tiglium officinale']})
        for query, expected in (("{name: 'rutin'}", '{name: "Rutin"}'), ('{name: "RUTIN"}', '{name: "Rutin"}'),
                                ("{name: 'Tiglium officinale'}", '{name: "Croton tiglium"}'),
                                ("{doi: 'https://doi.org/10.1/A'}", '{doi: "10.1/a"}'),
                                ("{family: 'Euphorbiaceae'}", '{family: "euphorbiaceae"}'),
                                ("{name: 'flavonols'}", "{name: 'flavonols'}"),         # two classes: as it was
                                ("{name: 'Rosa canina'}", "{name: 'Rosa canina'}"),
                                ("(p:`Plant`) // 'rutin", "(p:`Plant`) // 'rutin"),
                                ("toLower(c.name) = 'rutin'", "toLower(c.name) = 'rutin'")):
            self.assertEqual(spell(query), expected)

    def test_the_answer_in_the_first_column(self):
        node = SimpleNamespace(labels={'Compound'}, get={'name': 'Rutin'}.get)
        for rows, expected in (([['Rutin'], ['Quercetin'], ['Rutin'], [None]], ['Rutin', 'Quercetin']),
                               ([['Rutin', 3], ['Quercetin', 1]], ['Rutin', 'Quercetin']),
                               ([[['Rutin', 'Quercetin']]], ['Rutin', 'Quercetin']), ([[node]], ['Rutin']),
                               ([[7]], 7), ([[0]], None), ([], None), ([[None]], None),
                               ([['not found']], None), ([['Rutin'], ['not found']], ['Rutin', 'not found'])):
            self.assertEqual(cypher.read(rows), expected)
        for rows in ([[7], [8]], [[True]], [[{'name': 'Rutin'}]], [[2.5]]):
            with self.assertRaises(cypher.BadQuery):
                cypher.read(rows)

    def test_what_becomes_of_a_reply(self):
        spell, asked = cypher.Speller(small_facts()), []

        def run(query):
            asked.append(query)
            if 'WHERE' in query:
                raise CypherSyntaxError()
            return [['Croton tiglium']]
        good = {'id': 'x', 'answer': None, 'query': "MATCH (:Compound {name: 'rutin'})<--(p) RETURN p.name"}
        self.assertEqual(cypher.finish(good, spell, run), {**good, 'answer': ['Croton tiglium']})
        self.assertEqual(asked, ['MATCH (:Compound {name: "Rutin"})<--(p) RETURN p.name'])
        self.assertTrue(cypher.finish({**good, 'query': 'MATCH (p) WHERE RETURN p'}, spell, run)['unreadable'])
        got = cypher.finish({**good, 'query': 'MATCH (p) DELETE p'}, spell, run)
        self.assertEqual((got['answer'], got['unreadable'], got['problem']), (None, True, 'refused: DELETE'))
        self.assertEqual(len(asked), 2)                                     # the refused one was not sent
        unreadable = {'id': 'x', 'answer': None, 'query': None, 'unreadable': True}
        self.assertEqual(cypher.finish(unreadable, spell, run), unreadable)


class ReplyTests(unittest.TestCase):
    def test_the_last_query_of_a_reply(self):
        query = 'MATCH (p:Plant)\nRETURN p.name'
        for output, expected in ((f'```cypher\n{query};\n```', query), (f'```\n{query}\n```', query), (query, query),
                                 (f'```cypher\nMATCH (x) RETURN x\n```\nBetter:\n```cypher\n{query}\n```', query),
                                 ('```json\n{"answer": "no"}\n```', None), ('I cannot.', None), ('', None)):
            self.assertEqual(lists.last_query(output), expected, output)

    def test_a_reply_without_a_query_is_unreadable(self):
        system = lists.cypher({'question': 'Chất rutin có ở những cây nào?'})
        self.assertIn('Chất rutin có ở những cây nào?', next(system)[0])
        with self.assertRaises(StopIteration) as stop:
            system.send(['I cannot.'])
        self.assertEqual(stop.exception.value, {'answer': None, 'query': None, 'unreadable': True})


if __name__ == '__main__':
    unittest.main()
