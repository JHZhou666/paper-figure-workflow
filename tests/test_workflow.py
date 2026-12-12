"""Synthetic regression checks. Outputs are retained, never deleted."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch
import uuid
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'paper-figure-workflow/scripts/figure_workflow.py'
MODULE_SPEC = importlib.util.spec_from_file_location('figure_workflow', SCRIPT)
workflow = importlib.util.module_from_spec(MODULE_SPEC)
MODULE_SPEC.loader.exec_module(workflow)
RUN = ROOT / 'validation-runs' / uuid.uuid4().hex


class WorkflowChecks(unittest.TestCase):
    def setUp(self):
        self.case = RUN / self._testMethodName
        self.case.mkdir(parents=True)
        shutil.copyfile(ROOT / 'examples/measurements.csv', self.case / 'measurements.csv')
        shutil.copyfile(ROOT / 'examples/figure-spec.json', self.case / 'figure-spec.json')
        self.spec = self.case / 'figure-spec.json'

    def command(self, *args, success=True):
        result = subprocess.run([sys.executable, '-B', str(SCRIPT), *map(str, args)],
                                capture_output=True, text=True, encoding='utf-8', timeout=60,
                                env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result

    def draft_and_record_test_approval(self):
        self.command('draft', self.spec, '--out', self.case / 'draft')
        self.command('approve', self.spec, '--draft', self.case / 'draft',
                     '--message', 'TEST FIXTURE ONLY: not a real author approval',
                     '--out', self.case / 'approval.json')
        return self.case / 'approval.json'

    def test_complete_python_flow_and_additive_outputs(self):
        inspected = self.command('inspect', self.case / 'measurements.csv')
        self.assertEqual(json.loads(inspected.stdout)['rows'], 10)
        approval = self.draft_and_record_test_approval()
        self.command('python', self.spec, '--approval', approval, '--out', self.case / 'formal')
        for name in ('figure.png', 'figure.pdf', 'figure.svg', 'workflow-source.py', 'input-data.csv'):
            self.assertTrue((self.case / 'formal' / name).is_file(), name)
        svg = ET.parse(self.case / 'formal/figure.svg')
        self.assertFalse(svg.findall('.//{http://www.w3.org/2000/svg}image'))
        self.command('draft', self.spec, '--out', self.case / 'draft', success=False)

    def test_data_configuration_and_renderer_invalidate_approval(self):
        approval = self.draft_and_record_test_approval()
        data_path = self.case / 'measurements.csv'
        original = data_path.read_bytes()
        data_path.write_bytes(original.replace(b'0.18', b'0.19'))
        with self.assertRaises(ValueError):
            workflow.require_approval(self.spec, approval)
        data_path.write_bytes(original)
        raw_spec = self.spec.read_text(encoding='utf-8')
        spec = json.loads(raw_spec)
        spec['style']['marker_size_pt'] = 8
        self.spec.write_text(json.dumps(spec), encoding='utf-8')
        with self.assertRaises(ValueError):
            workflow.require_approval(self.spec, approval)
        self.spec.write_text(raw_spec, encoding='utf-8')
        variant_path = self.case / 'renderer-variant.py'
        variant_path.write_text(SCRIPT.read_text(encoding='utf-8') + '\n# Changed renderer version\n', encoding='utf-8')
        variant_spec = importlib.util.spec_from_file_location('variant', variant_path)
        variant = importlib.util.module_from_spec(variant_spec)
        variant_spec.loader.exec_module(variant)
        with self.assertRaises(ValueError):
            variant.require_approval(self.spec, approval)

    def test_changed_draft_is_rejected_before_formal_output(self):
        approval = self.draft_and_record_test_approval()
        with (self.case / 'draft/figure.svg').open('a', encoding='utf-8') as stream:
            stream.write('\n<!-- changed after confirmation -->')
        self.command('python', self.spec, '--approval', approval, '--out', self.case / 'formal', success=False)
        self.assertFalse((self.case / 'formal').exists())

    def test_analysis_dependency_is_bound_and_delivered(self):
        code = self.case / 'analysis.py'
        code.write_text('# Synthetic analysis fixture\n', encoding='utf-8')
        spec = json.loads(self.spec.read_text(encoding='utf-8'))
        spec['code_dependencies'] = ['analysis.py']
        self.spec.write_text(json.dumps(spec), encoding='utf-8')
        approval = self.draft_and_record_test_approval()
        self.command('python', self.spec, '--approval', approval, '--out', self.case / 'formal')
        self.assertEqual((self.case / 'formal/code-dependencies/001-analysis.py').read_bytes(), code.read_bytes())
        code.write_text('# Changed analysis fixture\n', encoding='utf-8')
        with self.assertRaises(ValueError):
            workflow.require_approval(self.spec, approval)

    def test_inkscape_lookup_priority_and_missing_configuration(self):
        with patch.dict(os.environ, {'INKSCAPE_PATH': str(SCRIPT)}, clear=True):
            self.assertEqual(workflow.resolve_inkscape(), str(SCRIPT.resolve()))
            with self.assertRaises(FileNotFoundError):
                workflow.resolve_inkscape(str(self.case / 'missing-executable'))
        with patch.dict(os.environ, {}, clear=True), patch.object(workflow.shutil, 'which', return_value=str(SCRIPT)):
            self.assertEqual(workflow.resolve_inkscape(), str(SCRIPT.resolve()))

    def test_style_settings_reach_rendered_objects(self):
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        spec, groups, _ = workflow.load_spec(self.spec)
        spec['style'].update({'marker_size_pt': 7, 'legend_location': 'lower right',
                              'margins': {'left': .2, 'right': .95, 'bottom': .2, 'top': .95}})
        with patch.object(plt, 'close'):
            workflow.python_figure(spec, groups, self.case, True)
        figure = plt.gcf()
        ax = figure.axes[0]
        self.assertEqual(ax.containers[0].lines[0].get_markersize(), 7)
        self.assertEqual(ax.containers[1].lines[0].get_marker(), 's')
        self.assertEqual(list(ax.get_xticks()), [0, 1, 2, 3, 4])
        self.assertFalse(ax.spines['top'].get_visible())
        self.assertAlmostEqual(ax.get_position().x0, .2)
        self.assertEqual(ax.get_title(), '')
        plt.close(figure)

    def test_font_preflight_rejects_missing_family_and_glyphs(self):
        with self.assertRaises(ValueError):
            workflow.check_font('MissingFont-' + uuid.uuid4().hex, ['Label'])
        with self.assertRaises(ValueError):
            workflow.check_font('DejaVu Sans', ['故障诊断'])
        report = workflow.check_font('DejaVu Sans', ['Label 123'])
        self.assertEqual(report['missing_glyphs'], [])
        self.assertEqual(len(report['font_sha256']), 64)

    def test_export_dimensions_reject_changed_svg_page(self):
        spec, groups, _ = workflow.load_spec(self.spec)
        workflow.python_figure(spec, groups, self.case, True)
        report = workflow.check_export_dimensions(self.case / 'figure.svg', self.case / 'figure.pdf', self.case / 'figure.png', 300)
        self.assertTrue(report['passed'])
        svg = ET.parse(self.case / 'figure.svg')
        svg.getroot().set('width', '150mm')
        altered = self.case / 'wrong-page.svg'
        svg.write(altered, encoding='utf-8', xml_declaration=True)
        with self.assertRaises(ValueError):
            workflow.check_export_dimensions(altered, self.case / 'figure.pdf', self.case / 'figure.png', 300)
        svg.getroot().set('width', '100%')
        with self.assertRaises(ValueError):
            workflow.svg_size_mm(svg.getroot())


if __name__ == '__main__':
    unittest.main()
