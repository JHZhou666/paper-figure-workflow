# 本机配置（2026-12-11 探测）

- Python：`D:\Software\Python\python.exe`，3.12.0。
- Inkscape：`D:\Software\Inkscape\bin\inkscape.com`，1.4.4，命令行验证通过。
- Origin：`D:\Software\Origin\Origin64.exe`，Origin2025b，10.25.212。
- Origin COM：`Origin.Application` 已注册。使用多实例类创建自己的工程，避免共享实例。
- 已有 matplotlib、numpy、pandas、openpyxl、pywin32、Pillow、PyMuPDF。
- `python` 命令当前可能指向 Windows 应用商店占位程序，`py` 启动器未找到运行时，因此优先明确指定上述 python.exe。
- 外部 Python 尚未安装 `originpro`；内置脚本直接使用 pywin32 COM，不要求安装此依赖。
- 2026-12-11 合成数据验证：COM 写入、回读、OPJU/SVG 保存已成功；导出图出现重复 demo 水印，当前 Origin 授权状态需作者确认。水印未作移除处理；正式图可先使用 Python 路线。

路径用于当前机器的执行提示；脚本支持命令行指定 Inkscape 路径。
新机器必须重新运行 doctor，不自动安装包或改全局 PATH/Origin 注册表。
