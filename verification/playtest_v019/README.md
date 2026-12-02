# v0.19 额外按键试玩与压力

这不是 PC 游戏实现。`as_play_top.sv` 仅连接原有 `as_game`、`as_world`、`as_material` 与存储，C++ 适配器提供普通复位、按键、逻辑 tick 和只读地图端口。禁止写坐标、资源或内部 RAM。Verilator 为二态编译仿真，不能替代四态 RTL、原生网表和实机证据。

本次环境为 Linux/WSL、Python 3、Verilator 4.038、g++/make。从工程根目录运行：

```text
python3 verification/playtest_v019/build.py
python3 verification/playtest_v019/prepare_fixtures.py
python3 verification/playtest_v019/replay_routes.py
python3 verification/playtest_v019/terminal_controls.py
python3 verification/playtest_v019/pressure.py
python3 verification/playtest_v019/unlocked_pressure.py
python3 verification/playtest_v019/cargo_recovery.py
python3 verification/playtest_v019/ship_return.py
```

发布源码包内 `build/playtest_v019/evidence/route_A_input.jsonl` 与 B 文件是试玩记录；重放逐步比对全部导出状态。两图任务经过真实采矿、水桥、存入、营地与撤离，B 额外经过火焰捷径。已知路线很快，不能据此认定首局真人有 8–12 分钟内容。

Git克隆用`prepare_fixtures.py`从`fixtures/`恢复三条已验证任务记录和A路线输入前缀，先检查SHA，已有不同本地文件时拒绝覆盖。适配器无需Windows HTTP桥，直接运行Linux生成的生产RTL可执行文件。`record_missions.py`可重新生成正常按键任务记录，再由`replay_routes.py`逐步比较。

联合压力分两轮：出生点各10000次，以及按正常任务前缀采矿、存入BANK4并激活营地后各10000次。第二轮先用正常按键成功施放一次岩浆，再随机操作，汇总真实成功写入的工具位图，必须为111111，避免把未解锁工具的拒绝输入当成已测试其行为。两轮原始轨迹分别保留，均未改资源或位置。

Windows 上的 `controller_fault_stress.py` 用 Fake Link 注入读取拒绝、关闭异常、写异常、短写、缺失/异常回显及超时。它使用当前 `build/controller_bin/AlienSandboxController.exe`，不打开串口；正常用户连接与物理 USB 30 分钟测试仍由实机流程执行。

在发布源码包的根目录复跑 Windows 故障压力时，先运行 `python tools/build_controller.py` 生成本地 EXE 与匹配报告，再运行 `python verification/playtest_v019/controller_fault_stress.py --snapshot build/playtest_v019/evidence/host_snapshot.example.json`。示例快照使用相对根路径；新产物写入本地测试目录，不覆盖已打包的原始压力轨迹。

`collect_results.py` 仅在全部额外检查通过、源码哈希一致时生成发布门禁并整理原始记录。物质调试 PNG 是内存可视图；主验证目录内的 VGA PNG 才是渲染器实际输出。

ship_return额外检查照片对应的误操作：正常挖出第一包4C、背去飞船，自然耗氧到40，暂停查看后沿B左侧长梯／短梯回基地存入。全程普通输入，无内部写入，独立报告为supply_route_validation.json；路径也收进说明书。
