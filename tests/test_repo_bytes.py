"""Committed bytes must be the hashed bytes in every clone, whatever core.autocrlf says."""
import hashlib
import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class RepoBytesTests(unittest.TestCase):
    def test_profiles_name_the_manifest_bytes_in_this_checkout(self):
        checked = 0
        for path in sorted((ROOT / 'data/profiles').glob('*.json')):
            profile = json.loads(path.read_text(encoding='utf-8'))
            if 'snapshotManifestSha256' not in profile:
                continue
            manifest = ROOT / 'data/manifests' / f"{profile['snapshot']}.json"
            self.assertEqual(hashlib.sha256(manifest.read_bytes()).hexdigest(),
                             profile['snapshotManifestSha256'], manifest.name)
            checked += 1
        self.assertGreaterEqual(checked, 3)

    def test_git_never_converts_line_endings_of_hashed_files(self):
        files = ['src/VHO.owl', *(p.relative_to(ROOT).as_posix()
                                  for d in ('data/manifests', 'data/annotation', 'data/derived')
                                  for p in sorted((ROOT / d).iterdir()))]
        try:
            out = subprocess.run(['git', 'check-attr', 'text', '--', *files], cwd=ROOT,
                                 capture_output=True, text=True, check=True).stdout
        except (OSError, subprocess.CalledProcessError):
            self.skipTest('git is not available for this checkout')
        self.assertEqual({line.rsplit(': ', 1)[1] for line in out.splitlines()}, {'unset'})
        self.assertEqual(len(out.splitlines()), len(files))


if __name__ == '__main__':
    unittest.main()
