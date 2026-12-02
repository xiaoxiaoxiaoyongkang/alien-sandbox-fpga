# v0.19 下板与验收

1. 保留旧版包。board包用于下板，source包用于重建，evidence包用于复核；先运行包内python tools/verify_bundle.py核对清单。
2. 连接板卡电源、VGA与USB-UART。打开Vivado2023.2，手动JTAG加载build/bitstream/alien_sandbox_v019.bit。不要写Flash。
3. 打开AlienSandboxController.exe，选择实际COM，连接后点控制器窗口。L选A/B，Enter开始；M静音，P暂停。电脑不传游戏画面。
4. 不操作等30秒，观察沙坡与液体外轮廓稳定；液体内部可有缓慢色彩平移。再挖沙梁支撑，确认实际坍落；用5造悬空石，等待失去支撑下落。
5. 用1钻头，F前向/K下向采完起步16格，看到C4/4后回左上BASE E，确认C变0、BANK变4、OXY/PWR/YOU都回100。右下SHIP不存入、不补给。
6. BANK4后检查两只红壳爬虫与KILLS/BUGS。去深矿路上观察追击、碰撞和接触伤；1/J每笔伤1、3水减速、4火伤、6岩浆击杀。岩浆也会伤自己，应退开使用。基地/营地安全；P后敌人与资源冻结。
7. 用水冷桥/侧掘/支护取两处深矿各8格。A熔沟在右，3水+K；B熔沟在左，朝左3水+F。每笔8电，按J后松开再按。
8. 回CAMP E存满BANK8，确认90秒警报与真实熔流。到右下SHIP E获胜。终局尝试移动/工具，应冻结；R按一次重开。失败R保留进度重试，救援罐在安全落脚点，危险时退至补给点或基地保护仓。
9. 两图各完整玩一次，记录首局用时、死亡、工具选择。USB掉线先松键、检查线/端口与设备枚举，再手动连接；保存controller_logs。WinError5或USB消失不保证可由Python解决。

操作细节看游戏说明书.pdf，实机记录看docs/BOARD_ACCEPTANCE.md。没有本位流的新板测数据，不把离线验证当实机验收。
