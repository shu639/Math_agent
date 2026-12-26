# MathModelAgent 桌面安装版

适用于 Windows 10 / 11 x64。安装包包含 Python、模型工具依赖、网页和初始知识库。请预留 2 GB 空间。安装和使用均无需管理员权限。

## 安装与使用

1. 从可信来源获取 `MathModelAgent-Setup-0.1.1-x64.exe`。当前安装包没有代码签名。请先核对来源与 SHA-256，勿关闭安全防护。
2. 点击「下一步」，保留默认目录 `%LOCALAPPDATA%\MathModelAgent`，或点击「浏览」选择安装位置，例如 `D:\MathModelAgent`。首次安装请选择可写的空文件夹或新目录。点击「安装」，完成后可直接启动，也可以双击桌面上的 **MathModelAgent**。
3. 等待本机服务就绪。默认浏览器将打开首页，启动窗口会最小化。再次双击快捷方式，可重新打开同一个服务。
4. 如果浏览器未自动打开，请从任务栏打开 MathModelAgent 窗口，点击「打开浏览器」，或手动输入窗口里显示的地址。
5. 保存任务后，在启动窗口点击「停止并退出」。关闭浏览器标签页不会停止服务。

安装版仅监听 `127.0.0.1`。默认端口是 8002，若被占用则自动分配其他端口。端口变化时，浏览器可能需要重新登录。启动错误可在安装目录的 `desktop.log` 中查看。

**本地使用范围**　学习、练习和浏览内置知识库无需模型密钥。AI 答疑、方案生成和在线检索需要联网。请在网页中配置自己的 API Key。相关请求会向所选服务商发送提示词和所用材料。默认使用本机子进程运行建模代码，请仅运行可信内容。

## 升级与卸载

升级前先停止服务并备份安装目录下的 `backend\.env`、`backend\data` 和 `backend\knowledge_base`。升级时会自动选中原目录，覆盖安装不会替换已有的同名知识库文件。

如需换盘，请先备份并卸载旧版，再运行新版安装程序选择新目录。旧数据不会自动迁移。如需继续使用，请在安装完成时取消勾选「启动 MathModelAgent」，将备份恢复至新目录下的对应位置后再启动。

可在 Windows「设置 → 应用」中卸载。卸载会移除程序和快捷方式，**本机配置、API Key、对话、附件与知识库会保留**。如需彻底清理，确认不再需要备份后，再自行删除安装目录。

## 从源码生成安装包

在干净的 Git 检出目录构建。构建机需要 Python 3.11+、uv、Node 22+、pnpm 10.6.3 和带 amd64 Unicode 支持的 NSIS 3.11。确保 `makensis` 可用。Windows PowerShell 下从仓库根目录执行以下命令，每步成功后再继续。

```powershell
$env:VITE_API_BASE_URL = "/api"
$env:VITE_WS_URL = ""
pnpm --dir frontend install --frozen-lockfile
pnpm --dir frontend build
python packaging/windows/build_installer.py
Get-FileHash dist-portable/MathModelAgent-Setup-0.1.1-x64.exe -Algorithm SHA256
```

构建结果和对应的 `.sha256` 存放在 `dist-portable/`。安装包版本由 `build_installer.py` 中的 `VERSION` 指定。构建脚本从 `backend/pyproject.toml` 读取依赖，使用 uv 获取 Windows x64 版 CPython 3.12 和二进制依赖。只复制 Git 跟踪的应用代码与知识库文件。请勿将个人资料加入版本控制。对外分发前请核对项目、第三方依赖及 VC++ 运行库的再分发许可。

安装版复用 [便携启动器](../portable/launcher.py) 的首次配置及原有 `FRONTEND_DIST_DIR` 单端口托管逻辑。原便携 ZIP 的构建和使用方式保持不变。

## 回归检查

安装开发依赖后，从仓库根目录运行 `python -m pytest -q packaging/windows/test_local_app.py`，检查页面路由、API、WebSocket 和跨站请求拦截。

在没有个人数据的 Windows 测试账户下，全新安装后取消勾选「启动」，然后从仓库根目录执行下方命令。测试会占用默认端口，检查备用端口、首页、知识库、二次启动及关闭流程。它拦截默认浏览器调用以免弹出网页。之后再双击快捷方式，确认实际默认浏览器能正常打开。

```powershell
$app = Get-ItemPropertyValue 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\MathModelAgent' InstallLocation
& "$app\python\python.exe" -I -X utf8 packaging/windows/smoke_test.py
```

## 在 GitHub 发布

仓库维护者可以在 Actions 中手动运行 **Windows Desktop Installer**。工作流会构建完整安装包，在 Windows 执行静默安装和启动测试，并将通过验证的安装包与校验文件上传到 `desktop-v<版本号>` 草稿。已有同版本草稿中的同名附件会被替换。已发布的版本不会被覆盖。

请在 Releases 核对版本、说明和附件后手动发布。此流程不改变原作者的便携版 ZIP 工作流。合并代码不会自动复制其他仓库的 Release。
