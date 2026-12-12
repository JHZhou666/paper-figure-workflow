"""Data-driven drafts, approval records, Origin graphs and Inkscape exports.

Outputs are additive: existing output paths are refused, never cleaned up.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import math
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
import xml.etree.ElementTree as ET


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: object) -> None:
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)


def read_json(path: Path) -> dict:
    with path.open(encoding='utf-8-sig') as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise ValueError('JSON 根节点必须是对象。')
    return value


def possible_demo_watermark(root: ET.Element) -> bool:
    # Repeated standalone demo text is a hint, never a license diagnosis.
    return sum(''.join(node.itertext()).strip().casefold() == 'demo'
               for node in root.iter() if node.tag.rsplit('}', 1)[-1] == 'text') >= 3


def new_directory(path: Path) -> Path:
    path = path.resolve()
    path.mkdir(parents=True, exist_ok=False)
    return path


def read_table(path: Path, sheet: str | None = None) -> tuple[list[str], list[list]]:
    if path.suffix.lower() == '.xlsx':
        import openpyxl
        book = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            page = book[sheet] if sheet else book.worksheets[0]
            rows = [list(row) for row in page.iter_rows(values_only=True)]
        finally:
            book.close()
    elif path.suffix.lower() in {'.csv', '.tsv'}:
        with path.open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.reader(stream, delimiter='\t' if path.suffix.lower() == '.tsv' else ','))
    else:
        raise ValueError('内置脚本仅支持 CSV、TSV、XLSX。')
    if len(rows) < 2:
        raise ValueError('数据须包含列名及至少一行观测。')
    columns = [str(item).strip() if item is not None else '' for item in rows[0]]
    if any(not name for name in columns) or len(set(columns)) != len(columns):
        raise ValueError('列名必须非空且唯一。')
    values = rows[1:]
    if any(len(row) != len(columns) for row in values):
        raise ValueError('存在列数不一致的数据行。')
    return columns, values


def finite_number(value: object) -> float:
    if isinstance(value, bool) or value is None or value == '':
        raise ValueError('绘图列包含缺失/布尔值；请先核实数据。')
    number = float(value)
    if not math.isfinite(number):
        raise ValueError('绘图列包含非有限数值。')
    return number


def load_spec(path: Path) -> tuple[dict, list[dict], dict]:
    path = path.resolve()
    spec = read_json(path)
    if spec.get('schema_version') != 1:
        raise ValueError('需要 schema_version: 1。')
    context = spec.get('context', {})
    if not all(context.get(key) for key in ('field', 'question')):
        raise ValueError('请先询问作者研究领域和图要回答的问题。')
    if spec.get('chart') not in {'line', 'scatter', 'line-symbol'}:
        raise ValueError('内置图型仅支持 line、scatter、line-symbol。')
    data = spec['data']
    source = (path.parent / data['path']).resolve()
    columns, rows = read_table(source, data.get('sheet'))
    mapped = [data['x'], data['y']] + [data[key] for key in ('group', 'y_error') if data.get(key)]
    if len(mapped) != len(set(mapped)) or any(name not in columns for name in mapped):
        raise ValueError('绘图列必须存在且各角色不能使用同一列。')
    if data.get('y_error') and not data.get('error_definition'):
        raise ValueError('必须确认误差列的统计含义。')
    groups: dict[str, dict] = {}
    for row in rows:
        record = dict(zip(columns, row))
        name = str(record[data['group']]) if data.get('group') else data['y']
        if data.get('group') and (record[data['group']] is None or not name.strip()):
            raise ValueError('分组列包含空值。')
        group = groups.setdefault(name, {'name': name, 'x': [], 'y': [], 'error': []})
        group['x'].append(finite_number(record[data['x']]))
        group['y'].append(finite_number(record[data['y']]))
        if data.get('y_error'):
            error = finite_number(record[data['y_error']])
            if error < 0:
                raise ValueError('误差值必须非负。')
            group['error'].append(error)
    style = spec['style']
    for key in ('width_mm', 'height_mm', 'font_pt', 'line_pt'):
        if finite_number(style[key]) <= 0:
            raise ValueError(f'{key} 必须为正数。')
    if not re.fullmatch(r'[A-Za-z0-9 _-]+', style['font']):
        raise ValueError('内置接口仅接受由英文字母、数字、空格、下划线和连字符组成的字体名称。')
    colors = style['colors']
    if not colors or any(not re.fullmatch(r'#[0-9A-Fa-f]{6}', color) for color in colors):
        raise ValueError('颜色须为 #RRGGBB。')
    if len(groups) > len(colors):
        raise ValueError('配色数量少于分组数量，请先为每组指定颜色。')
    for group in groups.values():
        if spec['chart'] != 'scatter' and any(b <= a for a, b in zip(group['x'], group['x'][1:])):
            raise ValueError('折线每组 X 须严格递增；先向作者确认排序或重复点处理，脚本不擅自重排。')
        for axis in ('x', 'y'):
            limits = style.get(axis + 'lim')
            if limits is not None:
                if len(limits) != 2 or finite_number(limits[0]) >= finite_number(limits[1]):
                    raise ValueError('坐标范围须为两个递增有限数。')
                values = group[axis]
                errors = group['error'] if axis == 'y' and group['error'] else [0] * len(values)
                if any(value - error < limits[0] or value + error > limits[1] for value, error in zip(values, errors)):
                    raise ValueError('指定坐标范围会裁剪数据或误差线，请先与作者确认并调整。')
    if not all(spec.get('labels', {}).get(key) for key in ('x', 'y')):
        raise ValueError('须提供 X/Y 标签并核实单位。')
    fingerprints = {'spec_sha256': digest(path), 'data_sha256': digest(source)}
    refs = spec.get('references', {})
    if not refs.get('selection'):
        raise ValueError('需要作者的参考风格选择，或明确的自定义风格请求。')
    if not refs.get('custom'):
        reference_path = (path.parent / refs['candidates_file']).resolve()
        candidates = read_json(reference_path)['candidates']
        selected = refs.get('selected_ids', [])
        by_id = {item['id']: item for item in candidates}
        if not selected or len(by_id) != len(candidates):
            raise ValueError('参考图编号须唯一，且必须记录作者选定的编号。')
        for selected_id in selected:
            item = by_id.get(selected_id, {})
            if not all(item.get(key) for key in ('title', 'journal', 'year', 'tier', 'article_url', 'figure', 'verified_at', 'evidence')):
                raise ValueError(f'参考图 {selected_id} 缺少核实记录。')
            if not str(item['article_url']).startswith(('https://', 'http://')):
                raise ValueError('参考图原文 URL 不合法。')
        fingerprints['references_sha256'] = digest(reference_path)
    return spec, list(groups.values()), fingerprints


def require_approval(spec_path: Path, approval_path: Path) -> tuple[dict, list[dict], dict]:
    spec, groups, fingerprints = load_spec(spec_path)
    approval = read_json(approval_path)
    if approval.get('fingerprints') != fingerprints or not approval.get('author_confirmation'):
        raise ValueError('配置/数据/参考表已变化，或缺少作者确认。请重新生成草稿并确认。')
    return spec, groups, fingerprints


def python_figure(spec: dict, groups: list[dict], out: Path, draft: bool) -> None:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    style = spec['style']
    plt.rcParams.update({'font.family': style['font'], 'font.size': style['font_pt'], 'svg.fonttype': 'none', 'pdf.fonttype': 42})
    figure, ax = plt.subplots(figsize=(style['width_mm'] / 25.4, style['height_mm'] / 25.4), layout='constrained')
    for index, group in enumerate(groups):
        ax.errorbar(group['x'], group['y'], yerr=group['error'] or None, color=style['colors'][index], label=group['name'],
                    marker='o' if spec['chart'] != 'line' else None, markersize=3,
                    linestyle='none' if spec['chart'] == 'scatter' else '-', linewidth=style['line_pt'], capsize=2)
    ax.set(xlabel=spec['labels']['x'], ylabel=spec['labels']['y'])
    for axis in ('x', 'y'):
        if axis + 'lim' in style:
            getattr(ax, 'set_' + axis + 'lim')(style[axis + 'lim'])
    if len(groups) > 1:
        ax.legend(frameon=False, fontsize=style['font_pt'])
    ax.spines[['top', 'right']].set_visible(False)
    if draft:
        ax.set_title('DRAFT', fontsize=style['font_pt'])
    figure.savefig(out / 'figure.svg')
    figure.savefig(out / 'figure.png', dpi=300)
    if not draft:
        figure.savefig(out / 'figure.pdf')
    plt.close(figure)


def manifest(out: Path, stage: str, fingerprints: dict | None = None) -> None:
    write_json(out / 'manifest.json', {'stage': stage, 'created_at': datetime.now(timezone.utc).isoformat(),
               'fingerprints': fingerprints, 'visual_review': 'pending',
               'files': [{'name': path.name, 'bytes': path.stat().st_size, 'sha256': digest(path)}
                         for path in sorted(out.iterdir()) if path.is_file()]})


def origin_figure(spec: dict, groups: list[dict], out: Path) -> None:
    import pythoncom
    from win32com.client import dynamic
    # Origin.Application always creates a separate session (official COM docs).
    dispatch = pythoncom.CoCreateInstanceEx('Origin.Application', None,
                                            pythoncom.CLSCTX_LOCAL_SERVER, None,
                                            (pythoncom.IID_IDispatch,))[0]
    app = dynamic.Dispatch(dispatch)
    app.Visible = 0

    def execute(script: str) -> None:
        if not app.Execute(script):
            raise RuntimeError('Origin LabTalk 执行失败：' + script)

    # Escape user-facing strings before including them in LabTalk statements.
    def text(value: str) -> str:
        if any(char in str(value) for char in ('"', '\n', '\r', ';', '%', '$', '\\')):
            raise ValueError('内置 Origin 标签暂不支持引号、分号、替换符和转义序列，请用任务专用脚本。')
        return str(value)

    try:
        app.CreatePage(2, 'PFData', 'Origin', 2)
        execute('win -a PFData; wks.ncols=' + str(sum(3 if group['error'] else 2 for group in groups)) + ';')
        plot_type = {'line': 200, 'scatter': 201, 'line-symbol': 202}[spec['chart']]
        offset = 0
        for index, group in enumerate(groups):
            width = 3 if group['error'] else 2
            values = [list(items) for items in zip(group['x'], group['y'], group['error'])] if group['error'] else [list(items) for items in zip(group['x'], group['y'])]
            if not app.PutWorksheet('[PFData]Sheet1', values, 0, offset):
                raise RuntimeError('写入 Origin 数据失败。')
            actual = app.GetWorksheet('[PFData]Sheet1', 0, offset, len(values) - 1, offset + width - 1)
            if len(actual) != len(values) or any(len(observed) != len(expected) or any(not math.isclose(float(a), b, rel_tol=1e-12, abs_tol=1e-12) for a, b in zip(observed, expected)) for observed, expected in zip(actual, values)):
                raise RuntimeError('Origin 源数据回读与输入不一致。')
            execute(f'win -a PFData; wks.col{offset + 1}.type=4; wks.col{offset + 2}.type=1;')
            if group['error']:
                execute(f'wks.col{offset + 3}.type=3;')
            execute(f'wks.col{offset + 2}.lname$="{text(group["name"])}";')
            if index == 0:
                app.CreatePage(3, 'PFGraph', 'Origin', 2)
            mapping = ','.join(str(offset + item) for item in range(1, width + 1))
            color = spec['style']['colors'][index]
            rgb = ','.join(str(int(color[start:start + 2], 16)) for start in (1, 3, 5))
            execute(f'plotxy iy:=[PFData]Sheet1!({mapping}) plot:={plot_type} color:=color({rgb}) size:=3 ogl:=[PFGraph]1!;')
            offset += width
        style = spec['style']
        execute('win -a PFGraph;')
        # Page width/height are dots, using the page resolution rather than assuming DPI.
        execute('page.kar=0; page.updatetoprinter=0;')
        execute(f'page.width={style["width_mm"]}/25.4*page.resx; page.height={style["height_mm"]}/25.4*page.resy;')
        execute('layer.unit=1; layer.left=18; layer.top=10; layer.width=75; layer.height=72;')
        execute(f'label -xb "{text(spec["labels"]["x"])}"; label -yl "{text(spec["labels"]["y"])}";')
        execute(f'xb.fsize={style["font_pt"]}; yl.fsize={style["font_pt"]}; xb.font=font("{style["font"]}"); yl.font=font("{style["font"]}");')
        execute(f'layer.x.label.pt={style["font_pt"]}; layer.y.label.pt={style["font_pt"]}; layer.x.label.font=font("{style["font"]}"); layer.y.label.font=font("{style["font"]}");')
        for index, group in enumerate(groups):
            color = style['colors'][index]
            rgb = ','.join(str(int(color[start:start + 2], 16)) for start in (1, 3, 5))
            # Select the actual Y dataset; error plots may add extra plot indices.
            col = 2 + sum(3 if previous['error'] else 2 for previous in groups[:index])
            execute(f'set [PFData]Sheet1!col({col}) -c color({rgb}); set [PFData]Sheet1!col({col}) -w {style["line_pt"]};')
        execute('layer -a;')
        for axis in ('x', 'y'):
            if axis + 'lim' in style:
                lo, hi = style[axis + 'lim']
                execute(f'layer.{axis}.from={lo}; layer.{axis}.to={hi};')
        if len(groups) > 1:
            execute('legend -r;')
            execute(f'legend.font=font("{style["font"]}"); legend.fsize={style["font_pt"]};')
        else:
            execute('legend.show=0;')
        project = out / 'figure.opju'
        if not app.Save(str(project)):
            raise RuntimeError('Origin 保存 OPJU 失败。')
        execute(f'expGraph type:=svg filename:="figure" path:="{out}" overwrite:=skip tr.Margin:=2;')
        if not (out / 'figure.svg').is_file() or not project.is_file():
            raise RuntimeError('Origin 未生成所需 SVG/OPJU。')
        # Read back the actual worksheet so write failures do not pass silently.
        actual = app.GetWorksheet('[PFData]Sheet1')
        write_json(out / 'origin-readback.json', {'worksheet': 'PFData/Sheet1', 'data': actual})
        svg_root = ET.parse(out / 'figure.svg').getroot()
        demo_watermark = possible_demo_watermark(svg_root)
        write_json(out / 'origin-check.json', {'data_readback_matches': True, 'possible_demo_watermark': demo_watermark,
                   'publication_ready': False, 'visual_review': 'pending',
                   'note': '检测到疑似演示水印，请确认 Origin 授权。' if demo_watermark else '须人工检查正式导出外观。'})
        app.Exit()
    except Exception:
        app.Visible = 1
        raise


def export_svg(source: Path, out: Path, binary: str, dpi: int) -> None:
    if source.suffix.lower() != '.svg':
        raise ValueError('请提供已完成拼版的 SVG。')
    root = ET.parse(source).getroot()
    counts = {kind: sum(1 for node in root.iter() if node.tag.rsplit('}', 1)[-1] == kind)
              for kind in ('path', 'text', 'image', 'use')}
    if not counts['path'] and not any(node.tag.rsplit('}', 1)[-1] in {'rect', 'circle', 'ellipse', 'line', 'polyline', 'polygon'} for node in root.iter()):
        raise ValueError('未发现可编辑矢量几何对象，不能宣称为矢量图。')
    # No remote/linked image dependencies or active content in a delivery SVG.
    for node in root.iter():
        if node.tag.rsplit('}', 1)[-1] in {'script', 'foreignObject'}:
            raise ValueError('SVG 包含不允许的主动内容。')
        for key, value in node.attrib.items():
            if key.rsplit('}', 1)[-1] == 'href' and not value.startswith(('#', 'data:image/')):
                raise ValueError('SVG 存在外链依赖，请先嵌入获准使用的素材。')
    shutil.copyfile(source, out / 'figure.svg')
    for extension in ('pdf', 'png'):
        result = subprocess.run([binary, str(out / 'figure.svg'), '--export-area-page',
                                 f'--export-filename={out / ("figure." + extension)}', f'--export-dpi={dpi}'],
                                capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=90)
        target = out / ('figure.' + extension)
        if result.returncode or not target.is_file() or target.stat().st_size == 0:
            raise RuntimeError('Inkscape 导出失败：' + result.stderr)
    write_json(out / 'svg-check.json', {'counts': counts, 'width': root.get('width'), 'height': root.get('height'),
               'viewBox': root.get('viewBox'), 'raster_components_present': bool(counts['image']),
               'possible_demo_watermark': possible_demo_watermark(root),
               'text_editability': 'live text present' if counts['text'] else 'no live text detected',
               'visual_review': 'pending'})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('doctor')
    inspect = commands.add_parser('inspect')
    inspect.add_argument('data', type=Path)
    inspect.add_argument('--sheet')
    for name in ('draft', 'python', 'origin'):
        command = commands.add_parser(name)
        command.add_argument('spec', type=Path)
        command.add_argument('--out', type=Path, required=True)
        if name != 'draft':
            command.add_argument('--approval', type=Path, required=True)
    approve = commands.add_parser('approve')
    approve.add_argument('spec', type=Path)
    approve.add_argument('--draft', type=Path, required=True)
    approve.add_argument('--message', required=True)
    approve.add_argument('--out', type=Path, required=True)
    export = commands.add_parser('export')
    export.add_argument('svg', type=Path)
    export.add_argument('--out', type=Path, required=True)
    export.add_argument('--inkscape', default=r'D:\Software\Inkscape\bin\inkscape.com')
    export.add_argument('--dpi', type=int, default=300)
    args = parser.parse_args()
    if args.command == 'doctor':
        binary = shutil.which('inkscape') or r'D:\Software\Inkscape\bin\inkscape.com'
        report = {'python': sys.executable, 'modules': {name: bool(importlib.util.find_spec(name)) for name in ('matplotlib', 'openpyxl', 'win32com')}}
        if Path(binary).is_file():
            report['inkscape'] = subprocess.check_output([binary, '--version'], text=True, timeout=20).strip()
        if sys.platform == 'win32':
            import winreg
            try:
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r'Origin.Application\CLSID') as key:
                    report['origin_com_clsid'] = winreg.QueryValue(key, None)
            except FileNotFoundError:
                report['origin_com_clsid'] = None
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.command == 'inspect':
        columns, rows = read_table(args.data, args.sheet)
        print(json.dumps({'path': str(args.data.resolve()), 'sha256': digest(args.data), 'columns': columns,
                          'rows': len(rows), 'missing_by_column': {name: sum(row[index] is None or row[index] == '' for row in rows) for index, name in enumerate(columns)}}, ensure_ascii=False, indent=2))
    elif args.command == 'approve':
        _, _, fingerprints = load_spec(args.spec)
        draft_manifest = read_json(args.draft / 'manifest.json')
        if draft_manifest.get('stage') != 'draft' or draft_manifest.get('fingerprints') != fingerprints:
            raise ValueError('草稿不对应当前配置和数据。')
        for file in draft_manifest['files']:
            if digest(args.draft / file['name']) != file['sha256']:
                raise ValueError('草稿文件已变化，请重新生成草稿。')
        if not args.message.strip():
            raise ValueError('确认说明不能为空。')
        write_json(args.out, {'fingerprints': fingerprints, 'draft_manifest_sha256': digest(args.draft / 'manifest.json'),
                            'author_confirmation': args.message, 'confirmed_at': datetime.now(timezone.utc).isoformat()})
        print(str(args.out.resolve()))
    elif args.command == 'export':
        if args.dpi < 72 or args.dpi > 2400:
            raise ValueError('DPI 需在 72–2400 之间。')
        out = new_directory(args.out)
        export_svg(args.svg, out, args.inkscape, args.dpi)
        manifest(out, 'inkscape-export', {'svg_input_sha256': digest(args.svg)})
        print(str(out))
    else:
        spec, groups, fingerprints = load_spec(args.spec) if args.command == 'draft' else require_approval(args.spec, args.approval)
        out = new_directory(args.out)
        snapshot = json.loads(json.dumps(spec))
        source = (args.spec.resolve().parent / spec['data']['path']).resolve()
        local_source = out / ('input-data' + source.suffix.lower())
        shutil.copyfile(source, local_source)
        snapshot['data']['path'] = local_source.name
        if not spec['references'].get('custom'):
            reference_source = (args.spec.resolve().parent / spec['references']['candidates_file']).resolve()
            shutil.copyfile(reference_source, out / 'reference-figures.json')
            snapshot['references']['candidates_file'] = 'reference-figures.json'
        write_json(out / 'figure-spec.json', snapshot)
        shutil.copyfile(Path(__file__), out / 'workflow-source.py')
        if args.command != 'draft':
            shutil.copyfile(args.approval, out / 'input-approval.json')
        write_json(out / 'data-summary.json', {'groups': [{'name': group['name'], 'n': len(group['x'])} for group in groups], 'fingerprints': fingerprints})
        if args.command == 'origin':
            origin_figure(spec, groups, out)
        else:
            python_figure(spec, groups, out, draft=args.command == 'draft')
        manifest(out, args.command, fingerprints)
        print(str(out))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(f'{type(error).__name__}: {error}', file=sys.stderr)
        sys.exit(1)
