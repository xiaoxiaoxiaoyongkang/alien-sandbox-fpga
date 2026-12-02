# v0.19 普通按键证据

verification/playtest_v019使用生产as_turn：玩家→爬虫AI→材料更新，全部共享真实世界RAM。只允许复位、ASCII按键与逻辑tick；调试接口仅只读，不写玩家/资源/敌人/世界状态。

record_missions.py记录当前A和B两种撤离路线，replay_routes.py逐状态重放。B返程按实际x≤156判断，避免固定步数忽略新沉降沙坡。路线均采矿32、BANK8、SHIP获胜且死亡0；熟练虚拟tick脚本不能验证真人8–12分钟。

idle_probe.py在两图各1600更新期间只使用正常E防止基地氧耗死亡，逐4更新保留真实内存，并核对沙/矿/边界及每个水冷反应数量。enemy_tactical.py正常挖起步矿并存BANK4后，在B熔沟前用6/F/J浇中爬虫，实际死亡、能量扣8；同场景P冻结演员。

core_capture.cpp只连接生产as_core的时钟/复位/命令与RGB/HS/VS/DE输出；所有真实连续图像与渲染受控夹具分目录。输出截图不是AI概念图或实机拍摄。

pressure/unlocked_pressure要求累计40000个联合游戏/材料动作，另有400000规则随机动作、864任务场景、终局/救援/控制器故障压力。证据范围以各JSON内scope为准。
