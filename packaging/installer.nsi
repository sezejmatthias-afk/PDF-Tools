Unicode true
RequestExecutionLevel user
SetCompressor /SOLID lzma
SetCompressorDictSize 24
SetDatablockOptimize on
CRCCheck force
ManifestDPIAware true
!include MUI2.nsh
!include x64.nsh
!include LogicLib.nsh
!include "${WORK}\owned.nsh"
!define APPKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\PDFToolsDesktop41"
!define MENU "PDF工具 4.1"
!define EXE "PDF工具.exe"
Name "PDF工具 4.1.0"
OutFile "${OUTPUT}\PDF-Tools-4.1.0-Setup-x64.exe"
InstallDir "$LOCALAPPDATA\Programs\PDF-Tools"
InstallDirRegKey HKCU "${APPKEY}" "InstallLocation"
BrandingText "PDF工具 4.1.0  ·  Windows x64"
VIProductVersion "4.1.0.0"
VIAddVersionKey /LANG=2052 "ProductName" "PDF工具"
VIAddVersionKey /LANG=2052 "FileDescription" "PDF工具 Windows x64 安装程序"
VIAddVersionKey /LANG=2052 "FileVersion" "4.1.0"
VIAddVersionKey /LANG=2052 "LegalCopyright" "PDF-Tools contributors"
!define MUI_ICON "${WORK}\stage1\程序\app.ico"
!define MUI_UNICON "${WORK}\stage1\程序\app.ico"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "安装 PDF工具 4.1.0"
!define MUI_WELCOMEPAGE_TEXT "在一个窗口中整理、编辑和转换办公文件。$\r$\n$\r$\n安装程序自带运行环境，仅为当前用户安装。无须联网或单独安装 Python。$\r$\n$\r$\n文字识别和语音模型可按需另行配置。升级前请先关闭 PDF工具 并等待后台任务完成。"
!insertmacro MUI_PAGE_WELCOME
!define MUI_LICENSEPAGE_TEXT_TOP "请阅读本版的许可和安装说明。"
!define MUI_LICENSEPAGE_TEXT_BOTTOM "点击「下一步」查看完整应用的 GNU AGPL 许可。"
!define MUI_LICENSEPAGE_BUTTON "下一步(&N) >"
!insertmacro MUI_PAGE_LICENSE "${WORK}\NOTICE.txt"
!define MUI_LICENSEPAGE_TEXT_TOP "含 PyMuPDF 的完整应用按 GNU AGPL 第 3 版提供。"
!define MUI_LICENSEPAGE_BUTTON "下一步(&N) >"
!define MUI_LICENSEPAGE_TEXT_BOTTOM "点击「下一步」选择安装目录。"
!insertmacro MUI_PAGE_LICENSE "${WORK}\AGPL-3.0.txt"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\app\${EXE}"
!define MUI_FINISHPAGE_RUN_TEXT "打开 PDF工具"
!define MUI_FINISHPAGE_SHOWREADME
!define MUI_FINISHPAGE_SHOWREADME_TEXT "创建桌面快捷方式"
!define MUI_FINISHPAGE_SHOWREADME_NOTCHECKED
!define MUI_FINISHPAGE_SHOWREADME_FUNCTION desktopShortcut
!define MUI_FINISHPAGE_TEXT "安装完成。也可以从开始菜单打开 PDF工具，按 F1 查看图文教程。"
!insertmacro MUI_PAGE_FINISH
!define MUI_UNCONFIRMPAGE_TEXT_TOP "将移除 PDF工具 的程序文件和安装器创建的入口。用户数据、导入的模型和处理结果会保留。"
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"

!macro BusyCheck
  System::Call 'kernel32::OpenMutexW(i 0x100000,i 0,w "Local\PDFToolsDesktopRuntime41") p.r0'
  ${If} $0 != 0
    System::Call 'kernel32::CloseHandle(p r0)'
    MessageBox MB_OK|MB_ICONEXCLAMATION "请先退出 PDF工具 并等待正在处理的任务结束，再重新运行。" /SD IDOK
    SetErrorLevel 32
    Abort
  ${EndIf}
!macroend

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_OK|MB_ICONSTOP "此版本需要 64 位 Windows。" /SD IDOK
    Abort
  ${EndIf}
  SetRegView 64
  SetShellVarContext current
  !insertmacro BusyCheck
FunctionEnd

Function un.onInit
  SetRegView 64
  SetShellVarContext current
  !insertmacro BusyCheck
  IfFileExists "$INSTDIR\app\PDF-Tools.version" +2 0
  Abort
FunctionEnd

Function desktopShortcut
  IfFileExists "$DESKTOP\${MENU}.lnk" done
  SetOutPath "$INSTDIR\app"
  CreateShortCut "$DESKTOP\${MENU}.lnk" "$INSTDIR\app\${EXE}"
  WriteRegDWORD HKCU "${APPKEY}" "DesktopShortcut" 1
  done:
FunctionEnd

Section "PDF工具" Main
  SetRegView 64
  !insertmacro BusyCheck
  StrLen $1 "$INSTDIR"
  ${If} $1 > 123
    MessageBox MB_ICONSTOP|MB_OK "安装路径过长，请选择更短的路径。" /SD IDOK
    Abort
  ${EndIf}
  ReadRegStr $1 HKCU "${APPKEY}" "InstallLocation"
  ${If} $1 != ""
  ${AndIf} $1 != "$INSTDIR"
    MessageBox MB_ICONSTOP|MB_OK "已有安装，请选择原安装位置或先卸载原版本。" /SD IDOK
    Abort
  ${EndIf}
  IfFileExists "$INSTDIR\.incoming\*.*" conflict
  IfFileExists "$INSTDIR\.previous\*.*" conflict
  IfFileExists "$INSTDIR\app\PDF-Tools.version" valid
  IfFileExists "$INSTDIR\app\*.*" conflict
  IfFileExists "$INSTDIR\Uninstall.exe" conflict
  Goto valid
  conflict:
    MessageBox MB_ICONSTOP|MB_OK "目标目录有同名文件或未完成的安装。请检查后改用空目录。" /SD IDOK
    Abort
  valid:
  ClearErrors
  SetOutPath "$INSTDIR\.incoming"
  File /r "${WORK}\stage1\*.*"
  SetOutPath "$INSTDIR"
  IfErrors failed
  IfFileExists "$INSTDIR\.incoming\PDF-Tools.version" +2 0
  Goto failed
  IfFileExists "$INSTDIR\app\PDF-Tools.version" 0 install
  Rename "$INSTDIR\app" "$INSTDIR\.previous"
  IfErrors failed
  install:
  Rename "$INSTDIR\.incoming" "$INSTDIR\app"
  IfErrors restore
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  IfErrors rollback
  SetOutPath "$INSTDIR\app"
  CreateDirectory "$SMPROGRAMS\${MENU}"
  CreateShortCut "$SMPROGRAMS\${MENU}\PDF工具.lnk" "$INSTDIR\app\${EXE}"
  CreateShortCut "$SMPROGRAMS\${MENU}\图文教程.lnk" "$INSTDIR\app\使用说明.html"
  WriteRegStr HKCU "${APPKEY}" "DisplayName" "PDF工具"
  WriteRegStr HKCU "${APPKEY}" "DisplayVersion" "4.1.0"
  WriteRegStr HKCU "${APPKEY}" "DisplayIcon" "$INSTDIR\app\${EXE}"
  WriteRegStr HKCU "${APPKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${APPKEY}" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
  WriteRegStr HKCU "${APPKEY}" "QuietUninstallString" '$\"$INSTDIR\Uninstall.exe$\" /S'
  WriteRegDWORD HKCU "${APPKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${APPKEY}" "NoRepair" 1
  WriteRegStr HKCU "${APPKEY}" "URLInfoAbout" "https://github.com/sezejmatthias-afk/PDF-Tools"
  IfFileExists "$INSTDIR\.previous\PDF-Tools.version" 0 done
  !insertmacro CleanFiles ".previous"
  Goto done
  rollback:
  Rename "$INSTDIR\app" "$INSTDIR\.incoming"
  restore:
  IfFileExists "$INSTDIR\.previous\PDF-Tools.version" 0 failed
  Rename "$INSTDIR\.previous" "$INSTDIR\app"
  failed:
  !insertmacro CleanFiles ".incoming"
  MessageBox MB_OK|MB_ICONSTOP "安装未完成。请检查磁盘空间、目录权限及文件占用后再试。" /SD IDOK
  SetErrorLevel 1
  Abort
  done:
SectionEnd

Section "Uninstall"
  SetRegView 64
  !insertmacro BusyCheck
  ReadRegStr $1 HKCU "${APPKEY}" "InstallLocation"
  StrCmp "$1" "$INSTDIR" +2 0
  Abort
  Delete "$SMPROGRAMS\${MENU}\PDF工具.lnk"
  Delete "$SMPROGRAMS\${MENU}\图文教程.lnk"
  RMDir "$SMPROGRAMS\${MENU}"
  ReadRegDWORD $0 HKCU "${APPKEY}" "DesktopShortcut"
  ${If} $0 == 1
    Delete "$DESKTOP\${MENU}.lnk"
  ${EndIf}
  !insertmacro CleanFiles "app"
  DeleteRegKey HKCU "${APPKEY}"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
