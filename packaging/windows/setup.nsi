Unicode true
Target amd64-unicode
ManifestDPIAware true
ManifestSupportedOS all
RequestExecutionLevel user
SetCompressor /SOLID zlib

!include "MUI2.nsh"
!include "WinVer.nsh"
!define PRODUCT "MathModelAgent"
!define DIR "$LOCALAPPDATA\MathModelAgent"
!define UNINSTALL "Software\Microsoft\Windows\CurrentVersion\Uninstall\MathModelAgent"
!define MUI_ICON "app.ico"
!define MUI_UNICON "app.ico"

Name "${PRODUCT}"
OutFile "${OUTPUT}"
InstallDir "${DIR}"
ShowInstDetails nevershow

!define MUI_WELCOMEPAGE_TITLE "安装 MathModelAgent"
!define MUI_WELCOMEPAGE_TEXT "数学建模智能体将在这台电脑上运行。安装后，双击桌面图标即可用默认浏览器打开。$\r$\n$\r$\n无需管理员权限。请预留 2 GB 空间。使用 AI 功能需要联网并配置自己的 API Key。$\r$\n$\r$\n建模代码在本机执行，请仅运行可信内容。"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION "LaunchApp"
!define MUI_FINISHPAGE_RUN_TEXT "启动 MathModelAgent"
!insertmacro MUI_PAGE_FINISH
!define MUI_UNCONFIRMPAGE_TEXT_TOP "将移除应用和快捷方式。此电脑上的 API Key、对话、配置和知识库将保留在 $LOCALAPPDATA\MathModelAgent\backend。"
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"

!macro CheckRunning
  System::Call 'kernel32::OpenEventW(i 0x100000, i 0, w "Local\MathModelAgent.Desktop") p.r0'
  ${If} $0 != 0
    System::Call 'kernel32::CloseHandle(p r0)'
    MessageBox MB_OK|MB_ICONEXCLAMATION "请先在 MathModelAgent 窗口中点击“停止并退出”，再重试。" /SD IDOK
    Abort
  ${EndIf}
!macroend

Function .onInit
  ${IfNot} ${AtLeastWin10}
    MessageBox MB_OK|MB_ICONSTOP "需要 Windows 10 或 11（64 位）。" /SD IDOK
    Abort
  ${EndIf}
FunctionEnd

Function LaunchApp
  ExecShell "open" "$DESKTOP\MathModelAgent.lnk"
FunctionEnd

Section "安装"
  !insertmacro CheckRunning
  StrCpy $INSTDIR "${DIR}"
  SetOutPath "$INSTDIR"
  DetailPrint "正在安装本地运行环境，请稍候…"
  File "${STAGE}/desktop.py"
  File "${STAGE}/local_app.py"
  File "${STAGE}/launcher.py"
  File "${STAGE}/app.ico"
  File /r "${STAGE}/python"
  File /r "${STAGE}/web"
  SetOutPath "$INSTDIR\backend"
  File "${STAGE}/backend/.env.example"
  File "${STAGE}/backend/sandbox_wrapper.py"
  File /r "${STAGE}/backend/app"
  ; 保留本机导入的知识和用户对方法卡的修改，绝不打包或覆盖 .env、data。
  SetOverwrite off
  File /r "${STAGE}/backend/knowledge_base"
  SetOverwrite on

  SetOutPath "$INSTDIR"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$DESKTOP\MathModelAgent.lnk" "$INSTDIR\python\pythonw.exe" '-I -X utf8 "$INSTDIR\desktop.py"' "$INSTDIR\app.ico"
  CreateShortcut "$SMPROGRAMS\MathModelAgent.lnk" "$INSTDIR\python\pythonw.exe" '-I -X utf8 "$INSTDIR\desktop.py"' "$INSTDIR\app.ico"
  WriteRegStr HKCU "${UNINSTALL}" "DisplayName" "${PRODUCT}"
  WriteRegStr HKCU "${UNINSTALL}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNINSTALL}" "DisplayIcon" "$INSTDIR\app.ico"
  WriteRegStr HKCU "${UNINSTALL}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTALL}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${UNINSTALL}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINSTALL}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  !insertmacro CheckRunning
  StrCpy $INSTDIR "${DIR}"
  Delete "$DESKTOP\MathModelAgent.lnk"
  Delete "$SMPROGRAMS\MathModelAgent.lnk"
  DeleteRegKey HKCU "${UNINSTALL}"
  RMDir /r "$INSTDIR\python"
  RMDir /r "$INSTDIR\web"
  RMDir /r "$INSTDIR\backend\app"
  RMDir /r "$INSTDIR\__pycache__"
  Delete "$INSTDIR\backend\.env.example"
  Delete "$INSTDIR\backend\sandbox_wrapper.py"
  Delete "$INSTDIR\desktop.py"
  Delete "$INSTDIR\local_app.py"
  Delete "$INSTDIR\launcher.py"
  Delete "$INSTDIR\desktop.log"
  Delete "$INSTDIR\app.ico"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
