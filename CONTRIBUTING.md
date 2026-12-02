# 贡献说明

欢迎可复现的 bug 报告、RTL 修复、验证案例和板卡适配。先阅读 [README](README.md)、[架构](docs/ARCHITECTURE.md)与[证据范围](docs/evidence/README.md)。

提交问题时请给出版本/commit、A 或 B 地图、BANK、所用工具、按键步骤、预期与实际结果，以及复现次数。区分板卡照片、真实 RTL VGA 输出和材料内存调试图；上传日志前移除设备标识或个人路径。

修改后先执行 `python tools/check_public_source.py` 和 `python tools/check.py --smoke`。物理、渲染、世界存储或调度改动需要相关长测；发布前执行完整 `python tools/check.py`，重新完成 Vivado 资源/时序/DRC 与源代码匹配检查。完整测试与原生实现所需工具见 [REBUILD](docs/REBUILD.md)。

请保留以下约束：

- 游戏、材料、AI、渲染和音效在 FPGA；PC 只负责输入、日志与回放。
- 不通过删守恒/边界断言、放宽像素容差或扩大硬件周期预算掩盖问题。
- 不自动连接串口/JTAG、下载或写 Flash；引脚与电压依据必须明确。
- 独立像素参考不要直接调用 RTL 的计算结果作为“预期值”。
- 改动 RTL/ROM 后，历史 v0.19 哈希不能继续作为新版本通过证明；说明变更并重新生成验证证据。

提交代码表示你有权按本项目 MIT 许可提供该贡献；第三方代码请保留来源与原许可证。无需签署额外 CLA。
