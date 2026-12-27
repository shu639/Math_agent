Unicode true
Target amd64-unicode
ManifestDPIAware true
ManifestSupportedOS all
RequestExecutionLevel user
SetCompressor /SOLID zlib

!include "MUI2.nsh"
!include "WinVer.nsh"
!define PRODUCT "MathModelAgent-Paper"
!define UNINSTALL "Software\Microsoft\Windows\CurrentVersion\Uninstall\MathModelAgent-Paper"
!define MUI_ICON "app.ico"
!define MUI_UNICON "app.ico"

Name "${PRODUCT}"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA\MathModelAgent-Paper"
InstallDirRegKey HKCU "${UNINSTALL}" "InstallLocation"
ShowInstDetails nevershow

!define MUI_WELCOMEPAGE_TITLE "安装 MathModelAgent-Paper"
!define MUI_WELCOMEPAGE_TEXT "数学建模智能体将在这台电脑上运行。安装后，双击桌面图标即可用默认浏览器打开。$\r$\n$\r$\n无需管理员权限。请预留 2 GB 空间。使用 AI 功能需要联网并配置自己的 API Key。$\r$\n$\r$\n建模代码在本机执行，请仅运行可信内容。"
!insertmacro MUI_PAGE_WELCOME
!define MUI_DIRECTORYPAGE_TEXT_TOP "点击“浏览”选择安装位置，也可以直接输入路径，例如 D:\MathModelAgent-Paper。请选择有写入权限的专用文件夹。程序和本机数据将保存在这里。"
!define MUI_PAGE_CUSTOMFUNCTION_LEAVE CheckInstallDir
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION "LaunchApp"
!define MUI_FINISHPAGE_RUN_TEXT "启动 MathModelAgent-Paper"
!insertmacro MUI_PAGE_FINISH
!define MUI_UNCONFIRMPAGE_TEXT_TOP "将移除应用和快捷方式。此电脑上的 API Key、对话、配置和知识库将保留在 $INSTDIR\backend。"
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"

!macro CheckRunning
  System::Call 'kernel32::OpenEventW(i 0x100000, i 0, w "Local\MathModelAgent-Paper.Desktop") p.r0'
  ${If} $0 != 0
    System::Call 'kernel32::CloseHandle(p r0)'
    MessageBox MB_OK|MB_ICONEXCLAMATION "请先在 MathModelAgent-Paper 窗口中点击“停止并退出”，再重试。" /SD IDOK
    Abort
  ${EndIf}
!macroend

Function .onInit
  ${IfNot} ${AtLeastWin10}
    MessageBox MB_OK|MB_ICONSTOP "需要 Windows 10 或 11（64 位）。" /SD IDOK
    Abort
  ${EndIf}
FunctionEnd

Function CheckInstallDir
  ; 依赖包内有很长的文件名，为 Windows 的路径长度限制留出空间。
  StrLen $0 "$INSTDIR"
  ${If} $0 > 90
    MessageBox MB_OK|MB_ICONEXCLAMATION "路径过长，请选择不超过 90 个字符的安装目录。" /SD IDOK
    Abort
  ${EndIf}

  ReadRegStr $0 HKCU "${UNINSTALL}" "InstallLocation"
  ${If} $0 != ""
  ${AndIf} ${FileExists} "$0\Uninstall.exe"
  ${AndIf} ${FileExists} "$0\desktop.py"
    ${If} $0 != $INSTDIR
      MessageBox MB_OK|MB_ICONEXCLAMATION "已安装在 $0。请在原目录升级。如需更换位置，请先备份数据并卸载旧版。" /SD IDOK
      Abort
    ${EndIf}
  ${Else}
    ; 卸载会递归清理运行环境。全新安装只接受空目录或卸载后留下的数据目录。
    FindFirst $0 $1 "$INSTDIR\*.*"
    ${While} $1 != ""
      ${If} $1 != "."
      ${AndIf} $1 != ".."
        ${If} $1 != "backend"
        ${OrIfNot} ${FileExists} "$INSTDIR\backend\knowledge_base\*.*"
        ${OrIf} ${FileExists} "$INSTDIR\backend\app"
        ${OrIf} ${FileExists} "$INSTDIR\backend\sandbox_wrapper.py"
        ${OrIf} ${FileExists} "$INSTDIR\backend\.env.example"
          FindClose $0
          MessageBox MB_OK|MB_ICONEXCLAMATION "该目录已有其他文件，请选择一个空文件夹或新建 MathModelAgent-Paper 文件夹。" /SD IDOK
          Abort
        ${EndIf}
      ${EndIf}
      FindNext $0 $1
    ${EndWhile}
    FindClose $0
  ${EndIf}

  ClearErrors
  CreateDirectory "$INSTDIR"
  GetTempFileName $0 "$INSTDIR"
  ${If} ${Errors}
    MessageBox MB_OK|MB_ICONEXCLAMATION "无法写入该目录，请选择其他安装位置。" /SD IDOK
    Abort
  ${EndIf}
  Delete "$0"
FunctionEnd

Function LaunchApp
  ExecShell "open" "$DESKTOP\MathModelAgent-Paper.lnk"
FunctionEnd

Section "安装"
  !insertmacro CheckRunning
  IfSilent 0 +2
  Call CheckInstallDir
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
  CreateShortcut "$DESKTOP\MathModelAgent-Paper.lnk" "$INSTDIR\python\pythonw.exe" '-I -X utf8 "$INSTDIR\desktop.py"' "$INSTDIR\app.ico"
  CreateShortcut "$SMPROGRAMS\MathModelAgent-Paper.lnk" "$INSTDIR\python\pythonw.exe" '-I -X utf8 "$INSTDIR\desktop.py"' "$INSTDIR\app.ico"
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
  ReadRegStr $0 HKCU "${UNINSTALL}" "InstallLocation"
  ${If} $0 != $INSTDIR
  ${OrIfNot} ${FileExists} "$INSTDIR\desktop.py"
    MessageBox MB_OK|MB_ICONSTOP "安装位置与记录不符，请从 Windows 设置中卸载 MathModelAgent-Paper。" /SD IDOK
    Abort
  ${EndIf}
  Delete "$DESKTOP\MathModelAgent-Paper.lnk"
  Delete "$SMPROGRAMS\MathModelAgent-Paper.lnk"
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
