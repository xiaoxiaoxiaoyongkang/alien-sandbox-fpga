# 输入录制、回放与视觉复核

控制器自动在controller_logs/写JSONL，tx/rx事件含hex字节、主机相对毫秒ms、连接代次generation；USB通知、开关连接和会话汇总同表记录。退出时有界等待最后停止字节的回显。
GUI“回放录制”需显式选择日志并确认；确认FPGA处于与录制相同的初态。Esc或“停止回放”中止，不自动恢复旧按键。

导出RTL字节时间表，不连接任何设备：
```
AlienSandboxController.exe --trace recording.jsonl --export-rtl replay.hex --max-ms 2000
```
source包可用 python tools/controller.py 运行相同参数。每条56位HEX为48位25.2MHz周期时间戳+8位字节，末尾全F。
source包可直接运行 python tools/replay_core.py recording.jsonl --max-ms 2000 --vcd，生成独立回放台、波形与最终角色状态；主机超时可通过--timeout调整。正式回归仍使用tests/tb_input_replay.sv的短两字节Enter/P流，运行真实as_core。自定义台根据片段长度设置独立看门狗，不改发布回归。
记录的是主机写入时刻，不能恢复USB实际到达抖动或扫描初相位；长记录仿真会慢，先裁剪短片段。回放也不能复现USB硬件枚举消失本身。

30分钟会话审计：python tools/summarize_session.py recording.jsonl --report acceptance_uart.json
审计逐代次比较所有TX/RX字节，不仅看累计计数，并拒绝短时、断线、字节缺口或模拟会话。此结论只覆盖主机传输。

以下视觉复核命令需要source包。视觉分组golden在tests/golden_groups.json，基准指向随包RTL截图。UI逐点零容差；场景美术可用tools/compare_visuals.py的MAE/SSIM作辅助评估。它不会覆盖或放宽tools/reference_native.py的全帧零容差门禁。更换美术必须审阅分组差异并显式更新golden，不自动接受失败结果。

分组命令示例：python tools/visual_review.py ui/failed new_failed.png --golden-root 解压的同版source目录 --report ui_review.json；scene/play用于美术结构指标。
