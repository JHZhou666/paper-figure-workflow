# 公开数据示例：UCI Iris

数据来自 [UCI 官方 Iris 数据集](https://archive.ics.uci.edu/dataset/53/iris)，共150条记录，3个物种各50条，使用 [CC BY 4.0 许可](DATA-LICENSE.md)。本目录不包含作者任务中的数据、模型结果、阈值或图形方案。

![UCI Iris 花萼和花瓣测量](preview.png)

左图展示花萼长度与宽度，右图展示花瓣长度与宽度，单位均为厘米；颜色和点形区分物种。每点对应一条公开记录，保留重叠点，没有扰动、筛选、聚合或推断性统计。图形展示测量分布，不评价模型性能。

## 复现

从仓库根目录安装 `requirements.txt`，然后执行：

```sh
python -B examples/iris/render.py --out runs/iris-example
```

需要 Inkscape 矢量导出时：

```sh
python -B examples/iris/render.py --out runs/iris-inkscape --inkscape "Inkscape可执行文件完整路径"
```

输出包含 Python 源码、输入副本、来源许可、SVG/PDF/PNG、数据/字体/尺寸检查和执行清单；`delivery/` 为 Inkscape 导出。已有目录不会被覆盖或清理。

跨系统检出可能在 LF 与 CRLF 换行之间转换。绘图前的 SHA256 检查只将 CRLF 统一为 LF，保留其余所有字节、记录顺序及数值检查；来源清单同时保留下载时的原始字节哈希与换行归一化哈希。

这是一套公开数据与复现的维护示例，没有声明它来自某张 CNS 图，也不代表作者任务已经确认。真实论文任务仍按 Skill 执行研究领域询问、分析方案同意、参考图选择和真实数据草稿确认。
