import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

spec = importlib.util.spec_from_file_location('builder', Path(__file__).resolve().parents[1] / 'build_package.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1])
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.reference = self.base / 'reference'
        self.repo = self.base / 'repo'
        self.reference.mkdir()
        (self.repo / 'scenario-bootstrap').mkdir(parents=True)
        (self.repo / 'scenario-bootstrap/__main__.py').write_text('print("test")', encoding='utf-8')
        runtime = self.repo / 'cheiron-procedures/runtime'
        runtime.mkdir(parents=True)
        for name in builder.RUNTIME:
            (runtime / name).write_bytes(b'x = 1\n' if name.endswith('.py') else b'fixture-never-executed')
        (self.reference / 'notes.txt').write_bytes(b'baseline')
        self.entries = [{'name': 'notes.txt', 'size': 8, 'sha256': hashlib.sha256(b'baseline').hexdigest()}]
        self.write_manifest()
        self.output = self.base / 'output.pyz'

    def write_manifest(self):
        (self.reference / 'package_manifest.json').write_text(json.dumps({
            'package': 'TOUGHPROGRESS_INFRASTRUCTURE', 'safe_mode': True, 'files': self.entries}), encoding='utf-8')

    def test_built_archive_contains_canonical_files_and_valid_hashes(self):
        result = builder.build(self.reference, self.repo, self.output)
        self.assertFalse(result['servers_started'])
        with ZipFile(self.output) as z:
            manifest = json.loads(z.read('package_manifest.json'))
            for entry in manifest['files']:
                self.assertEqual(hashlib.sha256(z.read(entry['name'])).hexdigest(), entry['sha256'])
            for name in builder.RUNTIME:
                self.assertEqual(z.read('bas/' + name), (self.repo / 'cheiron-procedures/runtime' / name).read_bytes())

    def test_tampered_reference_rejected(self):
        (self.reference / 'notes.txt').write_bytes(b'changed!')
        with self.assertRaises(ValueError): builder.build(self.reference, self.repo, self.output)
        self.assertFalse(self.output.exists())

    def test_path_escape_rejected(self):
        self.entries[0]['name'] = '../escape.txt'
        self.write_manifest()
        with self.assertRaises(ValueError): builder.build(self.reference, self.repo, self.output)

    def test_duplicate_path_rejected(self):
        self.entries.append(self.entries[0].copy())
        self.write_manifest()
        with self.assertRaises(ValueError): builder.build(self.reference, self.repo, self.output)

    def test_invalid_python_rejected(self):
        (self.repo / 'cheiron-procedures/runtime/plusinject_sim.py').write_text('def broken(', encoding='utf-8')
        with self.assertRaises(SyntaxError): builder.build(self.reference, self.repo, self.output)
        self.assertFalse(self.output.exists())


if __name__ == '__main__':
    unittest.main()
