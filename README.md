# paper-figure-workflow

面向通用研究领域的论文出图 Skill：先明确数据与分析方案，选择真实论文中的参考图，再用 Python 绘图并通过 Inkscape 交付可编辑矢量文件。

## 如何使用

安装 Skill 后，在支持本地 Skill 的 Codex 中输入：

> 帮我用 $paper-figure-workflow 进行出图。

系统会询问缺失的研究领域、数据文件及列含义、研究问题、分组/样本结构，以及可选的期刊或尺寸要求。已有信息不会重复询问，不确定的项目可以先说明。

1. 只读检查数据，提出分析方案，等待作者同意。
2. 优先检索相关领域的 Nature、Science、Cell **主刊**参考图，标明图号、来源和期刊层级，供作者选择。
3. 建立逐图设计映射，先绘制一张真实数据样张；确认后扩展其余图，再确认完整草稿。
4. Python 正式绘图并提供源码，Inkscape 拼版，交付 SVG、PDF、PNG、数据映射、配置及复现命令。

相关性不足时会明确标注并扩展至子刊或领域期刊。参考图用于视觉表达，不能提供本研究结论，也不会复制论文中的实验数据或显著性。

## 安装 Skill

下载本仓库后，将**里面包含 `SKILL.md` 的 `paper-figure-workflow` 文件夹**复制到 `$CODEX_HOME/skills/`；未设置 `CODEX_HOME` 时使用 `~/.codex/skills/`。不要把整个仓库根目录当作 Skill 安装。

```text
仓库根目录/
├── README.md
├── LICENSE
├── requirements.txt
├── requirements-origin.txt
├── examples/
├── tests/
└── paper-figure-workflow/        ← 安装这个文件夹
    ├── SKILL.md
    ├── agents/openai.yaml
    ├── references/
    └── scripts/figure_workflow.py
```

Skill 是供代理执行的工作流程，需要代理具备读取文件、联网检索及运行 Python 的能力。内置 CLI 负责基础 XY 图、确认记录和导出，不会独立完成文献检索、统计方法选择或视觉审查。

## 运行环境

- Python 3.10+；本次在 Windows / Python 3.12 验证。
- 基础依赖：Matplotlib、openpyxl（读取 XLSX）、pypdf（检查 PDF 页尺寸）。
- Inkscape：需另行安装，用于 SVG 到 PDF/PNG 的导出。
- Origin：可选，仅 Windows 且作者明确要求时使用，另需 pywin32 和可用的 Origin 授权。

在仓库根目录创建独立环境，不需要修改全局 Python：

```sh
python -m venv .venv
```

激活环境：Windows PowerShell 使用 `.venv\Scripts\Activate.ps1`，macOS/Linux 使用 `source .venv/bin/activate`。随后运行：

```sh
python -m pip install -r requirements.txt
python paper-figure-workflow/scripts/figure_workflow.py doctor
```

若 PowerShell 不允许激活，可直接以 `.venv\Scripts\python.exe` 代替下文的 `python`。Origin 用户才需要 `python -m pip install -r requirements-origin.txt`。

Inkscape 查找顺序：`--inkscape` → `INKSCAPE_PATH` → PATH → 标准安装位置。设置的路径无效时会报错，不会悄悄使用另一个版本。

```sh
python paper-figure-workflow/scripts/figure_workflow.py doctor --inkscape "你的 Inkscape 可执行文件完整路径"
```

## 跑通一个示例

以下操作从仓库根目录执行，使用明确标注的**合成数据和自定义样式**，只演示技术流程，不代表论文结果，也不冒充经过 CNS 参考图选择的样张。

```sh
python paper-figure-workflow/scripts/figure_workflow.py inspect examples/measurements.csv
python paper-figure-workflow/scripts/figure_workflow.py draft examples/figure-spec.json --out runs/demo-draft
```

查看 `runs/demo-draft/figure.png` 或 PDF，图中数值可对照 CSV。示例预览：

![合成数据技术示例](examples/preview.png)

另提供与作者研究无关的 [UCI Iris 公开数据示例](examples/iris/README.md)：150条植物记录，许可为 CC BY 4.0，附来源、署名、原始副本和数据哈希。复现命令：

```sh
python -B examples/iris/render.py --out runs/iris-example
```

![UCI Iris 公开数据示例](examples/iris/preview.png)

**只有实际查看并确认草稿后，才执行下面的确认与正式绘图命令。** 示例中的确认文字须替换为真实确认内容，CLI 本身无法验证输入者身份。

```sh
python paper-figure-workflow/scripts/figure_workflow.py approve examples/figure-spec.json --draft runs/demo-draft --message "我已查看并确认此合成数据示例草稿" --out runs/demo-approval.json
python paper-figure-workflow/scripts/figure_workflow.py python examples/figure-spec.json --approval runs/demo-approval.json --out runs/demo-python
python paper-figure-workflow/scripts/figure_workflow.py export runs/demo-python/figure.svg --out runs/demo-delivery
```

若 Inkscape 不在 PATH，在最后一条命令中加 `--inkscape "完整可执行文件路径"`。每次重跑换一个新的 `--out`，不会覆盖或清理旧文件。

## 能力边界与复现

- CLI 直接支持折线、散点、带点折线和已定义的对称 Y 误差；分类柱状图、热图及复杂多面板由代理编写任务专用 Python 脚本。
- 通过配置调整字号、尺寸、颜色、点形、点大小、线型、图例、刻度、边框和边距。详见 [配置与执行](paper-figure-workflow/references/execution.md)。这些参数没有预设“统一 CNS 风格”。
- 参考图映射、样张确认和视觉验收由代理依据实际来源与对话维护；填写配置不等于已经完成检查。
- 确认记录绑定配置、数据、参考表、当前 CLI 源码及可选 `code_dependencies`；正式绘图前还会重新核查已确认的草稿清单和文件。修改相关内容后须重新生成并确认，旧版记录不直接兼容。
- 如需额外分析/绘图脚本参与版本检查，在配置中填写 `code_dependencies`。正式输出会附带源码与数据副本；复现时还应使用相同依赖版本。不要删除仍供确认记录引用的草稿目录。
- Origin 不保证实现 Python 扩展样式参数；需要时用专用脚本并重新确认实际外观。
- Python 绘图在生成前检查指定字体及标签字形，缺少字体/字形时报错；`font-check.json` 记录字体名称与哈希，确认记录也绑定字体文件版本。中文标签须选择当前机器已安装且支持中文的字体。
- Inkscape 导出产生 `export-check.json`，记录实际 Inkscape 版本，并以 SVG 的物理尺寸核对 PDF 页尺寸和 PNG 像素数。PDF 容差0.25 mm、PNG 容差1像素；百分比 SVG 尺寸需先转换为明确版面尺寸。尺寸通过不能代替人工视觉检查。

## 验证

```sh
python -B -m unittest discover -s tests -v
```

测试只使用合成数据，在 `validation-runs/` 下保留独立运行目录，不删除文件、不联网、不启动 Origin。覆盖代码/数据变动后的确认失效、草稿篡改、路径查找、字体字形、导出尺寸及基本渲染。Inkscape 实际导出需另行安装后验证。

已提供 [.github/workflows/tests.yml](.github/workflows/tests.yml)，在 push、pull request 或手动触发时，对 Windows/Ubuntu、Python 3.10/3.12 运行上述测试并绘制 UCI Iris 公开数据示例。工作流仅申请仓库读取权限，不部署、不发布。上传配置后应查看仓库 Actions 页的实际结果；配置存在不代表云端测试已经通过。本次本地验证为 Windows/Python 3.12，macOS 尚未实测；CI 不覆盖 Origin 和 Inkscape 真正导出。

网页上传时请确认根目录的 `.gitignore` 以及 `.github/workflows/tests.yml` 均已上传；只上传普通可见目录可能漏掉以点开头的项目。

## 开源与数据

本仓库采用 [MIT 许可证](LICENSE)。论文参考来源的许可独立于本项目；引用链接不代表获得原图再版授权。公开示例仅采用许可明确的公共数据或独立构造的技术数据，来源和许可分别标明。作者任务中的数据、衍生计数、模型结果、阈值、图形方案、脚本和截图，未经作者对具体公开内容明确同意，不得用于开源示例；改名或标为“合成”不能代替授权。提交前自行核对待上传文件，运行结果默认由 `.gitignore` 排除。
