"""Render the licensed public UCI Iris data, without any author-task data.

Run from the repository root:
  python -B examples/iris/render.py --out runs/iris-example
Optional: --inkscape PATH exports the SVG into --out/delivery.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HELPER = ROOT / 'paper-figure-workflow/scripts/figure_workflow.py'
module_spec = importlib.util.spec_from_file_location('workflow_helper', HELPER)
helper = importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(helper)


def lf_digest(path: Path) -> str:
    """Ignore only Git's CRLF/LF conversion; preserve all other file bytes."""
    return hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def render(out: Path, inkscape: str | None = None) -> None:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    source = helper.read_json(HERE / 'data-source.json')
    if lf_digest(HERE / 'iris.csv') != source['csv_lf_sha256']:
        raise ValueError('公开数据副本已变化，请核对来源或重新记录变更。')
    if lf_digest(HERE / 'bezdekIris.data') != source['source_lf_sha256']:
        raise ValueError('UCI 原始文件副本已变化。')
    with (HERE / 'iris.csv').open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream))
    names = ('Iris-setosa', 'Iris-versicolor', 'Iris-virginica')
    if len(rows) != 150 or set(r['species'] for r in rows) != set(names):
        raise ValueError('Iris 副本应含150条记录、3个物种。')
    groups = [[r for r in rows if r['species'] == name] for name in names]
    if any(len(group) != 50 for group in groups):
        raise ValueError('每个物种应有50条公开记录。')
    labels = ('I. setosa', 'I. versicolor', 'I. virginica')
    font = helper.check_font('DejaVu Sans', list(labels) + ['Sepal', 'Petal', 'Length (cm)', 'Width (cm)', '0123456789.−'])
    binary = helper.resolve_inkscape(inkscape) if inkscape else None
    out = helper.new_directory(out)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8,
                         'svg.fonttype': 'none', 'pdf.fonttype': 42})
    fig, axes = plt.subplots(1, 2, figsize=(170 / 25.4, 80 / 25.4))
    fig.subplots_adjust(left=.08, right=.985, bottom=.22, top=.84, wspace=.3)
    colors = ('#0072B2', '#D55E00', '#009E73')
    markers = ('o', 's', '^')
    for index, (ax, part) in enumerate(zip(axes, ('sepal', 'petal'))):
        for group, color, marker in zip(groups, colors, markers):
            ax.scatter([float(r[part + '_length_cm']) for r in group],
                       [float(r[part + '_width_cm']) for r in group],
                       s=15, color=color, marker=marker, edgecolor='white', linewidth=.35, alpha=.8)
        ax.set(xlabel='Length (cm)', ylabel='Width (cm)')
        ax.set_title('ab'[index] + '  ' + part.capitalize(), loc='left', fontsize=8.5, fontweight='bold')
        ax.margins(.08)
        ax.spines[['top', 'right']].set_visible(False)
        ax.tick_params(length=2.5, width=.6, labelsize=7)
        for spine in ax.spines.values():
            spine.set_linewidth(.6)
    handles = [Line2D([], [], marker=marker, color=color, linestyle='none', markersize=4,
                      label=label + ' (n=50)') for label, color, marker in zip(labels, colors, markers)]
    fig.legend(handles=handles, loc='lower center', bbox_to_anchor=(.53, .015), ncols=3, frameon=False, fontsize=7)
    for extension in ('svg', 'pdf', 'png'):
        fig.savefig(out / ('figure.' + extension), dpi=300, facecolor='white')
    plt.close(fig)
    helper.write_json(out / 'font-check.json', font)
    helper.write_json(out / 'dimension-check.json', helper.check_export_dimensions(out / 'figure.svg', out / 'figure.pdf', out / 'figure.png', 300))
    helper.write_json(out / 'data-check.json', {'source': source['source_url'], 'license': source['license'],
        'rows': len(rows), 'species_counts': {name: len(group) for name, group in zip(names, groups)},
        'processing': 'All original measurements preserved, no jitter, no filtering, no inferential statistics.'})
    for name in ('iris.csv', 'bezdekIris.data', 'data-source.json', 'DATA-LICENSE.md', 'render.py'):
        shutil.copyfile(HERE / name, out / name)
    if binary:
        helper.export_svg(out / 'figure.svg', helper.new_directory(out / 'delivery'), binary, 300)
    helper.manifest(out, 'public-data-example', {'data_sha256': helper.digest(HERE / 'iris.csv'),
        'renderer_sha256': helper.digest(Path(__file__)), 'helper_sha256': helper.digest(HELPER)})
    print(str(out))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--inkscape')
    args = parser.parse_args()
    render(args.out, args.inkscape)
