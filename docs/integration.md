# 旧能力整合与兼容性

本次以当前五技能集合为主体，比较旧单体研究工作流的脚本、协议、模板及测试。旧版不是直接覆盖源；本地项目对8页正文、按证据安排附录和ARR终态的修改优先保留。

| 能力 | 处理 | 归属 |
|---|---|---|
| 阶段状态、恢复、预算、watchdog | 已有实现保持；补回协议和回归测试 | acl-autoresearch |
| 实验合同、keep/revert与holdout隔离 | 保留现有metric_loop、experiment_integrity和scientific_regression | acl-autoresearch |
| 数学推导→代码→实验检查 | 保留运行脚本；恢复测试所需示例到tests/fixtures，不覆盖用户可用模板 | acl-autoresearch |
| idea、数据与引用证据 | 保留原有gate、来源和人工核验边界 | acl-autoresearch / data-collection |
| 18份JSON协议 | 恢复到schemas；stage verdict补入当前ARR终态 | acl-autoresearch |
| 27项自动化测试 | 引入并使用隔离测试夹具，测试数字不冒充实验结果 | acl-autoresearch/tests |
| 概念图、数据图、案例、表格 | 统一为一个绘图入口；补统计、图型和回执链 | acl-paper-figures |
| 重复写作绘图规范 | 写作只负责论点、图注和引用；绘图规则转向唯一来源 | paper-writing / paper-refinement |
| 旧7–8页正文、强制12页附录 | 不覆盖当前8页项目约定和按证据选附录规则 | 兼容边界 |
| 外部私有路径、密钥、运行产物 | 不导入发布包；配置只在运行时读取 | 发布边界 |

保留研究总控核心脚本入口，包含旧 `render_data.py` 的6种kind。新增命令不更改已有CLI语义。恢复的schema是结构合同，不表示已经核验科学真实性；gate脚本仍负责运行证据检查。新绘图能力也不擅自改变模型、结果、实验预算或科学评分。

旧版和当前版功能高度重叠，因此不再建立第二个研究总控或第二套写作/精修技能。同类项通过“唯一所有者＋阶段交接”合并；历史模板保留以避免破坏现有项目。

并行的文档清理已保留：中英文README、通用paper smoke检查及精简的写作参考；不重复导入旧版整套范文语料或领域专属工作流。
