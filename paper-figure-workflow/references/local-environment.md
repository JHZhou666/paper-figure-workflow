# 环境配置与迁移

要求 Python 3.10+。基础依赖是 matplotlib、openpyxl 与 pypdf（用于 PDF 页尺寸校验）；仓库根目录的 requirements.txt 声明兼容范围，不代表其他机器已经安装。使用虚拟环境并运行 `python -m pip install -r requirements.txt`，不自动改全局环境。

安装 Skill 文件夹本身不自动安装依赖。只下载了 Skill 的使用者，也可在独立环境运行 `python -m pip install "matplotlib>=3.8,<4" "openpyxl>=3.1,<4" "pypdf>=5,<7"`。记录每个实际任务的 Python、依赖版本及复现命令。

Inkscape 需单独安装。运行 `python scripts/figure_workflow.py doctor` 检查环境；`doctor` 与 `export` 共用查找逻辑：命令行 `--inkscape`、`INKSCAPE_PATH` 环境变量、PATH、标准安装位置。自定义安装位置须显式配置；设置了无效路径时会报错。不要把维护者的磁盘路径当作用户默认路径。

Origin 仅 Windows 可选，作者明确要求时才使用。需安装 pywin32，并保证本机 Origin 正常授权、`Origin.Application` COM 可用；只用 Python 路线不需要 Origin 或 originpro。`doctor` 不会启动 Origin，不会自动安装软件或改 PATH/注册表。

字体必须在当前环境可用。英文技术示例使用 Matplotlib 自带的 DejaVu Sans；论文中的中文标签应选择已安装且包含中文字形的字体。Python 渲染及确认前会检查字体和标签字形，缺失时报错；`font-check.json` 记录实际字体及 SHA256，不会静默换用另一字体。字形检查通过仍需查看导出成品，不代表排版已合格。

维护验证环境为 Windows / Python 3.12；其他平台按实际检测和验证结果记录，不能将标准路径支持等同于已完成真机测试。本文件不记录个人研究数据、磁盘目录或授权状态。
