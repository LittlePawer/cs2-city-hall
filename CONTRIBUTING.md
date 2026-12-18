# 改进市政厅

先运行一次演示，选择一个能观察的结果。比如「垃圾警报下降，清运覆盖率没变」比「环卫局变聪明」更好验证。中英文问题和 PR 都欢迎。

| 想改什么 | 去哪里找 |
| --- | --- |
| 市长如何接管、暂停和停止 | mod/src/Mod/Host/AgentUISystem.Pgx.cs |
| 游戏读数、工具权限、聊天 UI 和建设校验 | mod/src/Mod/Host/PgxLibrary.cs 和 mod/airi.patch |
| 市长和各部门如何交换提案 | cityhall.py、hall/meeting.py、hall/council.py |
| Windows 启动器、密钥输入和模型连接 | windows/Window.cs、windows/player.py、deepseek.py |
| 模拟会议、模型路由和费用上限测试 | tests/test_hall.py、tests/test_cloud.py |
| 职责、项目归属、经济和发展目标 | hall/departments.py、hall/projects.py、hall/strategy.py、hall/roadmap.py |
| 攻略、复盘和反例 | handbook/skills、handbook/practice.py、handbook/learning.py |
| 像素场景、会议对话和页面 | hall/scene.js、hall/minutes.js、hall/app.js、hall/style.css |

仓库固定上游提交。只改项目中对应的源文件。修改上游原有文件时，把改动写入 mod/airi.patch，保留来源、上下文和修改说明。不要提交 .build 下展开的上游仓库。新增代码放在 mod/src 并检查不会与上游同名文件冲突。

## 本地校验

在项目根目录用 Python 3.12 执行。测试用本机临时端口和临时数据库，不连接真实推理服务。

```sh
python -X utf8 cityhall.py demo
python -X utf8 -m unittest discover -s tests -v
python -X utf8 handbook/test_practice.py
python -X utf8 handbook/test_learning.py
```

可选浏览器测试需要 Node.js、Playwright 和 Chromium。使用已安装的浏览器时可设置 BROWSER_PATH，执行 `node tests/ui.cjs`。更新示意图时将 SNAPSHOT 指向 docs/city-hall.png，使用演示数据。游戏端改动还需参考 [构建说明](docs/play.md)，在独立实验城记录验收。

## 提交前

- 说明改动、复现输入、预期读数、实测结果和仍未覆盖的情况。收支实验记录月结余和现金，注明同时进行的其他操作。
- 模型建议只能作为参考数据。施工仍由市长通过游戏工具执行。保留停止、城市范围、权限和原生校验。
- 请勿上传实际存档、令牌、对话全文、个人路径、运行目录、私有服务器地址、游戏文件、模型权重和没有重分发授权的资料。日志只分享已脱敏的相关片段。
- 新增资料请写明原始来源、授权和改动。优先提交独立撰写并可验证的攻略。
