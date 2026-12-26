# PDF工具

Windows 中文桌面工具箱，集成 PDF 编辑与转换、截图识别、批量 OCR 校对、Office 转换、图片和音视频处理。可以拖入文件开始，也可以用命令行或 Codex Skill 批量处理。

**4.1 版**　·　8 类工具　·　96 项功能　·　84 张入口卡片　·　23 章图文教程

[图文教程](使用说明.md) · [全部工具与命令 ID](功能与验证.md) · [CleverPDF 和万彩办公大师功能对照](功能对照.md) · [Codex Skill](Codex%20Skill/pdf-tools/SKILL.md)

![PDF工具工作台，支持拖放、搜索、截图识别和常用工具](教程配图/start.png)

## Windows 独立安装包

[**下载 PDF工具 4.1.0 安装包 · Windows x64**](https://github.com/sezejmatthias-afk/PDF-Tools/releases/download/v4.1.0/PDF-Tools-4.1.0-Setup-x64.exe) · [发行说明与 SHA-256](https://github.com/sezejmatthias-afk/PDF-Tools/releases/tag/v4.1.0)

1. 下载并双击安装包，按向导为当前用户安装。从 Windows 开始菜单打开「PDF工具 4.1」。运行环境已内置，安装过程可离线完成。安装包未作代码签名。
2. PDF 合并、拆分、编辑等功能无需模型。需要文字识别时，点工作台右上角「本地处理 → 复制下载地址」，在浏览器下载 [RapidOCR 1.4.4 的 .whl 文件](https://pypi.org/project/rapidocr-onnxruntime/1.4.4/#files)，点击「导入模型」。程序只提取三份经 SHA-256 核对的模型。也可自行配置 Umi-OCR。
3. 「偏好设置 → 资料目录」打开 `%LOCALAPPDATA%\PDF-Tools`，安装版的 `组件` 和 `用户数据` 均存放在这里。外部 Office、PDF24、语音模型等按需准备。语音转写时如未另配静音检测模型，请取消「过滤静音片段」。
4. 更新前关闭应用并等待任务结束，重新运行安装包即可。卸载请使用 Windows「设置 → 应用」，个人资料、手动添加的组件和导出文件会保留。

安装版的程序目录默认为 `%LOCALAPPDATA%\Programs\PDF-Tools\app`。在该目录中可用 `.\runtime\python.exe` 代替下文中的 `.\.venv\Scripts\python.exe` 调用命令行和 Skill。单独使用 Skill 时将 `PDFTOOLS_HOME` 指向该程序目录。

## 从源码运行

1. 准备 64 位 Windows 10 或 11、[Python 3.12 x64](https://www.python.org/downloads/windows/) 和 Windows 的 .NET Framework 4.x。安装 Python 时保留 `py` 启动器，或将 Python 加入 PATH。
2. [下载源码 ZIP](https://github.com/sezejmatthias-afk/PDF-Tools/archive/refs/heads/main.zip) 并完整解压到自己有写入权限的目录。也可以用 Git 克隆仓库。
3. 双击项目根目录的 `setup.cmd`。首次安装会联网下载 Python 依赖，在本目录创建 `.venv`，构建桌面界面、离线教程和启动器。看到 `Build complete.` 后，双击新生成的 `PDF工具.exe`。
4. 拖入两份 PDF，点「合并 PDF」，调整顺序并预览输出位置。默认在第一份文件旁的「PDF工具结果」中创建新目录。按 `F1` 查看教程，按 `Ctrl + K` 搜索工具。

请保留整个项目文件夹。启动器需要同目录中的 `.venv`、`程序` 和配图。迁移到另一台电脑时请重新下载源码并执行安装。更新界面或教程后，可在项目根目录运行 `.\.venv\Scripts\python.exe -B build.py` 重新生成界面。

## 常用任务

| 需要做的事 | 从这里开始 |
| --- | --- |
| 合并、拆分、删页、旋转、压缩 | 拖入 PDF，选择推荐操作，核对页码和顺序后生成副本 |
| 批注、填写表单、加书签、手写签名 | 左侧「编辑与签名」打开文档，修改后另存。手写签名为图形 |
| 屏幕取字、扫描件转可搜索 PDF | 顶部「截图识别」或「文字识别 OCR」，在校对窗口逐页检查金额、数字和姓名 |
| PDF 与 Office、图片互转 | 打开「格式转换」，根据文档是否有文字层选择提取或 OCR |
| 用以前的工具名查找入口 | 「全部工具 → 按原工具查找」，可查 CleverPDF 和万彩办公大师的 105 个名称 |
| 批量改名、提取音频、录屏和自动处理 | 在「文件管理」「音频与视频」「录屏与演示」或「工作流」选择任务 |

![OCR 图文校对，通过文字定位原图](教程配图/proof.png)

## 本机组件

源码包含应用、界面、命令行、教程与集成代码。Python 包在安装时按 [requirements.txt](requirements.txt) 获取。外部应用、驱动和单独的离线模型需要自行准备。截图和[原版实测记录](96项实测报告.html)来自已配置部分组件的 Windows 环境，扫描仪实机进纸当时未验证。报告下载后可用浏览器打开。

| 功能 | 配置方法 |
| --- | --- |
| 常用 PDF 操作、内置 OCR、图片和媒体处理 | 安装脚本准备 PyMuPDF、RapidOCR 和 imageio-ffmpeg 等依赖。没有 Umi-OCR 时可选择「内置 RapidOCR」 |
| PDF24 转换、压缩、归档校验 | 按需在本机安装 [PDF24 Creator](https://tools.pdf24.org/zh/creator)。程序检查安装目录和注册表。选择原生操作时可能打开 PDF24 窗口 |
| PDF24 的 Tesseract OCR | 把 [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) 的 `chi_sim.traineddata`、`chi_tra.traineddata`、`eng.traineddata` 放到 `组件/tessdata/` |
| Umi-OCR 引擎 | 将兼容的 [Umi-OCR](https://github.com/hiroi-sora/Umi-OCR) 解压至 `组件/Umi-OCR/`，确保 `UmiOCR-data/plugins/win7_x64_RapidOCR-json/` 内有 `RapidOCR-json.exe`、`rapidocr.py` 和配套模型 |
| Office 导出 | 按转换类型准备 Windows 桌面版 Microsoft Office 或兼容的 WPS 演示。复杂文档需复核版式 |
| Ghostscript 与 7-Zip | 安装到系统默认的 Program Files 目录，或将完整组件放到 `组件/gs/` 和 `组件/7-Zip/`，分别保留 `bin/gswin64c.exe` 和 `7z.exe` |
| 离线语音转写 | 准备本机 [faster-whisper](https://github.com/SYSTRAN/faster-whisper) 的 small 或 large-v3-turbo 模型缓存。程序在 `HF_HOME` 或默认的 `~/.cache/huggingface` 下查找 `hub/models--*--faster-whisper-*/snapshots/` |
| 扫描、虚拟打印与录音 | 需要对应的本机设备、驱动和系统权限。虚拟打印使用 Microsoft Print to PDF。安装脚本不更改系统打印服务或开机启动项 |

## 命令行与 Codex Skill

安装后在项目根目录打开 PowerShell。以下命令依次查看组件、搜索工具、读取参数、运行独立的合并测试。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 .\程序\cli.py doctor
.\.venv\Scripts\python.exe -B -X utf8 .\程序\cli.py list 合并
.\.venv\Scripts\python.exe -B -X utf8 ".\Codex Skill\pdf-tools\scripts\pdf_tools.py" describe merge
.\.venv\Scripts\python.exe -B -X utf8 .\smoke_test.py
```

要在 Codex 中使用，请把 [pdf-tools 目录](Codex%20Skill/pdf-tools) 放入自己的 Skill 目录，并把用户环境变量 `PDFTOOLS_HOME` 设为本项目根目录的绝对路径。重启 Codex 后可用 `$pdf-tools` 指定任务。直接调用仓库中的脚本时会自动定位项目。请求格式和预览步骤见 [SKILL.md](Codex%20Skill/pdf-tools/SKILL.md)。

## 文件与隐私

- 应用在本机处理文件。任务记录、偏好、草稿、粘贴的图片和校对索引可能包含文件路径或内容，默认位于 `用户数据/`。可以通过环境变量 `PDFTOOLS_DATA` 指定其他本机目录。
- 分享工程前检查输入文件、处理结果、截图、缓存和密钥。请勿把个人文档放入源码或教程配图目录。涉及敏感材料时，向外部 AI 服务提供的内容取决于你在该服务中的操作。
- 桌面界面使用 Qt for Python 和 [Lucide 图标](程序/Lucide-LICENSE.txt)。涉及的第三方软件及模型分别适用各自的许可。应用与所列第三方产品没有官方隶属关系。

## 授权与构建

原创源码与文档按 [MIT](LICENSE) 授权。包含 PyMuPDF 的完整应用按 [AGPL-3.0](packaging/AGPL-3.0.txt) 分发。第三方依赖保留各自的授权，详见[第三方声明](THIRD-PARTY.md)和[安装包构建说明](packaging/README.md)。
