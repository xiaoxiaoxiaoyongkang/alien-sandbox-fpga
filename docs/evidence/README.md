# 公开验证证据

这些文件是 v0.19 已通过离线发布报告的公开摘要，不包含私人日志、设备枚举、绝对目录或硬件手册原件。原始本地报告与 SHA256 保留在 `v019_release.json` 的 provenance 中；摘要不冒充原始日志。

- [v019_release.json](v019_release.json)：功能/帧数/压力/原生实现/迁移/收货检查的汇总，记录原始报告 SHA256。
- [v019_validation.json](v019_validation.json)：44 组结果与24帧独立像素参考结果，省略编译日志正文。
- [v019_source_inputs.json](v019_source_inputs.json)：132 个 RTL、ROM 与约束输入的 SHA256，与已实现位流绑定。
- [v019_media.json](v019_media.json)：README 使用的真实 RTL 图像/动图的 SHA256、出处和证据范围。

独立逐像素参考：24帧、7,372,800像素、零容差/零排除。另有144帧连续整核抓图用于时间行为观察，不宣称这144帧均与独立参考比较。材料内存快照、规则随机压力、主机模拟串口、综合网表局部探针分别有独立范围。

2026-12-02 的“已下板”是作者反馈，未附带完整物理测量。VGA/音效/UART/延迟/30分钟输入/2小时温度验收不因这句话自动通过。

`python tools/check_public_source.py` 检查冻结输入、公开媒体和仓库清单；`python tools/check.py --smoke` 运行25组当前源码冒烟；完整回归 `python tools/check.py` 重新生成本地 `build/reports`。原生检查与完整发布门禁见 [REBUILD](../REBUILD.md)。
