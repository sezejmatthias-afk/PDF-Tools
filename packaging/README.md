# 构建 Windows x64 安装包

使用源码根目录中的 PowerShell。目标系统为 Windows 10/11 x64。需要 Git、Python 3.12 x64、Windows .NET Framework 4.x 的 C# 编译器和支持 Unicode 的 NSIS 3。构建时使用独立的工作目录，输出目录和工作目录均不纳入版本库。

## 准备依赖

1. 使用没有本地改动的源码版本和全新的虚拟环境。测试版本记录在 [versions.txt](versions.txt)。本项目使用 CPython 3.12.10 Windows x64 的嵌入式运行环境，来源及 SHA-256 见下面的命令。该 ZIP 只用于制作安装包。
2. 安装 [NSIS](https://nsis.sourceforge.io/Download)。本次构建使用 NSIS 3.04 Unicode，编译环境的归档文件 SHA-256 为 `9877df902530f96357d13a7a31ae2b9df67f48b11ffc9a1700a7c961574ec5fa`。在 PowerShell 会话的 PATH 中加入其安装目录。
3. 执行以下命令，任意一步报错时停止。为每次发行新建工作目录。

```powershell
$ErrorActionPreference = 'Stop'
$work = Join-Path $env:TEMP ("PDFTools-build-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $work | Out-Null
$out = (New-Item -ItemType Directory -Path "$work\dist").FullName
$embed = Join-Path $work 'python-3.12.10-embed-amd64.zip'
Invoke-WebRequest 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip' -OutFile $embed
if ((Get-FileHash -LiteralPath $embed).Hash -ne '4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3') { throw 'Embed SHA-256 mismatch' }

py -3.12 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install --only-binary=:all: -r packaging\versions.txt
if ($LASTEXITCODE) { throw 'pip failed' }
& $py -m pip check
if ($LASTEXITCODE) { throw 'dependency check failed' }
& $py -B -X utf8 build.py
if ($LASTEXITCODE) { throw 'UI build failed' }
& $py -I -B -X utf8 packaging\runtime.py "$work\stage1" $embed
if ($LASTEXITCODE) { throw 'runtime build failed' }
& $py -I -B -X utf8 packaging\prepare.py "$work\stage1"
if ($LASTEXITCODE) { throw 'preparation failed' }
makensis.exe /V3 /INPUTCHARSET UTF8 "/DWORK=$work" "/DOUTPUT=$out" "$PWD\packaging\installer.nsi"
if ($LASTEXITCODE) { throw 'NSIS failed' }
Get-FileHash -LiteralPath "$out\PDF-Tools-4.1.0-Setup-x64.exe"
```

## 核对与安装

- `runtime.py` 按各 wheel 的 RECORD 校验文件，排除开发机虚拟环境、缓存、测试数据及模型权重。`prepare.py` 按 Git 文件清单选取程序、教程、Skill 和许可文本，并生成 `manifest.json` 与逐项卸载清单。不要把本机用户目录或模型文件放进暂存区。
- `stage1` 是待安装的程序目录。安装后对应 `安装目录\app`。核对两份文件清单和 SHA-256，确保运行环境可脱离系统 Python 启动。可在已安装的 `app` 目录执行 `.\runtime\python.exe -B -X utf8 smoke_test.py`，使用临时生成的两份 PDF 测试项目入口及合并结果。
- 默认安装到当前用户的 `%LOCALAPPDATA%\Programs\PDF-Tools`。开始菜单中有启动和图文教程入口。更新时先检查运行进程，再在同级新目录解包并切换。用户数据和导入模型位于 `%LOCALAPPDATA%\PDF-Tools`，卸载保留该目录。原有源码版的本地数据不会自动迁移。
- 发行前使用未存放个人资料的隔离环境实测首次安装、覆盖安装、无模型提示、独立启动、处理文件和卸载。检查新版本中变动的依赖、许可和外部组件。发布安装包时同时提供对应版本源码、许可、发行记录和 SHA-256。
