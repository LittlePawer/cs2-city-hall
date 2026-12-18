# Windows 开发预览

**已有 EXE 内测安装包的玩家**请直接看[安装包使用指南](../windows/player-guide.txt)。下文仅适用于源码。

双击 Start City Hall.cmd，选择 1 可以先体验市政厅。以下步骤仅用于把市长接入游戏。整合版已通过离线检查，尚未完成从全新环境安装到实机运行的验收。请留一份独立备份。

## 准备

- Windows 电脑和本人合法安装的《城市：天际线 II》。当前构建方式以 Steam 版为基础。
- PowerShell 7、Git、Python 3.12（含 SQLite FTS5）、.NET 10 SDK、Node.js 和 npm、dotnet-ilrepack。构建会从 GitHub、NuGet 与 npm 获取依赖。
- 本机的 OpenAI 兼容模型服务。使用 127.0.0.1 的独立端口，提供 GET /v1/models、POST /v1/chat/completions，支持中文、多轮工具调用、SSE 流式输出、非流式 JSON 和足够长的上下文。建议从 65,536 tokens 的上下文开始。默认适配无认证的本机服务。不要将无认证端口暴露到局域网或公网。

首版只接管名称完全等于 **AIRI-Council** 的测试城。它通过名称识别城市，不能区分两份同名存档。请避免任何其他存档使用这个名字。关闭旧的自动市长和旧版模组，退出游戏后再安装。不要把实验城覆盖到正式城市。

## 本地构建

在仓库根目录打开 PowerShell 7。请按实际安装位置调整游戏路径。使用没有已有全局工具冲突的开发环境。如果已经安装匹配版本的 ILRepack，可以跳过第一条命令。

```powershell
dotnet tool install --global dotnet-ilrepack --version 2.0.48
python -X utf8 prepare.py
.\build.ps1 -Managed 'D:\SteamLibrary\steamapps\common\Cities Skylines II\Cities2_Data\Managed'
```

已有完整的 AIRI Mayor Git 仓库时，可以把第二条命令换成 `python -X utf8 prepare.py --source 'D:\code\airimayor'`。准备程序只读取指定提交。它不会采用该目录里的个人改动。如果已有 .build/airi，请先将该临时目录移到其他位置再重新准备。构建不会启动游戏或自动部署。最后显示本次生成的 Mods\airimayor 文件夹。

1. 备份存档和已有的 airimayor 模组目录。已有版本先移到游戏 Mods 目录之外，禁用订阅的同名版本。
2. 把本次生成的整个 airimayor 文件夹复制到 `%USERPROFILE%\AppData\LocalLow\Colossal Order\Cities Skylines II\Mods\` 下。避免双层 airimayor 目录。保留仓库，它也包含运行中的市政厅。
3. 启动游戏并确认模组加载。查看 AIRI 的建设、财政、游戏时间和发展点权限，根据实验需要选择。当前整合模式限制市长使用拆除、手动保存、诊断和面板工具。游戏自身的自动存档仍然可能发生。
4. 另建一座 **AIRI-Council**，确认城市名和存档名，手动保存测试基线。首次实验建议关闭教程。整合模式会在规划时暂停时间，可能确认已获得的里程碑弹窗，并在首个经验门槛后跳过仍然活跃的开场教程。

## 运行和停止

先启动本地模型服务。双击 Start City Hall.cmd，按 2 检查服务，再按 3，按提示填写模型名、端口和测试城名称。检查只确认模型列表可用，不能保证模型能正确使用工具。保持启动窗口打开，访问 [本机市政厅](http://127.0.0.1:18739/)。页面会等待市长获得基线和首次请求推进游戏时间，打开网页不会直接触发建设。

也可在命令行启动，将 MODEL_ID 和端口替换成你自己的值。

```powershell
python -X utf8 cityhall.py check --model MODEL_ID --port 8000
python -X utf8 cityhall.py play --model MODEL_ID --port 8000 --city AIRI-Council
```

只有推理服务和聊天模板同时支持 xhigh、chat_template_kwargs 和 thinking_token_budget 时，才在 play 后追加 `--qwen-tuning`。十局会发出十个模型请求，格式无效时单局最多再试一次。不要将本地端口指向收费中转服务，模型请求可能产生大量费用。

**停止**时在启动窗口按 Ctrl+C，或从菜单选择 4，或执行 `python -X utf8 cityhall.py stop`。也可以使用游戏内的停止按钮。关网页不会停止市长。启动程序意外退出时，模组检查最近 40 秒的活动标记，过期后停止接管。已执行的建设不会回滚。请核实市长已停止，再手动恢复游戏时间或切换城市。

## 数据与排查

- 市政厅仅在本机 18739 端口提供页面。只在受信任的电脑上使用。本机页面可读会议记录和切换风格，不能替代面向公网的认证。
- 攻略经验和运行日志位于 `%LOCALAPPDATA%\CS2-CityHall`。游戏内 AIRI 自己的会话、设置和存档另由游戏管理。使用云同步、共享文件夹或模型网关时请自行确认数据去向。
- 首次会议没有出现时，先确认城市名、AIRI 版本、工具权限，以及市长有没有读取城市并提出定时推进。旧版 AIRI 没有本项目的会议接口。
- 还原时停止市长、退出游戏，将本次安装的 airimayor 文件夹移出 Mods，再恢复备份。禁止在游戏运行中替换 DLL。
