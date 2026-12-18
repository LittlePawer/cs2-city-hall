# 开发预览发布清单

本项目只维护一个发布版本。每个版本对应同一组上游版本、增强版 AIRI 补丁、游戏端界面、市政厅、启动程序和本地攻略。不要把未匹配的游戏端和市政厅拼装到一起。

## 已验证

- 固定上游提交可以从现有本地 Git 仓库展开。整合补丁可应用，Windows C#、游戏 UI 和依赖合并构建已完成。
- 模型接口测试、模拟市长与十局往返、离线复盘测试通过。
- 演示页面在宽度 360、1015 和 1320 下验证。演示不发出网络请求。

- Windows x64 私测安装包在临时目录完成升级、失败回滚、卸载还原和全新安装。内置 Python 测试与模拟会议通过。尚未在玩家的真实游戏目录中切换模组，也未实测 Windows 应用列表登记。

## 公开发布前

- [ ] 确认仓库所有者、名称、贡献者署名和新增代码许可。复核 NOTICE、依赖许可、原生资源和模组分发规则。逐个检查发布文件和提交历史。
- [ ] 在干净环境通过公开上游获取、还原依赖和构建。复核编译和合并警告，核对游戏版本。模组 ID 和 AIRI Mayor 相同，不允许并存。
- [ ] 独立存档验收。分别验证普通城市不接管、实验城启停、工具调用、实测回执、十局发言、升级、反例撤销、模型掉线及停止后的手动恢复。
- [ ] 确认本地启动列表和版本兼容表，先邀请少量测试者。源码包不包含游戏文件、存档或预编译模组。二进制发布前另做许可审查。
- [ ] 如果维护者选择赞助，先开通可收款账户并核实收款人。参照 [GitHub 赞助按钮](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/displaying-a-sponsor-button-in-your-repository) 设置 .github/FUNDING.yml。所有游戏功能都应免费。

维护者可用 `git archive --format=zip --prefix=cs2-city-hall/ -o ../cs2-city-hall-source.zip HEAD` 生成仅包含受控文件的源码包。
