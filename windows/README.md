# Windows x64 私测安装包

玩家请看 [开始使用](player-guide.txt)。本目录是构建源码，未发布任何发行版。

## 构建

使用 Windows x64、.NET Framework 4.8、Python 3.12 和[已完成合并的模组目录](../docs/play.md)。不要直接打包游戏实际运行的 Mods 目录。应用图像由本仓库的离线场景生成，已包含资源文件。若要更新图标和场景，预先安装 Playwright、Chromium，运行 `node windows/art.cjs`。

在项目根目录运行下列命令，将 STAGE 换成本次生成的 stage 目录名。

```powershell
python -X utf8 windows/package.py .build/STAGE/Mods/airimayor
Get-FileHash dist/*.exe -Algorithm SHA256
```

首次构建从 [Python 软件基金会](https://www.python.org/downloads/release/python-31411/) 下载 Windows x64 嵌入版 3.14.11，校验固定的 SHA-256。编译器使用 Windows .NET Framework 的 csc。安装包及校验文件位于 dist，默认不进入 Git。当前版本没有购买或使用代码签名证书。

## 隔离验收

以下命令适用于 PowerShell 7。

```powershell
$exe = (Get-Item dist/CS2-City-Hall-0.1.0-preview.3-win-x64.exe).FullName
$test = Start-Process -FilePath $exe -ArgumentList '--verify' -WindowStyle Hidden -Wait -PassThru -RedirectStandardOutput "$PWD/.build/verify-ui.log"
Get-Content .build/verify-ui.log
$test.ExitCode
```

验收模式只在新建的临时目录下操作模拟游戏目录、应用和快捷方式，不写系统卸载登记。验证安装中断后回滚、已有版本备份还原、全新安装、保留未知文件、启动器布局和包内 Python 测试。正常安装只面向当前用户，在开始菜单和 Windows 已安装的应用中登记。卸载不会清空玩家个人数据。

云端测试使用回环模拟服务和当次随机生成的测试值，不读取真实凭据。正式运行时密钥仅由 WinForms 通过匿名标准输入管道交给子进程。云端模型与本地连接互斥。模型列表和可选思考强度来自[官方端点](https://api-docs.deepseek.com/zh-cn/api/list-models)。市长和十局分别选择关闭、低、高或最高，十局还可以跟随市长。实际启动前再次验证模型支持的档位。按每次启动设定的请求次数限制并发总调用，不含模型列表检测。停止后不再提交新请求。

使用[思考模式](https://api-docs.deepseek.com/zh-cn/guides/thinking_mode)时，市长多轮工具调用的接续字段按工具调用 ID 或文本摘要匹配，仅在本次会话的内存中保留，最多 512 条、16 MiB。游戏、网页和设置只接收公开内容或档位。十局在单次请求内独立生成提案。

发布前需要玩家在真实游戏内确认实验城启停、模组权限、暂停恢复、模型路由、至少一次完整会议及卸载还原。请保留 [发布检查清单](../docs/release.md)。
