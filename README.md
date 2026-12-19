# CS2 City Hall · AI 市政厅

**一座城，一位 AI 市长，十个会提出不同意见的部门。**

一片住宅区旁边刚铺好了路。财政局想暂缓扩建，发展局看到了住房需求，环卫局提醒垃圾车还进不去。这时候，市长听谁的？等城里过了几个小时，再看看搬进来的人有多少、月结余有没有改善。

CS2 City Hall is an unofficial Cities: Skylines II mod built on [AIRI Mayor](https://github.com/proj-airi/airimayor). The mayor takes actions in the game. Ten advisers review the same city from different angles. Watch the decision, then compare the outcome. The current interface is in Chinese.

**v0.1.0-preview.3** · Windows x64 · 中文界面 · 本地模型或 DeepSeek 云端

[离线演示](#先旁听一场会) · [构建与安装](docs/play.md) · [贡献代码和实验结果](CONTRIBUTING.md) · [♥ 在爱发电赞助市政厅](https://ifdian.net/a/littlepawer)

> 这是开发预览版。模拟会议、模型路由和隔离安装测试已通过，真实游戏和付费 API 的联合运行仍待验证。请用独立的 `AIRI-Council` 测试城，并提前备份存档。

![议事大厅的十个部门正在讨论供电预算。右边查看提案，下方查看市长裁决。](docs/city-hall.png)

## 先旁听一场会

下载本仓库的 ZIP 并解压，直接打开 [demo.html](demo.html)。点击右上角的「回放会议」，再点财政局和能源与水务局，看看为什么维护费下降了，月结余却更差。点「查看复盘数据」核对前后变化。

演示使用历史数字和编排的台词。不连接游戏，不需要账号、模型或 API 密钥。Windows 玩家也可以双击 **Start City Hall.cmd**，按 1 观看。GitHub 的文件页面只会展示源码。

## 让市长接手实验城

[查看 Windows 安装和停用说明](docs/play.md) · [开发与贡献](CONTRIBUTING.md) · [发布清单](docs/release.md)

### 在本机观看直播

当前主分支增加了可选的 Windows 游戏直播。只想看会议时可以跳过安装。旧版安装包需要先更新市政厅程序。

1. 安装 64 位 Python 3.12，双击项目里的 `安装本机直播.cmd`。首次安装会联网下载采集和编码依赖，放在 `%LOCALAPPDATA%\CS2-CityHall\video-env`。
2. 启动市政厅和游戏，保持游戏窗口打开。第一场会议出现后，用新版 Edge 或 Chrome 打开 [本机市政厅](http://127.0.0.1:18739/)。
3. 选择「城市直播」看游戏，或选「分屏模式」同时查看提案。点击「停止观看」、切换到后台或关闭页面即可停止采集。

直播只抓取 `Cities2.exe` 的游戏窗口，包含游戏内界面，不采集桌面和音频。浏览器只从本机获取视频，无需中转服务器或外网账号。一次支持一个播放页面。默认尝试 NVIDIA 硬件编码，初始化失败时尝试 CPU 编码。最小化游戏或锁屏可能中断采集，请恢复游戏后点「重试」。离线演示不启动采集。

Local live video is optional. Install 64-bit Python 3.12, run `安装本机直播.cmd` once, then open the loopback dashboard in Edge or Chrome. The live and split views stream the game window directly to one local browser tab. No video relay or external account is required.

内测安装程序把增强版 AIRI、市政厅和运行环境装在一起。拿到 Windows x64 安装包的玩家可以直接按[玩家指南](windows/player-guide.txt)操作。源码仓库不含二进制安装包。开发者可以按[打包步骤](windows/README.md)自行构建。需要自备游戏。

![Windows 启动器中的 DeepSeek 模式，可分别选择市长和十局的思考强度及本次请求上限。](docs/launcher.png)

没有本地模型的玩家可以在 Windows 启动器选择 **DeepSeek 云端**，粘贴[自己申请的 API Key](https://platform.deepseek.com/api_keys)，点「检测模型」，选择账号下可用的 Flash 或 Pro。检测只读取模型列表。确认启动后，城市读数、相关对话、任务和工具回执会发送到 DeepSeek，市长和十局的调用由玩家[按用量付费](https://api-docs.deepseek.com/zh-cn/quick_start/pricing)。默认每次启动最多发出 100 次推理请求，限制次数不保证费用金额。密钥仅供当次使用。点「停止市长」结束，关网页后仍会继续运行。

启动前可分别设置市长和十局的 [DeepSeek 思考强度](https://api-docs.deepseek.com/zh-cn/guides/thinking_mode)。首次使用默认市长「高」、十局「关闭」。需要同步时，十局选「跟随市长」。强度越高，等待时间和模型费用可能越多。运行中可在市政厅的「DeepSeek 云端」查看当前设置和请求计数。

| 玩家可以看什么 | 由谁负责 |
| --- | --- |
| 预算、需求、就业、交通、居民警报和公共设施 | 十局基于实际采样提出建议，缺失的指标保持未知 |
| 道路、供水供电、划区、财政和多个在办项目 | 增强版 AIRI 市长按游戏权限调用工具，保留原生校验 |
| 为什么选这个项目，哪些意见迟到了 | 会议对话展示公开发言、裁决和已返回的操作结果 |
| 扩建有没有用 | 新一轮读取人口、收支和供给，记录可能的反例，更新阶段目标 |

### 一轮会议如何运作

1. 市长从城里读取数据，查阅七份本地攻略和已有的实测记录。
2. 市长请求推进游戏时间，同一模型并发扮演十个顾问。推理服务能同时运行的数量由服务和硬件决定。顾问没有建设权限。
3. 游戏确认推进后，市长读到新的数据和及时送达的提案。迟到的提案只保留在该轮会议中。
4. 市长给出公开裁决。之后的游戏回执供玩家复核，也供系统修正建议。单轮涨跌不能证明某项政策有效。

会议和发展目标按当前会话计算，本地经验保存在玩家电脑上。启动器也支持本机模型和通过已有 SSH 别名连接玩家自己的推理服务器。网页可切换保守、均衡、进取三种风格。市政厅网页仅供本机访问。源码版命令行入口仍只提供本地模式。

## 参与项目

想给财政局补一个反例、让垃圾车到达不了的街区更好识别、翻译界面，或在另一种本地模型上跑一次对照实验？请看 [贡献指南](CONTRIBUTING.md)。复现时请提供脱敏的数字、版本、采取的动作和预期结果。

## 赞助市政厅

如果你喜欢看十个部门为一笔预算争论，欢迎[在爱发电请市长喝杯咖啡](https://ifdian.net/a/littlepawer)，每月 5 元起。赞助能帮助我们在游戏更新后验证模组兼容性、比较不同模型经营同一座城的表现，也能支持我们把真实失败案例做成回归测试。

市政厅的全部功能免费开放，赞助完全自愿。游戏及玩家自己使用的第三方模型服务需另行准备。提一份脱敏的实验报告、贡献代码或给项目点一颗 Star，也能帮上忙。

**[Sponsor CS2 City Hall on Afdian](https://ifdian.net/a/littlepawer)** from CNY 5 per month. Your support helps us test game updates, compare AI mayors and turn failed experiments into regression tests. All mod features are free. Sponsorship is optional.

## 来源和许可

本项目是社区开发的非官方增强版，与 Paradox Interactive、Colossal Order 及 Project AIRI 没有官方隶属关系。感谢 lulu0119、[AIRI Mayor 贡献者](https://github.com/proj-airi/airimayor)和 [CS2MCP](https://github.com/LancerComet/cities-skylines-2-mcp) 作者 LancerComet。

源码整合基于固定的 [AIRI Mayor 提交](https://github.com/proj-airi/airimayor/tree/a26a4d85fc2a58138816fb23bb7446f76f991a5e)。请参阅仓库的 [Apache-2.0 许可](LICENSE)、[NOTICE](NOTICE) 和 [第三方声明](licenses/)。游戏、第三方素材及其他权利人内容不在此授权范围。模组使用和分发还受 [Paradox 用户协议](https://store.steampowered.com/eula/949230_eula_1) 约束。
