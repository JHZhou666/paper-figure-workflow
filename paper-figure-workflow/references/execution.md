# 配置与执行

脚本帮助：

```powershell
python scripts/figure_workflow.py --help
python scripts/figure_workflow.py doctor
```

## 数据

内置脚本支持 CSV/TSV 和 XLSX（需 openpyxl）。XLSX 使用第一行列名和指定工作表；公式须有已计算缓存，否则报告缺失，不能默认为零。
绘图采用数值 XY 的长表结构：一行一个观测点，可提供分组列和已经定义好的对称 Y 误差列。
不自动汇总重复值。重复 X 的折线需先确认连接/汇总方式；列定义与统计选择由作者明确。

## 配置示例

下例为格式示例，必须按任务填写领域、科学问题、路径、参考图选择与逐图设计；参数仅为示例，不代表 CNS 统一规范：

```json
{
  "schema_version": 1,
  "context": {"field": "作者提供的领域", "question": "这张图回答的问题"},
  "data": {"path": "measurements.csv", "x": "time", "y": "value", "group": "group"},
  "chart": "line-symbol",
  "labels": {"x": "Time (s)", "y": "Response (a.u.)"},
  "style": {"width_mm": 100, "height_mm": 75, "font": "Arial", "font_pt": 8, "line_pt": 1, "colors": ["#0072B2", "#D55E00"]},
  "references": {"selection": "作者选择 A 的布局与 B 的配色", "candidates_file": "reference-figures.json", "selected_ids": ["A", "B"]},
  "style_reference_map": [
    {
      "figure_id": "main-01",
      "panel_ids": ["a"],
      "sources": [
        {"reference_id": "A", "figure": "Fig. 2", "panel": "a", "role": "layout-and-axes"},
        {"reference_id": "B", "figure": "Fig. 3", "panel": "b", "role": "palette"}
      ],
      "scientific_match": "同类分组观测的时间变化比较；须按实际来源核实并填写",
      "design": {
        "layout": {"value": "single panel, 100 x 75 mm", "basis": "adapted", "reason": "本图输出尺寸"},
        "typography": {"font": "Arial", "font_pt": 8, "basis": "estimated", "reason": "仅能从参考图观察字号层级"},
        "axes": {"value": "linear axes with explicit units", "basis": "observed"},
        "palette": {"group_1": "#0072B2", "group_2": "#D55E00", "basis": "estimated"},
        "line": {"line_pt": 1, "basis": "estimated"},
        "legend": {"value": "upper right", "basis": "observed"}
      },
      "adaptations": ["单位、样本量和误差表达使用作者数据定义，不复制参考论文数值"],
      "implementation": "style 参数及实际执行的绘图脚本",
      "review_status": "pending"
    }
  ],
  "sample_review": {"figure_id": "main-01", "status": "pending", "author_message": null},
  "visual_review": {"status": "pending", "checked_files": [], "findings": []}
}
```

数据路径和参考表路径相对于配置文件。可选 `data.sheet`（XLSX）、`data.y_error`、`data.error_definition`；使用误差列必须说明 SD/SEM/CI/其他定义。
可选 `style.xlim`、`style.ylim`，只允许两个有限递增数值。数据点超出指定范围时拒绝，需要先与作者明确裁剪意图。
首版图型：`line`、`scatter`、`line-symbol`。不能将分类柱状图伪装成数值折线。
参考表每个对象采用 literature-style.md 的字段；选定编号必须在表中存在且有原文 URL、图号和验证说明。作者放弃文献调研时用 `references: {"selection": "作者明确要求自定义风格，无文献参考", "custom": true}`，不能自行放弃默认调研。

## 设计与确认记录

- `style_reference_map` 覆盖每张主图、补充图及具有不同图型的面板。来源编号须对应参考表中的实际论文、层级、图号和链接；不能保留示例图号。分别写明布局、配色等借鉴角色及科学关系匹配理由，必要时补充检索并请作者选择。
- `design` 记录布局/物理尺寸、字体字号、坐标刻度、颜色语义、线宽/点形、图例、间距及误差表达等相关维度。`basis` 区分 `observed`（可见事实）、`estimated`（估计参数）、`adapted`（因本数据调整）；无法确定的项目注明未知，不能编造。`adaptations` 解释必要差异，`implementation` 指向实际配置或代码。
- 每张图的设计须与顶层 `style` 及任务脚本的实际设置一致。上例不是通用绘图模板：须先查看真实参考图，再填写和实现参数。作者明确选择自定义风格时，可用逐图 `custom_design` 和授权原文代替文献来源，不自行伪造参考。
- `sample_review` 先记为 `pending`；展示真实数据样张和参考对照后，仅按作者实际回复记录确认原文、已确认的草稿文件/配置 SHA256、适用范围及状态。确认后再扩展其余图件。样张确认不批准尚未展示的图；单图样张覆盖完整草稿时可同时完成草稿确认。
- `visual_review` 只记录实际看过的 PNG/PDF 文件版本、检查方式、逐项结果和待改项。未查看或未解决的问题保持待查/待改，自动边界及矢量检查不能代替视觉验收。

这些新增字段由代理维护，内置 CLI 会随配置保留，但不会自动实现设计拆解、验证映射、检查样张授权或执行视觉验收。通用 CLI 只渲染其已支持的 `style` 参数；其他视觉设置须由实际执行的任务脚本落实。不得因为填入这些字段就宣称已完成相应操作。

## 流程命令

这些命令只实现绘图执行和草稿确认记录，不会替作者批准分析方案或选择参考图。
先完成第 1 步的研究领域/数据沟通并获得分析方案同意，再检索参考图、由作者选择风格并拆解设计，之后运行下列绘图命令。先生成代表性的真实数据风格样张并等待确认，再扩展其余图件；样张确认记录由代理维护，内置 CLI 没有单独的样张确认命令。
正式绘图默认使用 Python。脚本未内置独立的分析方案批准命令，需由代理核实对话中的实际同意并保留任务记录。

```powershell
# 只读检查；--sheet 可选。
python scripts/figure_workflow.py inspect measurements.csv

# 新建目录，保存样张 SVG/PNG、数据摘要和配置快照。
# 展示参考对照并获作者确认后，再生成其他图件。
python scripts/figure_workflow.py draft figure-spec.json --out runs/draft-001

# 仅在作者看过完整草稿并确认后执行；样张不覆盖尚未展示的图件。
# 单图样张已是完整草稿且确认覆盖该图时，可以使用同一次确认。
python scripts/figure_workflow.py approve figure-spec.json --draft runs/draft-001 --message '作者已确认当前草稿的配色、布局和字号' --out runs/approval-001.json

# 默认正式绘图路线：Python，保存 workflow-source.py、配置和数据副本。
python scripts/figure_workflow.py python figure-spec.json --approval runs/approval-001.json --out runs/python-001

# 单图导出；多面板时先由任务脚本产生完成拼版的 SVG。
python scripts/figure_workflow.py export runs/python-001/figure.svg --out runs/delivery-001

# 仅在作者另外明确要求 Origin 时使用以下替代命令。
python scripts/figure_workflow.py origin figure-spec.json --approval runs/approval-001.json --out runs/origin-001
```

每条命令拒绝覆盖已有输出。`approve` 将批准绑定到配置、数据、参考表、当前 CLI 源码、可选 code_dependencies 及草稿文件 SHA256；正式绘图会重新核查草稿清单及各文件。旧版确认缺少代码指纹或草稿路径时须重新生成并确认。此机制不能替代真实用户授权，确认记录引用的草稿目录须保留；input-approval.json 是原确认记录的归档，不是迁移到其他位置后的自动批准。
导出后检查 `manifest.json`；脚本记录尺寸、文本/路径/栅格对象数量，但不宣称已完成视觉审查。
Python 图的 `font-check.json` 记录实际字体及字形检查结果，字体文件哈希参与确认指纹；字体或所需字形缺失时拒绝继续，需修改字体并重新确认。Inkscape 导出额外保存 `export-check.json`，包含工具版本及 SVG/PDF/PNG 尺寸一致性检查（PDF 0.25 mm、PNG 1像素容差）。这些技术检查不能替代人工视觉审查。
交付时提供实际执行的 Python 绘图/分析代码、数据映射、配置和依赖版本，注明工作目录、Python 可执行文件以及完整复现命令。
内置脚本的输出目录含 `workflow-source.py`、`input-data.*` 和调整为相对路径的 `figure-spec.json`。可从该目录加载源码中的 `load_spec` 与 `python_figure` 重新渲染到新目录；这属于重现已交付图，若修改配置或数据，按新版本重新确认。
需要额外统计分析或复杂拼版时，另保存实际执行的任务脚本，不声称通用 CLI 已实现这些统计方法或全部拼版操作。

## Python 样式参数与代码依赖

以下为通用 Python XY 渲染器实际支持的可选参数；数值为示例，并非期刊规范。

| style 字段 | 含义 |
|---|---|
| marker / markers | 单一点形或按分组出现顺序指定点形列表，例如 o、s、^、D；markers 优先 |
| marker_size_pt / capsize_pt | 点大小与误差线端帽大小，pt，允许零 |
| linestyle | -、--、-.、:、none；散点图仍不连线 |
| legend_location / legend_columns | 例如 upper right、lower left、none，以及正整数列数 |
| tick_font_pt / axis_line_pt | 刻度字号及轴线宽度，pt |
| xticks / yticks | 严格递增的数值刻度；不能超出已指定的轴范围 |
| visible_spines | 例如 ["left", "bottom"]；也可按参考图使用四边框 |
| margins | left/right/bottom/top，0–1 比例，替代自动布局 |

草稿与正式图使用相同的绘图外观；草稿状态在 manifest 中标明，不自动添加会改变布局的 DRAFT 标题。两阶段均保存 SVG、PDF、PNG。多面板间距和未支持的视觉设计仍由任务专用脚本实现；Origin 路线不承诺实现上述扩展参数。

顶层 `code_dependencies` 可列出实际参与分析或绘图的脚本路径（相对于配置文件），例如 `["analysis.py", "plot-panels.py"]`。CLI 只进行哈希绑定和副本交付，不会执行或发现脚本的其他隐式依赖；须如实列出会影响结果的代码。需要复现时还应记录依赖版本。

`doctor` 与 `export` 共用 Inkscape 查找规则：显式 `--inkscape` → `INKSCAPE_PATH` → PATH → 标准安装位置。配置了无效路径时立即报错；自定义安装目录应明确指定，具体命令见仓库 README。

## Origin 技术边界

使用已注册的 `Origin.Application` 多实例 COM；不是 `ApplicationSI`，不接管用户当前会话。
仅对自身新实例创建页面、写入数据、设置标签/样式、保存与关闭。COM 超时或许可证弹窗时停止，不能杀掉所有 Origin 进程或重复发送可能已经执行的操作。
失败时在可用情况下保留当前新工程并说明问题。外层设置合理超时，超时后先核实进程和产物，避免盲目重试。
保存后重新读取本次工程中的数据并核对；最终人工重开 OPJU 检查编辑/更新能力，尚未检查时如实报告。
简单图的 Origin/Python 样式不承诺像素一致，以作者批准的视觉目标为准；正式 Origin 导出仍须查看预览。

官方接口参考：
- https://docs.originlab.com/com/classes/application/
- https://docs.originlab.com/com/classes/application/putworksheet/
- https://docs.originlab.com/x-function/ref/plotxy/
- https://docs.originlab.com/x-function/ref/expgraph/
- https://inkscape.org/doc/inkscape-man.html
