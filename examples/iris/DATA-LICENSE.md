# Iris 数据来源与许可

- 引用：Fisher, R. (1936). Iris [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C56C76.
- 数据页：[UCI Iris](https://archive.ics.uci.edu/dataset/53/iris)。
- 许可：[Creative Commons Attribution 4.0 International（CC BY 4.0）](https://creativecommons.org/licenses/by/4.0/)。数据页于2026-12-13核实为该许可。
- 下载：[UCI 官方 iris.zip](https://archive.ics.uci.edu/static/public/53/iris.zip)，取其中的 `bezdekIris.data`。
- 改动：`iris.csv` 仅增加英文列名；保留原文件行顺序和数值字符串，没有筛选、聚合、纠错或扰动。原始成员文件作为 `bezdekIris.data` 一并保留。
- 单位：4个测量列均为厘米（cm）；每行是 UCI 的一条植物记录。
- 版本说明：UCI 包中同时存在 `iris.data` 和 `bezdekIris.data`，数据页提示历史版本存在个别测量差异。本项目明确采用后者，不混用不同版本。

原数据、CSV和下载归档的 SHA256、物种计数及获取日期见 `data-source.json`。本项目代码的 MIT 许可不会替代数据的 CC BY 4.0 署名要求。本示例不表示原作者或 UCI 为本项目背书。

Git 检出可能转换 LF/CRLF 换行。原始字节哈希继续保留用于溯源；渲染校验采用仅统一换行后的 SHA256，不忽略任何测量值、记录顺序或其他字节变化。
