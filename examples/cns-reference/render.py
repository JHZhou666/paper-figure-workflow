"""Render a synthetic example with explicit Nature-reference design mapping.

Run from the repository root:
  python -B examples/cns-reference/render.py --out runs/cns-example
Add --inkscape PATH to export the SVG through Inkscape into --out/delivery.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HELPER_PATH = ROOT / 'paper-figure-workflow/scripts/figure_workflow.py'
helper_spec = importlib.util.spec_from_file_location('workflow_helper', HELPER_PATH)
helper = importlib.util.module_from_spec(helper_spec)
helper_spec.loader.exec_module(helper)


def render(out: Path, inkscape: str | None = None) -> None:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Patch

    spec = helper.read_json(HERE / 'figure-spec.json')
    references = helper.read_json(HERE / 'reference-figures.json')
    assert references['candidates'][0]['tier'] == 'CNS-main'
    style = spec['style']
    with (HERE / spec['data']['path']).open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream))
    models = list(dict.fromkeys(r['model'] for r in rows))
    rules = ('Direct', 'P', 'P+E')
    if len(models) != 4 or len(rows) != 12 or len({(r['model'], r['rule']) for r in rows}) != 12:
        raise ValueError('维护示例应包含4个模型、每模型3条独立规则。')
    for row in rows:
        values = [int(row[k]) for k in style['outcome_order']]
        if row['rule'] not in rules or any(n < 0 for n in values) or sum(values) != spec['data']['all_rows_total']:
            raise ValueError('合成计数须非负、规则有效且每条总计100。')
    font = helper.check_font(style['font'], models + list(rules) + ['Correct', 'Review', 'Incorrect', '0123456789'])
    binary = helper.resolve_inkscape(inkscape) if inkscape else None
    out = helper.new_directory(out)
    plt.rcParams.update({'font.family': style['font'], 'font.size': style['font_pt'],
                         'svg.fonttype': 'none', 'pdf.fonttype': 42, 'hatch.linewidth': .55})
    fig = plt.figure(figsize=(style['width_mm'] / 25.4, style['height_mm'] / 25.4))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.set_axis_off()
    left, width = .21, .775
    for i, model in enumerate(models):
        center = .887 - i * .218
        ax.add_patch(FancyBboxPatch((.008, center - .092), .984, .184,
                                   boxstyle='round,pad=0,rounding_size=.009',
                                   linewidth=.55, edgecolor='#C5C5C5', facecolor='white'))
        ax.text(.026, center, model, fontsize=8.2, va='center')
        for j, rule in enumerate(rules):
            row = next(r for r in rows if r['model'] == model and r['rule'] == rule)
            y = center + (.052, 0, -.052)[j]
            ax.text(left - .012, y, rule, ha='right', va='center', fontsize=6.7)
            x = left
            for key in style['outcome_order']:
                part = width * int(row[key]) / 100
                if part:
                    ax.barh(y, part, left=x, height=.047, color=style['colors'][key], edgecolor='white', lw=.45)
                    if rule == style['hatched_rule']:
                        ax.barh(y, part, left=x, height=.047, color='none', edgecolor='#333333', lw=0, hatch='///')
                x += part
            assert abs(x - left - width) < 1e-12
    scale_y = .106
    ax.plot((left, left + width), (scale_y, scale_y), color='#777777', lw=.4)
    for value in (0, 25, 50, 75, 100):
        x = left + width * value / 100
        ax.plot((x, x), (scale_y, scale_y - .008), color='#777777', lw=.4)
        ax.text(x, scale_y - .012, str(value), ha='center', va='top', fontsize=6)
    handles = [Patch(facecolor=style['colors'][key], edgecolor='#444444', lw=.55, label=label)
               for key, label in zip(style['outcome_order'], ('Correct', 'Review', 'Incorrect'))]
    handles.append(Patch(facecolor='white', edgecolor='#333333', hatch='///', lw=.55, label='P+E'))
    fig.legend(handles=handles, loc='lower center', bbox_to_anchor=(.51, .006), ncols=4,
               frameon=False, fontsize=7, columnspacing=1.8, handlelength=1.8, borderaxespad=0)
    for extension in ('svg', 'pdf', 'png'):
        fig.savefig(out / f'figure.{extension}', dpi=300, facecolor='white')
    plt.close(fig)
    helper.write_json(out / 'font-check.json', font)
    helper.write_json(out / 'dimension-check.json', helper.check_export_dimensions(out / 'figure.svg', out / 'figure.pdf', out / 'figure.png', 300))
    for name in ('synthetic-outcomes.csv', 'figure-spec.json', 'reference-figures.json', 'render.py'):
        shutil.copyfile(HERE / name, out / name)
    if binary:
        helper.export_svg(out / 'figure.svg', helper.new_directory(out / 'delivery'), binary, 300)
    helper.manifest(out, 'synthetic-maintenance-example', {
        'data_sha256': helper.digest(HERE / 'synthetic-outcomes.csv'),
        'spec_sha256': helper.digest(HERE / 'figure-spec.json'),
        'references_sha256': helper.digest(HERE / 'reference-figures.json'),
        'renderer_sha256': helper.digest(Path(__file__)), 'helper_sha256': helper.digest(HELPER_PATH)})
    print(str(out))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--inkscape')
    args = parser.parse_args()
    render(args.out, args.inkscape)
