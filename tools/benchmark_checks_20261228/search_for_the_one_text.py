"""Does a text search find the one text that a question of group V was made from?

The pairs are those of vietherb_benchmark.text_pairs with a single text, for all 300 species,
in the two parts of the plants (trial and benchmark). A search by the names of the plant and
the compound finds that text for every V1 pair by construction: the pairs were chosen with the
same rule. BM25 was not used to choose them, so here it can miss some. Comparing a system that
searches by name with one that uses BM25 would therefore reward the choice of the questions
(docs/BENCHMARK_DESIGN.md, section 4).

bm25    share of the pairs whose text is among the first 10 results for "<compound> <plant>"

    $env:PYTHONPATH='src'; .\\venv\\Scripts\\python.exe -B tools/benchmark_checks_20261228/search_for_the_one_text.py
"""
import json
from pathlib import Path

from vietherb_benchmark import text_pairs as tp
from vietherb_benchmark.bm25 import Bm25

FIRST = 10


def main():
    pool = tp._pool(None)
    search = Bm25({d: '. '.join(x) for d, x in pool.texts.items()})
    result = {'texts': len(pool.texts)}
    for part, pairs in pool.parts(tp._examples()).items():
        result[part] = {}
        for kind in tp.DRAWN:
            found = [doi in {d for d, _ in search.search(f'{name} {pool.name[plant]}', FIRST)}
                     for (compound, plant), (doi, name) in sorted(pairs.items()) if pool.kind[compound, plant] == kind]
            result[part][kind] = {'pairs': len(found), 'bm25': round(sum(found) / len(found), 3)}
    Path(__file__).with_suffix('.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
