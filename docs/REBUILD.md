# v0.19 可移植重建

使用Vivado2023.2、xc7a100tfgg484-1。source包直接打开vivado/alien_sandbox.xpr，ASSET_ROOT为assets/相对路径，pre_synth/pre_opt负责切到项目根；没有旧机器盘符依赖。

Git仓库不提交本机生成的XPR/缓存或预设构建盘符。使用独立ASCII构建目录，并替换为本机Vivado安装路径：

```powershell
python -m pip install -r requirements.txt
python tools/build.py --stage C:/fpga_build/alien_sandbox_v019 --vivado C:/AMD/Vivado/2023.2/bin/vivado.bat
```

仅生成可打开的XPR而不综合：追加`--create-only`。XPR在所选stage的`vivado/alien_sandbox.xpr`，脚本不会连接硬件。Linux使用同样的参数，stage和Vivado分别替换为ASCII目录与`bin/vivado`路径。命令均从仓库根执行。

安装锁定依赖：python -m pip install -r requirements.txt -r requirements-verification.txt。需另装Icarus Verilog（iverilog/vvp加入PATH，可用check.py的--iverilog/--vvp指定路径）。先python tools/check.py --smoke，再python tools/check.py。独立辅助检查见tools/check_*.py；check_help_init、check_seed_init、check_audio_impl需要当前布局布线stage。tools/package.py --stage <stage>只有全部源码/位流/报告匹配时才导出board/source/evidence三包；迁移干净重建的位流有效载荷必须相同。

source含相对XPR、RTL、两布局/共用素材、独立参考、网表回放文件和控制器；evidence单独含原生DCP与RGB/音效比特；board用于下板。运行tools/verify_bundle.py核清单，source运行tools/verify_frames.py复算24帧。公开发布或跨机验收仍需人工执行，不访问硬件。

上段board/source/evidence指本地完整交付包。Git克隆包含RTL/ROM/测试/素材源图与公开摘要，不附旧的原生DCP、私有会话或144帧RGB原始日志；完整`check.py`会重新生成24帧结果。`verify_frames.py`需要先完成全量捕获，`replay_seed_native.py`需要已有的匹配综合网表；不能把公开摘要当这些原始文件。原生发布工具的全部门禁保留，缺证据时会拒绝打包。

冻结RTL/ROM按原始字节提交，`.gitattributes`不改写其换行。跨平台重新运行素材编译后，HEX文本换行可能不同；按数值解码的内容与新生成哈希应另行检查，不能直接冒用旧位流的源码哈希。改材料规则后用`python tools/settle_seed.py`重新沉降，再运行`python tools/make_assets.py`；Icarus默认从PATH寻找，也可传`--iverilog`和`--vvp`。

原生种子路径离线回放：python tools/replay_seed_native.py --vivado-root <Vivado2023.2安装目录>。需Icarus和AMD UNISIM库；它使用包内网表，不重新综合、不访问硬件。此探针实例化实际布局布线后的世界子模块，独立驱动时钟/复位/布局，将周边输入置于静默值；仅检查两套世界初始化的33280地址/数据样本，未展开周边核心，不代表整机等价或实际VGA时序验收。

说明书重建：安装requirements-manual.txt，在完整24帧检查通过后运行python tools/make_player_manual.py，再运行python tools/check_player_manual.py渲染六页。逐页查看build/manual_v019/page_*.png后，才可加--reviewed生成文档验收报告。Windows默认使用系统SimHei并将字形嵌入PDF；其他环境用--font指定可嵌入的中文TrueType字体。玩家阅读成品PDF无需Python或额外字体。
