"""The prompts are frozen since 2026-12-30: they were tuned on the trial questions, and the official run uses
them as they are. Whoever must change one also changes METHOD_DESIGN §11, which counts the versions.
Those of rivals.py (section 15) were written once, on 2027-01-03, and never tuned."""
import hashlib
import json
import unittest

from vietherb_graphrag import cited, lists, rivals, systems

FROZEN = {'systems': '02f1423540600f60', 'lists': 'e3537f45c1ef9b0d', 'cited': 'c34ac37c28151f55',
          'rivals': '9b4e80fca1df070c'}


def digest(module):
    def is_text(value):
        return isinstance(value, str) or isinstance(value, dict) and all(isinstance(v, str) for v in value.values())
    texts = {name: value for name, value in vars(module).items() if name.isupper() and is_text(value)}
    return hashlib.sha256(json.dumps(texts, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


class PromptTest(unittest.TestCase):
    def test_prompts_are_frozen(self):
        self.assertEqual({m.__name__.split('.')[-1]: digest(m) for m in (systems, lists, cited, rivals)}, FROZEN)


if __name__ == '__main__':
    unittest.main()
