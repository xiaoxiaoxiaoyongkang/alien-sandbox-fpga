# Alien Sandbox · 异星沙盒

**在一块 FPGA 上运行的可破坏地形像素沙盒：沙会坍落，水会流动，岩浆能冷却成桥，也能阻挡追来的爬虫。**

[![Verification](https://github.com/xiaoxiaoxiaoyongkang/alien-sandbox-fpga/actions/workflows/verify.yml/badge.svg)](https://github.com/xiaoxiaoxiaoyongkang/alien-sandbox-fpga/actions/workflows/verify.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

目标平台为 **Minisys / Artix-7 XC7A100T-FGG484-1**，使用 **Verilog RTL + Vivado 2023.2**，输出 **640×480 RGB444 VGA**。游戏规则、材料物理、小怪 AI、计时、绘图和蜂鸣器音效都在 FPGA 内执行；电脑只通过 UART 发送按键、记录和回放输入。设计不依赖软核 CPU 或电脑生成游戏帧。

![v0.19 实际 RTL 连续抓帧：BANK4 后两只爬虫](docs/media/scene_b.png)

上图及下方动图来自生产 `as_core` 的 RGB/HS/VS/DE 输出重建，输入只有时钟、复位和普通按键；它们是 **RTL 仿真证据，不是板卡照片**。背景与部分纹理由 ImageGen 生成后离线量化为 ROM，实时地形、碰撞、角色和 UI 由 RTL 计算。

## 项目亮点

### 1. 可以改变路线的多材料物理

- **沙：颗粒沉降、安息坡与失去支撑后的坍落。** 保留局部坡面，不把沙全局找平为液体；测试逐步检查沙量、边界和沉降结果。
- **水：重力、局部压差与有限惯性。** 用离散压力和空位方向传播减少反复横移；平衡后占格稳定，内部保留缓慢色彩动画。
- **岩浆：黏性流动、接触伤害与水冷成石。** 每八次更新活动连续两次，覆盖两种分块相位，冷却石能成为可站立的桥。
- **岩石：支撑传播与脱离支撑后的重力下落。** 少量可挖天然岩格表示背墙锚定；玩家造石和水冷石不会获得永久锚点。
- **火：燃料点燃、蔓延和熄灭。** 既能烧开捷径，也可能封住自己的退路。

材料采用 **交替偏移 2×2 分块元胞自动机**：160×104 格、双缓冲、每格 8 bit；每块固定 14 次邻域读取、33 个周期，移动标记避免同一粒子一步内重复搬运。这是适合 FPGA 的离散玩法模型，不宣称连续流体力学或刚体应力求解。详见[物理与硬件架构](docs/ARCHITECTURE.md)。

### 2. 物理与真实硬件 AI 相互作用

BANK 达到 4 后出现两只 3 HP 红壳爬虫，具有巡逻、近距离追击、地形碰撞和重力。钻头每笔伤害 1，火持续伤害，水减速，岩浆接触击杀，坍塌可以掩埋它们。

岩浆工具能在追击路线上布置热障碍，为采矿或撤离争取时间，同时也会伤害玩家。基地和营地提供安全区；暂停、失败和胜利冻结敌人行为，击杀计入 KILLS 与得分。

![普通按键施放岩浆击杀爬虫：实际 RTL](docs/media/lava_crawler.gif)

### 3. 有明确预算的共享存储调度

`as_turn` 顺序安排 **玩家 → 爬虫 → 材料更新**，共用世界 RAM 端口；AI 暂存后原子提交，避免暂停边界偷伤或重复扣电。玩家碰撞以单像素子步检查，阻止穿过一格薄墙。

| 硬件阶段 | v0.19 周期 / 上限 |
|---|---:|
| 材料偶相 / 奇相更新 | 137,280 / 141,669 |
| 单次材料扫描断言上界 | 141,670 |
| 玩家与 AI 动作预算 | ≤1,600 |
| 整体材料阶段预算 | ≤420,000 |
| 初始化与行缓存填充实测 | 34,241 / 36,000 |

爬虫采用过程式像素精灵，不额外消耗纹理 BRAM。静态地形纹理与液体轮廓不再随机逐帧变化，真实物质移动与视觉闪动分别检查。

### 4. 完整的三次下潜玩法

两张地图共用美术与色板，具有不同的碰撞拓扑、矿脉位置、梯子和通关路线：

1. 采起步矿，背满 4C，回左上 **BASE** 存入和补给。
2. 借助水桥、侧掘、支护或火焰捷径采深矿，在中部 **CAMP** 存满 BANK8。
3. 90 秒撤离警报开始，到右下 **SHIP** 按 E 完成任务。

六工具、负重速度、氧气与电力、救援罐、死亡统计、评级、徽章、分图最佳、跟随角色的生命条与 FPGA 蜂鸣器音序均已实现。最佳成绩仅保留到复位或断电。

![普通造石失去支撑后下落：实际 RTL](docs/media/unsupported_rock.gif)

### 5. 逐像素与原生实现验证

v0.19 冻结版本的离线验收包括：

- **42 个功能组 + 2 个整帧组**；独立软件参考比较 **24 帧、7,372,800 像素，零容差、零排除**。
- 另有 **144 帧、44,236,800 像素**真实整核连续抓帧，用于静置轮廓、岩浆击杀和落石观察；这部分不冒充全部具有独立逐像素参考。
- 两图各 **1,600 次真实世界静置更新**，A/B 水井/B 火闸三条普通按键完整撤离路线。
- **40,000 次游戏与材料联合压力动作**；另有 **400,000 次规则随机动作、864 个任务场景**，两者范围分别标注。
- 原生缓存 **532,480 像素**、两图种子 **33,280 字节**与中文 ROM 初始化检查，以及异目录干净重建后的位流有效载荷一致性检查。
- 控制器 **1,000 个模拟连接代际**故障注入、EXE 独立运行及日志/回放检查；模拟连接不代表物理 USB 长测。

公开摘要、源码哈希和媒体校验在 [docs/evidence](docs/evidence/README.md)。GitHub Actions 执行公开源码检查与 25 组冒烟，完整原生实现仍需本地 Vivado。

## 原生实现结果

Vivado 2023.2，v0.19 冻结 RTL / ROM，器件 `xc7a100tfgg484-1`：

| 项目 | 结果 | 发布限制 |
|---|---:|---:|
| BRAM tile | 91.5 | ≤96 |
| 逻辑 LUT 原语 | 9,996 | ≤16,000 |
| DSP | 0 | 0 |
| Setup slack | +8.905 ns | ≥0 |
| Hold slack | +0.029 ns | ≥0 |
| 严重 DRC | 0 | 0 |

LUT 数字采用检查器的逻辑原语口径；物理 Slice LUT 与打包结果另读 Vivado utilization 报告。实现结果不代表实际温度、电平或输入延迟测量。

## 快速开始

### 运行与操作

先读[六页中文说明书](游戏说明书.pdf)与[下板步骤](START_HERE.md)。手动 JTAG 下载位流；本板按无可用 Flash 处理，每次上电重新下载。Windows 可运行控制器 EXE；源码方式为：

[公开发行页](https://github.com/xiaoxiaoxiaoyongkang/alien-sandbox-fpga/releases)提供包含位流、控制器 EXE、说明书和第三方许可的 board ZIP；Git 仓库保存源码与素材，不提交 EXE、位流或 Vivado 缓存。

```powershell
python -m pip install --require-hashes -r requirements-runtime.lock
python tools/controller.py
```

选择实际 COM 后连接。A/D 移动，W/空格跳跃或攀梯，1–6 选工具，F/I/K 前/上/下瞄准，J 每次按下一笔，E 交互，L 在标题选图，P 暂停，M 静音。BASE/CAMP 可以存入补给，SHIP 只在 BANK8 后撤离。

### 从源码验证与构建

需要 Python、Icarus Verilog（`iverilog` / `vvp` 在 PATH）与 Pillow/pyserial。Windows Python 启用 UTF-8：

```powershell
git clone https://github.com/xiaoxiaoxiaoyongkang/alien-sandbox-fpga.git
cd alien-sandbox-fpga
$env:PYTHONUTF8 = '1'
python -m pip install -r requirements.txt
python tools/check_public_source.py
python tools/check.py --smoke
```

完整回归：`python tools/check.py`。原生构建使用 Vivado 2023.2，显式传入独立 ASCII 目录与本机 Vivado 路径：

```powershell
python tools/build.py --stage C:/fpga_build/alien_sandbox_v019 --vivado C:/AMD/Vivado/2023.2/bin/vivado.bat
```

Linux 同样可执行 Icarus 检查。详细工具和工程生成见[重建文档](docs/REBUILD.md)；普通按键任务回放使用 Verilator / g++ / make，见[试玩适配器](verification/playtest_v019/README.md)。这些命令不会自动打开串口、JTAG 或下载板卡。

## 仓库导航

| 路径 | 内容 |
|---|---|
| [rtl](rtl/) | 游戏、材料、世界存储、AI、VGA、UART 与音效 |
| [assets](assets/) · [art/source](art/source/) | 世界种子、ROM 与生产素材源图 |
| [tests](tests/) · [formal](formal/) | RTL 功能、性质、整帧测试与局部形式化 |
| [tools](tools/) | 素材编译、独立像素参考、控制器和原生验证 |
| [constraints](constraints/) · [scripts](scripts/) | 约束与可迁移 Vivado 工程生成 |
| [架构](docs/ARCHITECTURE.md) · [硬件](docs/HARDWARE.md) | 材料模型、存储预算、接口与适配边界 |

## 当前状态与边界

**2026-12-02，项目作者已反馈完成 v0.19 下板。** 此反馈只记录“已下载到板卡”，没有附带新的 VGA、电平、声音、UART、延迟、30 分钟输入或 2 小时热稳定测量；完整实机验收仍待记录。首次真人游玩 8–12 分钟是目标，尚无计时数据。

当前为单人固定一屏、两张地图、两只有限刷新爬虫。支撑与液体采用离散玩法模型，AI 不做全图最短路径或跳跃规划。详见[已知边界](docs/KNOWN_ISSUES.md)和[实机验收表](docs/BOARD_ACCEPTANCE.md)。

## 许可证与素材

项目自有代码和文档按 [MIT](LICENSE) 开源，第三方依赖保留各自许可，见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。生产源图的 ImageGen 来源与离线 ROM 编译过程明确保留；开源不把第三方运行库、字体或硬件手册的权利归为本项目所有。

仓库不包含私人控制器日志、串口偏好、用户照片、原始硬件手册或 Vivado 缓存。欢迎提交复现、RTL 修复和验证案例，见[贡献说明](CONTRIBUTING.md)。
