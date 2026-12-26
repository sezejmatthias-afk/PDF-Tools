# PDF工具 4.1.0 发行说明与第三方许可

本仓库中项目贡献者原创的代码与配套文档按 [MIT](LICENSE) 许可。包含 PyMuPDF 的完整应用以 [GNU AGPL v3](packaging/AGPL-3.0.txt) 分发。其他组件和素材仍受各自许可约束。软件按原样提供，不附带任何担保。

[本版本对应源码、构建脚本和依赖版本](https://github.com/sezejmatthias-afk/PDF-Tools/tree/v4.1.0) 与安装包同时公开。原始依赖版本见 [versions.txt](packaging/versions.txt)。安装目录内的 `runtime/Lib/site-packages` 保留分发包自带的版权、许可证和元数据。Qt 动态库可替换为兼容版本，允许为调试对这些库的修改而进行逆向工程。

## 主要组件与上游源码

- [CPython 3.12.10](https://www.python.org/ftp/python/3.12.10/Python-3.12.10.tar.xz) 使用 PSF 许可，完整声明在 `runtime/LICENSE.txt`。
- [PyMuPDF](https://github.com/pymupdf/PyMuPDF/releases/tag/1.28.2) 和 [MuPDF](https://mupdf.com/releases/) 来自 Artifex。本版本按 [AGPL-3.0](packaging/AGPL-3.0.txt) 分发。另见 [Artifex 许可说明](https://artifex.com/licensing)。
- [Qt 6.12.1 及 Qt for Python 源码](https://download.qt.io/archive/qt/6.12/6.12.1/submodules/) 含 PySide6、Shiboken6、Qt WebEngine、Qt WebChannel 和多媒体等。使用动态链接的开源组件，参见 [LGPL v3](packaging/LGPL-3.0.txt)、[GPL v3](packaging/GPL-3.0.txt) 和 [Qt WebEngine 的第三方组件声明](https://doc.qt.io/qt-6/qtwebengine-licensing.html)。
- [FFmpeg 源码](https://ffmpeg.org/releases/)、[imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg)、[PyAV](https://github.com/PyAV-Org/PyAV) 和各自的编解码库用于处理媒体。相关条款包括 [LGPL v2.1](packaging/LGPL-2.1.txt)、[GPL v2](packaging/GPL-2.0.txt) 和 GPL v3，以各构建的声明为准。
- [Pillow](https://github.com/python-pillow/Pillow)、[pillow-heif](https://github.com/bigcat88/pillow_heif)、[libheif](https://github.com/strukturag/libheif)、[OpenCV](https://github.com/opencv/opencv)、[NumPy](https://github.com/numpy/numpy)、[RapidOCR](https://github.com/RapidAI/RapidOCR)、[ONNX Runtime](https://github.com/microsoft/onnxruntime) 和 [faster-whisper](https://github.com/SYSTRAN/faster-whisper) 提供图像和识别功能。安装包不附带机器学习模型。
- [Lucide 图标声明](程序/Lucide-LICENSE.txt) 和 [NSIS 安装器声明](packaging/NSIS-COPYING.txt) 随软件提供。PDF24 Creator、Umi-OCR、Microsoft Office、WPS、Ghostscript 和 7-Zip 等外部程序由使用者自行安装。

完整版本的再分发请保留相关许可、声明及相应源码。用户生成的文件和另行安装的组件不在上述项目授权范围内。
