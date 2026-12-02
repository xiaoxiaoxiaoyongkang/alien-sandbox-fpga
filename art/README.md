# v0.6 美术生产资料

这里的 PNG 是导入 FPGA 的生产素材，不是板卡照片或 RTL 游戏帧。内置 ImageGen 生成，再由代码离线编译为 ROM。

| 文件 | 用途 |
|---|---|
| source/background_painted_v06.png | 独立背景；没有可碰撞前景、玩家、HUD 或物质池 |
| source/terrain_painted_v06.png | 只提取原岩石区域的表面明暗；图中其他内容全部丢弃 |
| source/crystal_painted_v06.png | 保留源 alpha 的水晶；编译为 32×32、8 色材质贴图 |
| generation_prompts.md | 三次生成的提示词与参考图角色 |

`python tools/make_assets.py` 离线编译尺寸、调色板与 ROM，运行游戏时不调用图像生成服务。
源图 SHA256 写入 assets/manifest.json，随项目打包。
当前实际 RTL 画面见 ../docs/media/scene_b.png，媒体来源与 SHA256 见 ../docs/evidence/v019_media.json。参考概念图与旧版本用户照片保留在本地，未纳入公开 Git 清单。
