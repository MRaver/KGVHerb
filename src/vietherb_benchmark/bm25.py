"""Okapi BM25 over short texts, in plain Python: the lexical baseline for finding a paper.

score(q, d) = sum over the words t of q of
    ln(1 + (N - n_t + 0.5) / (n_t + 0.5)) * f * (k1 + 1) / (f + k1 * (1 - b + b * |d| / avgdl))

with f = occurrences of t in d and n_t = texts that hold t. This form of the first factor
is never negative. Greek letters are spelled out, so 'β-amyrin' finds 'beta-amyrin'.
"""
import collections
import heapq
import math
import re

from .feasibility import plain


def words(text):
    return re.findall(r'\w+', plain(text))


class Bm25:
    def __init__(self, texts, k1=1.2, b=0.75):
        """texts: {document id: text}."""
        counts = {d: collections.Counter(words(t)) for d, t in texts.items()}
        length = {d: sum(c.values()) for d, c in counts.items()}
        mean = sum(length.values()) / max(len(length), 1)
        self.postings = collections.defaultdict(dict)       # word -> {document: weight}
        for d, c in counts.items():
            norm = k1 * (1 - b + b * length[d] / mean) if mean else k1
            for word, f in c.items():
                self.postings[word][d] = f * (k1 + 1) / (f + norm)
        for word, found in self.postings.items():
            idf = math.log(1 + (len(texts) - len(found) + 0.5) / (len(found) + 0.5))
            for d in found:
                found[d] *= idf

    def search(self, query, k=10):
        """[(document id, score)], best first; ties are broken by the id."""
        score = collections.Counter()
        for word in words(query):
            for d, weight in self.postings.get(word, {}).items():
                score[d] += weight
        return heapq.nsmallest(k, score.items(), key=lambda x: (-x[1], x[0]))
