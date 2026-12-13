"""Check public-data integrity across Git line-ending conversions."""
import importlib.util
import json
from pathlib import Path
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('iris_renderer', ROOT / 'examples/iris/render.py')
renderer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(renderer)
RUN = ROOT / 'validation-runs' / uuid.uuid4().hex


class IrisSourceChecks(unittest.TestCase):
    def test_lf_and_crlf_match_recorded_hashes(self):
        source = json.loads((ROOT / 'examples/iris/data-source.json').read_text(encoding='utf-8'))
        for name, key in (('iris.csv', 'csv_lf_sha256'), ('bezdekIris.data', 'source_lf_sha256')):
            with self.subTest(file=name):
                content = (ROOT / 'examples/iris' / name).read_bytes().replace(b'\r\n', b'\n')
                case = RUN / name
                case.mkdir(parents=True)
                for ending, data in (('lf', content), ('crlf', content.replace(b'\n', b'\r\n'))):
                    path = case / ending
                    path.write_bytes(data)
                    self.assertEqual(renderer.lf_digest(path), source[key])

    def test_measurements_and_other_bytes_remain_checked(self):
        original = (ROOT / 'examples/iris/bezdekIris.data').read_bytes()
        RUN.mkdir(parents=True, exist_ok=True)
        reference = renderer.lf_digest(ROOT / 'examples/iris/bezdekIris.data')
        for name, changed in (('measurement', original.replace(b'5.1,3.5', b'5.2,3.5', 1)),
                              ('whitespace', b' ' + original), ('missing_row', original.split(b'\n', 1)[1])):
            with self.subTest(change=name):
                path = RUN / name
                path.write_bytes(changed)
                self.assertNotEqual(renderer.lf_digest(path), reference)


if __name__ == '__main__':
    unittest.main()
