# UI 功能—用例 Coverage matrix

这是设计映射，不是测试通过报告。所有用例当前为 NOT_RUN，所有测试数据为 NOT_PREPARED。

登记功能：69；用例：181；数据配方：71。
功能范围：enabled=42，conditional=24，disabled=3。
Smoke=25，Core=103，Extended=53；negative 标签=89，boundary 标签=27（标签可重叠）。

总登记范围设计映射：68/69（98.6%）；当前启用 UI 设计映射：42/42（100.0%）。均只表示功能—用例关联，不代表实测通过。实际功能/用例执行覆盖：0%。通过率：—（尚未执行）。
参数变体执行前逐项冻结并另报实例分母。BLOCKED/NOT_RUN 不从执行覆盖分母移除；disabled/conditional 透明列示，不自动算 PASS 或 N/A。

| 功能 ID | 名称 | 范围 | 对应用例 | Negative / boundary 用例 | 当前结果 |
| --- | --- | --- | --- | --- | --- |
| [F-RUN-01](#f-run-01) | Instruction groups与选择摘要 | enabled | [UI-RUN-001](CASES_RUN_REPORTS.md#ui-run-001), [UI-RUN-002](CASES_RUN_REPORTS.md#ui-run-002), [UI-RUN-003](CASES_RUN_REPORTS.md#ui-run-003), [UI-RUN-004](CASES_RUN_REPORTS.md#ui-run-004) | [UI-RUN-002](CASES_RUN_REPORTS.md#ui-run-002), [UI-RUN-003](CASES_RUN_REPORTS.md#ui-run-003), [UI-RUN-004](CASES_RUN_REPORTS.md#ui-run-004) | NOT_RUN |
| [F-RUN-02](#f-run-02) | Test source、Run configuration与Plan preview | enabled | [UI-RUN-005](CASES_RUN_REPORTS.md#ui-run-005) | —（类型适用性见用例） | NOT_RUN |
| [F-RUN-03](#f-run-03) | 执行目标选择与Scan | enabled | [UI-RUN-006](CASES_RUN_REPORTS.md#ui-run-006), [UI-RUN-007](CASES_RUN_REPORTS.md#ui-run-007) | [UI-RUN-007](CASES_RUN_REPORTS.md#ui-run-007) | NOT_RUN |
| [F-RUN-04](#f-run-04) | 开始前输入校验 | enabled | [UI-RUN-008](CASES_RUN_REPORTS.md#ui-run-008), [UI-RUN-009](CASES_RUN_REPORTS.md#ui-run-009), [UI-RUN-010](CASES_RUN_REPORTS.md#ui-run-010), [UI-RUN-011](CASES_RUN_REPORTS.md#ui-run-011), [UI-RUN-012](CASES_RUN_REPORTS.md#ui-run-012), [UI-RUN-013](CASES_RUN_REPORTS.md#ui-run-013), [UI-RUN-014](CASES_RUN_REPORTS.md#ui-run-014), [UI-RUN-015](CASES_RUN_REPORTS.md#ui-run-015) | [UI-RUN-008](CASES_RUN_REPORTS.md#ui-run-008), [UI-RUN-009](CASES_RUN_REPORTS.md#ui-run-009), [UI-RUN-010](CASES_RUN_REPORTS.md#ui-run-010), [UI-RUN-011](CASES_RUN_REPORTS.md#ui-run-011), [UI-RUN-012](CASES_RUN_REPORTS.md#ui-run-012), [UI-RUN-013](CASES_RUN_REPORTS.md#ui-run-013), [UI-RUN-014](CASES_RUN_REPORTS.md#ui-run-014), [UI-RUN-015](CASES_RUN_REPORTS.md#ui-run-015) | NOT_RUN |
| [F-RUN-05](#f-run-05) | Offline console self-test执行 | enabled | [UI-RUN-008](CASES_RUN_REPORTS.md#ui-run-008), [UI-RUN-016](CASES_RUN_REPORTS.md#ui-run-016) | [UI-RUN-008](CASES_RUN_REPORTS.md#ui-run-008) | NOT_RUN |
| [F-RUN-06](#f-run-06) | Native串行与并行执行 | conditional | [UI-RUN-020](CASES_RUN_REPORTS.md#ui-run-020), [UI-RUN-021](CASES_RUN_REPORTS.md#ui-run-021), [UI-RUN-022](CASES_RUN_REPORTS.md#ui-run-022), [UI-RUN-023](CASES_RUN_REPORTS.md#ui-run-023) | [UI-RUN-023](CASES_RUN_REPORTS.md#ui-run-023) | NOT_RUN |
| [F-RUN-07](#f-run-07) | Uploaded test asset执行 | conditional | [UI-RUN-015](CASES_RUN_REPORTS.md#ui-run-015), [UI-RUN-017](CASES_RUN_REPORTS.md#ui-run-017), [UI-RUN-018](CASES_RUN_REPORTS.md#ui-run-018), [UI-RUN-019](CASES_RUN_REPORTS.md#ui-run-019) | [UI-RUN-015](CASES_RUN_REPORTS.md#ui-run-015), [UI-RUN-018](CASES_RUN_REPORTS.md#ui-run-018), [UI-RUN-019](CASES_RUN_REPORTS.md#ui-run-019) | NOT_RUN |
| [F-RUN-08](#f-run-08) | 任务持续与设备重连 | conditional | [UI-RUN-024](CASES_RUN_REPORTS.md#ui-run-024), [UI-RUN-025](CASES_RUN_REPORTS.md#ui-run-025) | [UI-RUN-024](CASES_RUN_REPORTS.md#ui-run-024) | NOT_RUN |
| [F-RUN-09](#f-run-09) | Automatic restart禁用边界 | disabled | [UI-RUN-026](CASES_RUN_REPORTS.md#ui-run-026) | [UI-RUN-026](CASES_RUN_REPORTS.md#ui-run-026) | NOT_RUN |
| [F-ACT-01](#f-act-01) | Latest activities与任务列表 | enabled | [UI-ACT-001](CASES_RUN_REPORTS.md#ui-act-001) | —（类型适用性见用例） | NOT_RUN |
| [F-ACT-02](#f-act-02) | Activity搜索与组合筛选 | enabled | [UI-ACT-002](CASES_RUN_REPORTS.md#ui-act-002), [UI-ACT-003](CASES_RUN_REPORTS.md#ui-act-003), [UI-ACT-004](CASES_RUN_REPORTS.md#ui-act-004), [UI-ACT-005](CASES_RUN_REPORTS.md#ui-act-005), [UI-ACT-006](CASES_RUN_REPORTS.md#ui-act-006), [UI-ACT-015](CASES_RUN_REPORTS.md#ui-act-015) | [UI-ACT-003](CASES_RUN_REPORTS.md#ui-act-003), [UI-ACT-004](CASES_RUN_REPORTS.md#ui-act-004), [UI-ACT-006](CASES_RUN_REPORTS.md#ui-act-006) | NOT_RUN |
| [F-ACT-03](#f-act-03) | Job details、进度及事件 | enabled | [UI-ACT-006](CASES_RUN_REPORTS.md#ui-act-006), [UI-ACT-007](CASES_RUN_REPORTS.md#ui-act-007), [UI-ACT-008](CASES_RUN_REPORTS.md#ui-act-008), [UI-ACT-009](CASES_RUN_REPORTS.md#ui-act-009), [UI-ACT-010](CASES_RUN_REPORTS.md#ui-act-010) | [UI-ACT-006](CASES_RUN_REPORTS.md#ui-act-006), [UI-ACT-008](CASES_RUN_REPORTS.md#ui-act-008) | NOT_RUN |
| [F-ACT-04](#f-act-04) | Request cancellation | conditional | [UI-ACT-011](CASES_RUN_REPORTS.md#ui-act-011), [UI-ACT-012](CASES_RUN_REPORTS.md#ui-act-012) | [UI-ACT-011](CASES_RUN_REPORTS.md#ui-act-011) | NOT_RUN |
| [F-ACT-05](#f-act-05) | Clear jobs浏览器可见性 | enabled | [UI-ACT-013](CASES_RUN_REPORTS.md#ui-act-013), [UI-ACT-014](CASES_RUN_REPORTS.md#ui-act-014), [UI-ACT-015](CASES_RUN_REPORTS.md#ui-act-015), [UI-ACT-016](CASES_RUN_REPORTS.md#ui-act-016) | [UI-ACT-013](CASES_RUN_REPORTS.md#ui-act-013), [UI-ACT-016](CASES_RUN_REPORTS.md#ui-act-016) | NOT_RUN |
| [F-REP-01](#f-rep-01) | Report library与显示名 | enabled | [UI-REP-001](CASES_RUN_REPORTS.md#ui-rep-001) | [UI-REP-001](CASES_RUN_REPORTS.md#ui-rep-001) | NOT_RUN |
| [F-REP-02](#f-rep-02) | 报告库搜索、筛选与加载旧报告 | enabled | [UI-REP-002](CASES_RUN_REPORTS.md#ui-rep-002), [UI-REP-003](CASES_RUN_REPORTS.md#ui-rep-003), [UI-REP-004](CASES_RUN_REPORTS.md#ui-rep-004), [UI-REP-005](CASES_RUN_REPORTS.md#ui-rep-005) | [UI-REP-003](CASES_RUN_REPORTS.md#ui-rep-003), [UI-REP-004](CASES_RUN_REPORTS.md#ui-rep-004), [UI-REP-005](CASES_RUN_REPORTS.md#ui-rep-005) | NOT_RUN |
| [F-REP-03](#f-rep-03) | 报告打开、关闭与切换 | enabled | [UI-REP-006](CASES_RUN_REPORTS.md#ui-rep-006), [UI-REP-007](CASES_RUN_REPORTS.md#ui-rep-007) | —（类型适用性见用例） | NOT_RUN |
| [F-REP-04](#f-rep-04) | 用例筛选、分页与Detail | enabled | [UI-REP-009](CASES_RUN_REPORTS.md#ui-rep-009), [UI-REP-010](CASES_RUN_REPORTS.md#ui-rep-010), [UI-REP-011](CASES_RUN_REPORTS.md#ui-rep-011), [UI-REP-012](CASES_RUN_REPORTS.md#ui-rep-012), [UI-REP-013](CASES_RUN_REPORTS.md#ui-rep-013) | [UI-REP-010](CASES_RUN_REPORTS.md#ui-rep-010), [UI-REP-011](CASES_RUN_REPORTS.md#ui-rep-011), [UI-REP-012](CASES_RUN_REPORTS.md#ui-rep-012) | NOT_RUN |
| [F-REP-05](#f-rep-05) | 报告摘要、计时和原始证据 | enabled | [UI-REP-008](CASES_RUN_REPORTS.md#ui-rep-008), [UI-REP-014](CASES_RUN_REPORTS.md#ui-rep-014), [UI-REP-015](CASES_RUN_REPORTS.md#ui-rep-015), [UI-REP-016](CASES_RUN_REPORTS.md#ui-rep-016) | [UI-REP-014](CASES_RUN_REPORTS.md#ui-rep-014), [UI-REP-015](CASES_RUN_REPORTS.md#ui-rep-015), [UI-REP-016](CASES_RUN_REPORTS.md#ui-rep-016) | NOT_RUN |
| [F-IO-01](#f-io-01) | HTML、CSV、PDF下载及Export菜单 | enabled | [UI-IO-001](CASES_RUN_REPORTS.md#ui-io-001), [UI-IO-002](CASES_RUN_REPORTS.md#ui-io-002), [UI-IO-003](CASES_RUN_REPORTS.md#ui-io-003), [UI-IO-004](CASES_RUN_REPORTS.md#ui-io-004), [UI-IO-005](CASES_RUN_REPORTS.md#ui-io-005), [UI-IO-015](CASES_RUN_REPORTS.md#ui-io-015), [UI-IO-017](CASES_RUN_REPORTS.md#ui-io-017) | [UI-IO-002](CASES_RUN_REPORTS.md#ui-io-002), [UI-IO-004](CASES_RUN_REPORTS.md#ui-io-004), [UI-IO-015](CASES_RUN_REPORTS.md#ui-io-015), [UI-IO-017](CASES_RUN_REPORTS.md#ui-io-017) | NOT_RUN |
| [F-IO-02](#f-io-02) | Versioned CSV无损导入及身份冲突 | enabled | [UI-IO-002](CASES_RUN_REPORTS.md#ui-io-002), [UI-IO-006](CASES_RUN_REPORTS.md#ui-io-006), [UI-IO-007](CASES_RUN_REPORTS.md#ui-io-007), [UI-IO-008](CASES_RUN_REPORTS.md#ui-io-008), [UI-IO-014](CASES_RUN_REPORTS.md#ui-io-014), [UI-IO-017](CASES_RUN_REPORTS.md#ui-io-017) | [UI-IO-002](CASES_RUN_REPORTS.md#ui-io-002), [UI-IO-008](CASES_RUN_REPORTS.md#ui-io-008), [UI-IO-014](CASES_RUN_REPORTS.md#ui-io-014), [UI-IO-017](CASES_RUN_REPORTS.md#ui-io-017) | NOT_RUN |
| [F-IO-03](#f-io-03) | Legacy CSV部分恢复 | enabled | [UI-REP-016](CASES_RUN_REPORTS.md#ui-rep-016), [UI-IO-009](CASES_RUN_REPORTS.md#ui-io-009) | [UI-REP-016](CASES_RUN_REPORTS.md#ui-rep-016), [UI-IO-009](CASES_RUN_REPORTS.md#ui-io-009) | NOT_RUN |
| [F-IO-04](#f-io-04) | CSV格式、校验与大小拒绝 | enabled | [UI-IO-010](CASES_RUN_REPORTS.md#ui-io-010), [UI-IO-011](CASES_RUN_REPORTS.md#ui-io-011), [UI-IO-012](CASES_RUN_REPORTS.md#ui-io-012), [UI-IO-013](CASES_RUN_REPORTS.md#ui-io-013) | [UI-IO-010](CASES_RUN_REPORTS.md#ui-io-010), [UI-IO-011](CASES_RUN_REPORTS.md#ui-io-011), [UI-IO-012](CASES_RUN_REPORTS.md#ui-io-012), [UI-IO-013](CASES_RUN_REPORTS.md#ui-io-013) | NOT_RUN |
| [F-IO-05](#f-io-05) | 下载HTML的离线交互 | enabled | [UI-IO-003](CASES_RUN_REPORTS.md#ui-io-003), [UI-IO-016](CASES_RUN_REPORTS.md#ui-io-016) | [UI-IO-016](CASES_RUN_REPORTS.md#ui-io-016) | NOT_RUN |
| [F-DEV-01](#f-dev-01) | 被动设备扫描与详情 | conditional | [UI-DEV-001](CASES_DEVICES_ASSETS.md#ui-dev-001), [UI-DEV-002](CASES_DEVICES_ASSETS.md#ui-dev-002), [UI-DEV-011](CASES_DEVICES_ASSETS.md#ui-dev-011) | —（类型适用性见用例） | NOT_RUN |
| [F-DEV-02](#f-dev-02) | 检查对象与执行目标独立 | conditional | [UI-DEV-002](CASES_DEVICES_ASSETS.md#ui-dev-002), [UI-DEV-011](CASES_DEVICES_ASSETS.md#ui-dev-011) | —（类型适用性见用例） | NOT_RUN |
| [F-DEV-03](#f-dev-03) | 创建与持久保存本地型号 | enabled | [UI-DEV-003](CASES_DEVICES_ASSETS.md#ui-dev-003), [UI-DEV-004](CASES_DEVICES_ASSETS.md#ui-dev-004), [UI-DEV-005](CASES_DEVICES_ASSETS.md#ui-dev-005), [UI-DEV-006](CASES_DEVICES_ASSETS.md#ui-dev-006), [UI-DEV-007](CASES_DEVICES_ASSETS.md#ui-dev-007) | [UI-DEV-004](CASES_DEVICES_ASSETS.md#ui-dev-004), [UI-DEV-005](CASES_DEVICES_ASSETS.md#ui-dev-005), [UI-DEV-006](CASES_DEVICES_ASSETS.md#ui-dev-006) | NOT_RUN |
| [F-DEV-04](#f-dev-04) | 物理设备注册与身份范围 | conditional | [UI-DEV-007](CASES_DEVICES_ASSETS.md#ui-dev-007), [UI-DEV-008](CASES_DEVICES_ASSETS.md#ui-dev-008), [UI-DEV-009](CASES_DEVICES_ASSETS.md#ui-dev-009), [UI-DEV-010](CASES_DEVICES_ASSETS.md#ui-dev-010) | [UI-DEV-009](CASES_DEVICES_ASSETS.md#ui-dev-009) | NOT_RUN |
| [F-DEV-05](#f-dev-05) | 候选规则来源与验证范围 | conditional | [UI-DEV-010](CASES_DEVICES_ASSETS.md#ui-dev-010) | —（类型适用性见用例） | NOT_RUN |
| [F-CAT-01](#f-cat-01) | 检查公共目录更新 | conditional | [UI-CAT-001](CASES_DEVICES_ASSETS.md#ui-cat-001), [UI-CAT-002](CASES_DEVICES_ASSETS.md#ui-cat-002), [UI-CAT-010](CASES_DEVICES_ASSETS.md#ui-cat-010), [UI-CAT-012](CASES_DEVICES_ASSETS.md#ui-cat-012) | [UI-CAT-010](CASES_DEVICES_ASSETS.md#ui-cat-010), [UI-CAT-012](CASES_DEVICES_ASSETS.md#ui-cat-012) | NOT_RUN |
| [F-CAT-02](#f-cat-02) | 手动导入与保留本地记录 | enabled | [UI-CAT-003](CASES_DEVICES_ASSETS.md#ui-cat-003), [UI-CAT-004](CASES_DEVICES_ASSETS.md#ui-cat-004), [UI-CAT-008](CASES_DEVICES_ASSETS.md#ui-cat-008) | [UI-CAT-008](CASES_DEVICES_ASSETS.md#ui-cat-008) | NOT_RUN |
| [F-CAT-03](#f-cat-03) | 目录模式及版本冲突保护 | enabled | [UI-CAT-004](CASES_DEVICES_ASSETS.md#ui-cat-004), [UI-CAT-005](CASES_DEVICES_ASSETS.md#ui-cat-005), [UI-CAT-006](CASES_DEVICES_ASSETS.md#ui-cat-006), [UI-CAT-007](CASES_DEVICES_ASSETS.md#ui-cat-007), [UI-CAT-008](CASES_DEVICES_ASSETS.md#ui-cat-008), [UI-CAT-009](CASES_DEVICES_ASSETS.md#ui-cat-009), [UI-CAT-010](CASES_DEVICES_ASSETS.md#ui-cat-010) | [UI-CAT-005](CASES_DEVICES_ASSETS.md#ui-cat-005), [UI-CAT-006](CASES_DEVICES_ASSETS.md#ui-cat-006), [UI-CAT-007](CASES_DEVICES_ASSETS.md#ui-cat-007), [UI-CAT-008](CASES_DEVICES_ASSETS.md#ui-cat-008), [UI-CAT-009](CASES_DEVICES_ASSETS.md#ui-cat-009), [UI-CAT-010](CASES_DEVICES_ASSETS.md#ui-cat-010) | NOT_RUN |
| [F-CAT-04](#f-cat-04) | 高级文件驱动显式回滚 | conditional | [UI-CAT-011](CASES_DEVICES_ASSETS.md#ui-cat-011) | [UI-CAT-011](CASES_DEVICES_ASSETS.md#ui-cat-011) | NOT_RUN |
| [F-ASSET-01](#f-asset-01) | 文件选择与资产上传 | enabled | [UI-ASSET-001](CASES_DEVICES_ASSETS.md#ui-asset-001), [UI-ASSET-002](CASES_DEVICES_ASSETS.md#ui-asset-002), [UI-ASSET-003](CASES_DEVICES_ASSETS.md#ui-asset-003), [UI-ASSET-013](CASES_DEVICES_ASSETS.md#ui-asset-013) | —（类型适用性见用例） | NOT_RUN |
| [F-ASSET-02](#f-asset-02) | 文件类型ZIP与自动关联 | enabled | [UI-ASSET-003](CASES_DEVICES_ASSETS.md#ui-asset-003), [UI-ASSET-004](CASES_DEVICES_ASSETS.md#ui-asset-004), [UI-ASSET-007](CASES_DEVICES_ASSETS.md#ui-asset-007), [UI-ASSET-011](CASES_DEVICES_ASSETS.md#ui-asset-011), [UI-ASSET-012](CASES_DEVICES_ASSETS.md#ui-asset-012) | [UI-ASSET-004](CASES_DEVICES_ASSETS.md#ui-asset-004), [UI-ASSET-007](CASES_DEVICES_ASSETS.md#ui-asset-007), [UI-ASSET-011](CASES_DEVICES_ASSETS.md#ui-asset-011), [UI-ASSET-012](CASES_DEVICES_ASSETS.md#ui-asset-012) | NOT_RUN |
| [F-ASSET-03](#f-asset-03) | 内容身份版本与持久化 | enabled | [UI-ASSET-002](CASES_DEVICES_ASSETS.md#ui-asset-002), [UI-ASSET-005](CASES_DEVICES_ASSETS.md#ui-asset-005), [UI-ASSET-013](CASES_DEVICES_ASSETS.md#ui-asset-013) | —（类型适用性见用例） | NOT_RUN |
| [F-ASSET-04](#f-asset-04) | 上传路径与资源边界 | enabled | [UI-ASSET-006](CASES_DEVICES_ASSETS.md#ui-asset-006), [UI-ASSET-007](CASES_DEVICES_ASSETS.md#ui-asset-007), [UI-ASSET-008](CASES_DEVICES_ASSETS.md#ui-asset-008), [UI-ASSET-009](CASES_DEVICES_ASSETS.md#ui-asset-009), [UI-ASSET-010](CASES_DEVICES_ASSETS.md#ui-asset-010) | [UI-ASSET-006](CASES_DEVICES_ASSETS.md#ui-asset-006), [UI-ASSET-007](CASES_DEVICES_ASSETS.md#ui-asset-007), [UI-ASSET-008](CASES_DEVICES_ASSETS.md#ui-asset-008), [UI-ASSET-009](CASES_DEVICES_ASSETS.md#ui-asset-009), [UI-ASSET-010](CASES_DEVICES_ASSETS.md#ui-asset-010) | NOT_RUN |
| [F-AVAL-01](#f-aval-01) | 静态分层与独立数据契约 | enabled | [UI-ASSET-001](CASES_DEVICES_ASSETS.md#ui-asset-001), [UI-ASSET-012](CASES_DEVICES_ASSETS.md#ui-asset-012), [UI-AVAL-001](CASES_DEVICES_ASSETS.md#ui-aval-001), [UI-AVAL-002](CASES_DEVICES_ASSETS.md#ui-aval-002), [UI-AVAL-003](CASES_DEVICES_ASSETS.md#ui-aval-003), [UI-AVAL-004](CASES_DEVICES_ASSETS.md#ui-aval-004), [UI-AVAL-005](CASES_DEVICES_ASSETS.md#ui-aval-005), [UI-AVAL-006](CASES_DEVICES_ASSETS.md#ui-aval-006), [UI-AVAL-007](CASES_DEVICES_ASSETS.md#ui-aval-007), [UI-AVAL-008](CASES_DEVICES_ASSETS.md#ui-aval-008) | [UI-ASSET-012](CASES_DEVICES_ASSETS.md#ui-asset-012), [UI-AVAL-002](CASES_DEVICES_ASSETS.md#ui-aval-002), [UI-AVAL-004](CASES_DEVICES_ASSETS.md#ui-aval-004), [UI-AVAL-005](CASES_DEVICES_ASSETS.md#ui-aval-005), [UI-AVAL-006](CASES_DEVICES_ASSETS.md#ui-aval-006), [UI-AVAL-007](CASES_DEVICES_ASSETS.md#ui-aval-007), [UI-AVAL-008](CASES_DEVICES_ASSETS.md#ui-aval-008) | NOT_RUN |
| [F-AVAL-02](#f-aval-02) | Python接口与主机运行 | conditional | [UI-AVAL-001](CASES_DEVICES_ASSETS.md#ui-aval-001), [UI-AVAL-005](CASES_DEVICES_ASSETS.md#ui-aval-005), [UI-AVAL-009](CASES_DEVICES_ASSETS.md#ui-aval-009), [UI-AVAL-010](CASES_DEVICES_ASSETS.md#ui-aval-010), [UI-AVAL-011](CASES_DEVICES_ASSETS.md#ui-aval-011), [UI-AVAL-012](CASES_DEVICES_ASSETS.md#ui-aval-012), [UI-AVAL-021](CASES_DEVICES_ASSETS.md#ui-aval-021) | [UI-AVAL-005](CASES_DEVICES_ASSETS.md#ui-aval-005), [UI-AVAL-010](CASES_DEVICES_ASSETS.md#ui-aval-010), [UI-AVAL-011](CASES_DEVICES_ASSETS.md#ui-aval-011), [UI-AVAL-012](CASES_DEVICES_ASSETS.md#ui-aval-012) | NOT_RUN |
| [F-AVAL-03](#f-aval-03) | C汇编与compile-only | conditional | [UI-AVAL-007](CASES_DEVICES_ASSETS.md#ui-aval-007), [UI-AVAL-008](CASES_DEVICES_ASSETS.md#ui-aval-008), [UI-AVAL-013](CASES_DEVICES_ASSETS.md#ui-aval-013), [UI-AVAL-014](CASES_DEVICES_ASSETS.md#ui-aval-014), [UI-AVAL-015](CASES_DEVICES_ASSETS.md#ui-aval-015) | [UI-AVAL-007](CASES_DEVICES_ASSETS.md#ui-aval-007), [UI-AVAL-008](CASES_DEVICES_ASSETS.md#ui-aval-008), [UI-AVAL-015](CASES_DEVICES_ASSETS.md#ui-aval-015) | NOT_RUN |
| [F-AVAL-04](#f-aval-04) | 执行失败与证据保留 | conditional | [UI-AVAL-009](CASES_DEVICES_ASSETS.md#ui-aval-009), [UI-AVAL-010](CASES_DEVICES_ASSETS.md#ui-aval-010), [UI-AVAL-011](CASES_DEVICES_ASSETS.md#ui-aval-011), [UI-AVAL-012](CASES_DEVICES_ASSETS.md#ui-aval-012), [UI-AVAL-013](CASES_DEVICES_ASSETS.md#ui-aval-013), [UI-AVAL-016](CASES_DEVICES_ASSETS.md#ui-aval-016) | [UI-AVAL-010](CASES_DEVICES_ASSETS.md#ui-aval-010), [UI-AVAL-011](CASES_DEVICES_ASSETS.md#ui-aval-011), [UI-AVAL-012](CASES_DEVICES_ASSETS.md#ui-aval-012), [UI-AVAL-016](CASES_DEVICES_ASSETS.md#ui-aval-016) | NOT_RUN |
| [F-AVAL-05](#f-aval-05) | ESP-IDF验证与真板范围 | conditional | [UI-AVAL-008](CASES_DEVICES_ASSETS.md#ui-aval-008), [UI-AVAL-018](CASES_DEVICES_ASSETS.md#ui-aval-018), [UI-AVAL-019](CASES_DEVICES_ASSETS.md#ui-aval-019) | [UI-AVAL-008](CASES_DEVICES_ASSETS.md#ui-aval-008) | NOT_RUN |
| [F-AVAL-06](#f-aval-06) | 验证持久化与内容完整性 | conditional | [UI-AVAL-017](CASES_DEVICES_ASSETS.md#ui-aval-017), [UI-AVAL-020](CASES_DEVICES_ASSETS.md#ui-aval-020) | [UI-AVAL-020](CASES_DEVICES_ASSETS.md#ui-aval-020) | NOT_RUN |
| [F-AVAL-07](#f-aval-07) | 验证页直接烧录设备 | disabled | [UI-AVAL-018](CASES_DEVICES_ASSETS.md#ui-aval-018) | —（类型适用性见用例） | NOT_RUN |
| [F-SHELL-01](#f-shell-01) | 真实导航、hash、页面历史与品牌入口 | enabled | [UI-SHELL-001](CASES_SHELL_DEPENDENCIES.md#ui-shell-001), [UI-SHELL-002](CASES_SHELL_DEPENDENCIES.md#ui-shell-002), [UI-SHELL-003](CASES_SHELL_DEPENDENCIES.md#ui-shell-003), [UI-SHELL-004](CASES_SHELL_DEPENDENCIES.md#ui-shell-004), [UI-SHELL-012](CASES_SHELL_DEPENDENCIES.md#ui-shell-012) | [UI-SHELL-004](CASES_SHELL_DEPENDENCIES.md#ui-shell-004), [UI-SHELL-012](CASES_SHELL_DEPENDENCIES.md#ui-shell-012) | NOT_RUN |
| [F-SHELL-02](#f-shell-02) | 侧栏折叠、图标导航、偏好和动画 | enabled | [UI-SHELL-005](CASES_SHELL_DEPENDENCIES.md#ui-shell-005), [UI-SHELL-006](CASES_SHELL_DEPENDENCIES.md#ui-shell-006), [UI-SHELL-007](CASES_SHELL_DEPENDENCIES.md#ui-shell-007), [UI-SHELL-014](CASES_SHELL_DEPENDENCIES.md#ui-shell-014) | [UI-SHELL-014](CASES_SHELL_DEPENDENCIES.md#ui-shell-014) | NOT_RUN |
| [F-SHELL-03](#f-shell-03) | 外观切换与浏览器偏好 | enabled | [UI-SHELL-008](CASES_SHELL_DEPENDENCIES.md#ui-shell-008) | —（类型适用性见用例） | NOT_RUN |
| [F-SHELL-04](#f-shell-04) | 七个当前可达help tooltip | enabled | [UI-SHELL-009](CASES_SHELL_DEPENDENCIES.md#ui-shell-009), [UI-SHELL-010](CASES_SHELL_DEPENDENCIES.md#ui-shell-010), [UI-SHELL-011](CASES_SHELL_DEPENDENCIES.md#ui-shell-011) | [UI-SHELL-010](CASES_SHELL_DEPENDENCIES.md#ui-shell-010), [UI-SHELL-011](CASES_SHELL_DEPENDENCIES.md#ui-shell-011) | NOT_RUN |
| [F-SHELL-05](#f-shell-05) | 键盘操作、可见焦点与Skip to workspace | enabled | [UI-SHELL-012](CASES_SHELL_DEPENDENCIES.md#ui-shell-012), [UI-SHELL-013](CASES_SHELL_DEPENDENCIES.md#ui-shell-013), [UI-SHELL-017](CASES_SHELL_DEPENDENCIES.md#ui-shell-017) | [UI-SHELL-012](CASES_SHELL_DEPENDENCIES.md#ui-shell-012), [UI-SHELL-017](CASES_SHELL_DEPENDENCIES.md#ui-shell-017) | NOT_RUN |
| [F-SHELL-06](#f-shell-06) | 响应式布局、文字和局部滚动 | enabled | [UI-SHELL-014](CASES_SHELL_DEPENDENCIES.md#ui-shell-014), [UI-SHELL-015](CASES_SHELL_DEPENDENCIES.md#ui-shell-015), [UI-SHELL-017](CASES_SHELL_DEPENDENCIES.md#ui-shell-017) | [UI-SHELL-014](CASES_SHELL_DEPENDENCIES.md#ui-shell-014), [UI-SHELL-015](CASES_SHELL_DEPENDENCIES.md#ui-shell-015), [UI-SHELL-017](CASES_SHELL_DEPENDENCIES.md#ui-shell-017) | NOT_RUN |
| [F-SHELL-07](#f-shell-07) | Refresh data真实数据刷新 | enabled | [UI-SHELL-016](CASES_SHELL_DEPENDENCIES.md#ui-shell-016), [UI-DB-003](CASES_SHELL_DEPENDENCIES.md#ui-db-003) | [UI-DB-003](CASES_SHELL_DEPENDENCIES.md#ui-db-003) | NOT_RUN |
| [F-DEP-01](#f-dep-01) | 四单项真实readiness | enabled | [UI-DEP-001](CASES_SHELL_DEPENDENCIES.md#ui-dep-001), [UI-DEP-002](CASES_SHELL_DEPENDENCIES.md#ui-dep-002), [UI-DEP-003](CASES_SHELL_DEPENDENCIES.md#ui-dep-003), [UI-DEP-004](CASES_SHELL_DEPENDENCIES.md#ui-dep-004) | [UI-DEP-003](CASES_SHELL_DEPENDENCIES.md#ui-dep-003), [UI-DEP-004](CASES_SHELL_DEPENDENCIES.md#ui-dep-004) | NOT_RUN |
| [F-DEP-02](#f-dep-02) | 依赖证据、详情、轮询和profile隔离 | enabled | [UI-DEP-001](CASES_SHELL_DEPENDENCIES.md#ui-dep-001), [UI-DEP-002](CASES_SHELL_DEPENDENCIES.md#ui-dep-002), [UI-DEP-003](CASES_SHELL_DEPENDENCIES.md#ui-dep-003), [UI-DEP-005](CASES_SHELL_DEPENDENCIES.md#ui-dep-005), [UI-DEP-006](CASES_SHELL_DEPENDENCIES.md#ui-dep-006), [UI-DEP-008](CASES_SHELL_DEPENDENCIES.md#ui-dep-008), [UI-DEP-021](CASES_SHELL_DEPENDENCIES.md#ui-dep-021), [UI-DEP-022](CASES_SHELL_DEPENDENCIES.md#ui-dep-022) | [UI-DEP-003](CASES_SHELL_DEPENDENCIES.md#ui-dep-003), [UI-DEP-022](CASES_SHELL_DEPENDENCIES.md#ui-dep-022) | NOT_RUN |
| [F-DEP-03](#f-dep-03) | All readiness、父任务与单项证据继承 | enabled | [UI-DEP-007](CASES_SHELL_DEPENDENCIES.md#ui-dep-007), [UI-DEP-008](CASES_SHELL_DEPENDENCIES.md#ui-dep-008), [UI-DEP-014](CASES_SHELL_DEPENDENCIES.md#ui-dep-014), [UI-DEP-019](CASES_SHELL_DEPENDENCIES.md#ui-dep-019), [UI-DEP-023](CASES_SHELL_DEPENDENCIES.md#ui-dep-023) | [UI-DEP-007](CASES_SHELL_DEPENDENCIES.md#ui-dep-007), [UI-DEP-014](CASES_SHELL_DEPENDENCIES.md#ui-dep-014), [UI-DEP-019](CASES_SHELL_DEPENDENCIES.md#ui-dep-019), [UI-DEP-023](CASES_SHELL_DEPENDENCIES.md#ui-dep-023) | NOT_RUN |
| [F-DEP-04](#f-dep-04) | 安装准入、外部环境保护与忙碌拒绝 | enabled | [UI-DEP-004](CASES_SHELL_DEPENDENCIES.md#ui-dep-004), [UI-DEP-009](CASES_SHELL_DEPENDENCIES.md#ui-dep-009), [UI-DEP-013](CASES_SHELL_DEPENDENCIES.md#ui-dep-013) | [UI-DEP-004](CASES_SHELL_DEPENDENCIES.md#ui-dep-004), [UI-DEP-009](CASES_SHELL_DEPENDENCIES.md#ui-dep-009), [UI-DEP-013](CASES_SHELL_DEPENDENCIES.md#ui-dep-013) | NOT_RUN |
| [F-DEP-05](#f-dep-05) | Core或Native实际受管安装 | conditional | [UI-DEP-015](CASES_SHELL_DEPENDENCIES.md#ui-dep-015), [UI-DEP-016](CASES_SHELL_DEPENDENCIES.md#ui-dep-016), [UI-DEP-022](CASES_SHELL_DEPENDENCIES.md#ui-dep-022) | [UI-DEP-016](CASES_SHELL_DEPENDENCIES.md#ui-dep-016), [UI-DEP-022](CASES_SHELL_DEPENDENCIES.md#ui-dep-022) | NOT_RUN |
| [F-DEP-06](#f-dep-06) | All实际安装 | conditional | [UI-DEP-017](CASES_SHELL_DEPENDENCIES.md#ui-dep-017), [UI-DEP-023](CASES_SHELL_DEPENDENCIES.md#ui-dep-023) | [UI-DEP-023](CASES_SHELL_DEPENDENCIES.md#ui-dep-023) | NOT_RUN |
| [F-DEP-07](#f-dep-07) | 清理确认、Cancel、Escape与过期证据保护 | enabled | [UI-DEP-004](CASES_SHELL_DEPENDENCIES.md#ui-dep-004), [UI-DEP-009](CASES_SHELL_DEPENDENCIES.md#ui-dep-009), [UI-DEP-010](CASES_SHELL_DEPENDENCIES.md#ui-dep-010), [UI-DEP-011](CASES_SHELL_DEPENDENCIES.md#ui-dep-011), [UI-DEP-012](CASES_SHELL_DEPENDENCIES.md#ui-dep-012), [UI-DEP-014](CASES_SHELL_DEPENDENCIES.md#ui-dep-014) | [UI-DEP-004](CASES_SHELL_DEPENDENCIES.md#ui-dep-004), [UI-DEP-009](CASES_SHELL_DEPENDENCIES.md#ui-dep-009), [UI-DEP-010](CASES_SHELL_DEPENDENCIES.md#ui-dep-010), [UI-DEP-011](CASES_SHELL_DEPENDENCIES.md#ui-dep-011), [UI-DEP-012](CASES_SHELL_DEPENDENCIES.md#ui-dep-012), [UI-DEP-014](CASES_SHELL_DEPENDENCIES.md#ui-dep-014) | NOT_RUN |
| [F-DEP-08](#f-dep-08) | 实际确认清理与后检 | conditional | [UI-DEP-018](CASES_SHELL_DEPENDENCIES.md#ui-dep-018) | —（类型适用性见用例） | NOT_RUN |
| [F-DEP-09](#f-dep-09) | 依赖并发、重复提交和真实取消 | conditional | [UI-DEP-012](CASES_SHELL_DEPENDENCIES.md#ui-dep-012), [UI-DEP-013](CASES_SHELL_DEPENDENCIES.md#ui-dep-013), [UI-DEP-019](CASES_SHELL_DEPENDENCIES.md#ui-dep-019), [UI-DEP-023](CASES_SHELL_DEPENDENCIES.md#ui-dep-023) | [UI-DEP-012](CASES_SHELL_DEPENDENCIES.md#ui-dep-012), [UI-DEP-013](CASES_SHELL_DEPENDENCIES.md#ui-dep-013), [UI-DEP-019](CASES_SHELL_DEPENDENCIES.md#ui-dep-019), [UI-DEP-023](CASES_SHELL_DEPENDENCIES.md#ui-dep-023) | NOT_RUN |
| [F-DEP-10](#f-dep-10) | 旧服务All capability门控 | conditional | [UI-DEP-020](CASES_SHELL_DEPENDENCIES.md#ui-dep-020) | [UI-DEP-020](CASES_SHELL_DEPENDENCIES.md#ui-dep-020) | NOT_RUN |
| [F-REC-01](#f-rec-01) | 真实session连接和服务版本 | enabled | [UI-REC-001](CASES_SHELL_DEPENDENCIES.md#ui-rec-001), [UI-REC-003](CASES_SHELL_DEPENDENCIES.md#ui-rec-003), [UI-DB-003](CASES_SHELL_DEPENDENCIES.md#ui-db-003) | [UI-DB-003](CASES_SHELL_DEPENDENCIES.md#ui-db-003) | NOT_RUN |
| [F-REC-02](#f-rec-02) | 真实断线和恢复 | conditional | [UI-REC-002](CASES_SHELL_DEPENDENCIES.md#ui-rec-002), [UI-REC-003](CASES_SHELL_DEPENDENCIES.md#ui-rec-003) | [UI-REC-002](CASES_SHELL_DEPENDENCIES.md#ui-rec-002) | NOT_RUN |
| [F-REC-03](#f-rec-03) | 页面前后台切换后的更新 | enabled | [UI-REC-004](CASES_SHELL_DEPENDENCIES.md#ui-rec-004) | —（类型适用性见用例） | NOT_RUN |
| [F-LIFE-01](#f-life-01) | Stop console service与独立worker生命周期 | conditional | [UI-LIFE-001](CASES_SHELL_DEPENDENCIES.md#ui-life-001), [UI-LIFE-002](CASES_SHELL_DEPENDENCIES.md#ui-life-002) | —（类型适用性见用例） | NOT_RUN |
| [F-DB-01](#f-db-01) | 默认关闭数据库的可见性和路由门控 | enabled | [UI-DB-001](CASES_SHELL_DEPENDENCIES.md#ui-db-001), [UI-DB-002](CASES_SHELL_DEPENDENCIES.md#ui-db-002), [UI-DB-003](CASES_SHELL_DEPENDENCIES.md#ui-db-003) | [UI-DB-001](CASES_SHELL_DEPENDENCIES.md#ui-db-001), [UI-DB-002](CASES_SHELL_DEPENDENCIES.md#ui-db-002), [UI-DB-003](CASES_SHELL_DEPENDENCIES.md#ui-db-003) | NOT_RUN |
| [F-DB-02](#f-db-02) | 隐藏数据库完整连接、同步和history功能 | disabled | 未建立启用态用例；默认隐藏，保留覆盖缺口 | —（类型适用性见用例） | NOT_RUN |
| [F-DEP-11](#f-dep-11) | Upstream实际预置镜像安装 | conditional | [UI-DEP-021](CASES_SHELL_DEPENDENCIES.md#ui-dep-021) | —（类型适用性见用例） | NOT_RUN |
| [F-DEP-12](#f-dep-12) | 真实安装失败的诊断与后检 | conditional | [UI-DEP-022](CASES_SHELL_DEPENDENCIES.md#ui-dep-022) | [UI-DEP-022](CASES_SHELL_DEPENDENCIES.md#ui-dep-022) | NOT_RUN |

## 来源与范围说明

### F-RUN-01

**Instruction groups与选择摘要**

范围：enabled。当前目录驱动；不得假设固定19组。

源码/文档参考（相对项目根）：`web_console/static/app.js:274`; `web_console/static/index.html:38`。

### F-RUN-02

**Test source、Run configuration与Plan preview**

范围：enabled。真实页面名Run tests；无独立Overview/New run或Run preflight按钮。

源码/文档参考（相对项目根）：`web_console/static/app.js:307`; `web_console/static/index.html:48`。

### F-RUN-03

**执行目标选择与Scan**

范围：enabled。目标选择独立于Devices页面的检视下拉；Scan为真实枚举。

源码/文档参考（相对项目根）：`web_console/static/app.js:916`; `web_console/static/app.js:934`。

### F-RUN-04

**开始前输入校验**

范围：enabled。正确输入会实际提交任务；错误toast不应冒充后端预检已验证。

源码/文档参考（相对项目根）：`web_console/static/app.js:329`; `web_console/static/app.js:353`。

### F-RUN-05

**Offline console self-test执行**

范围：enabled。仅离线工作流验证，非硬件证据；会新增任务和报告。

源码/文档参考（相对项目根）：`web_console/static/app.js:321`; `docs/WEB_CONSOLE.md:54`。

### F-RUN-06

**Native串行与并行执行**

范围：conditional。需要已确认、获准烧录的真实板和READY SDK。

源码/文档参考（相对项目根）：`docs/WEB_CONSOLE.md:47`; `docs/WEB_CONSOLE.md:50`; `web_console/static/app.js:337`。

### F-RUN-07

**Uploaded test asset执行**

范围：conditional。可信上传代码在本机子进程执行；host/compile-only/esp-idf-serial按声明分开验收。

源码/文档参考（相对项目根）：`web_console/static/app.js:342`; `docs/WEB_ASSET_CONTRACT.md:23`。

### F-RUN-08

**任务持续与设备重连**

范围：conditional。仅真实可控故障；原生runner不承诺任意case续跑。

源码/文档参考（相对项目根）：`docs/WEB_CONSOLE.md:56`; `docs/WEB_CONSOLE.md:62`; `web_console/static/app.js:1450`。

### F-RUN-09

**Automatic restart禁用边界**

范围：disabled。当前开关disabled，提交auto_reset固定false；不通过DOM解禁测试不存在的重启能力。

源码/文档参考（相对项目根）：`web_console/static/index.html:52`; `web_console/static/app.js:336`。

### F-ACT-01

**Latest activities与任务列表**

范围：enabled。首页最近5项与Activity独立；导航徽标统计活动任务。

源码/文档参考（相对项目根）：`web_console/static/app.js:395`; `web_console/static/app.js:561`。

### F-ACT-02

**Activity搜索与组合筛选**

范围：enabled。条件相交；清筛选不恢复已隐藏ID。

源码/文档参考（相对项目根）：`web_console/static/app.js:419`; `web_console/static/app.js:466`。

### F-ACT-03

**Job details、进度及事件**

范围：enabled。事件最多最近500条；没有全部旧事件翻页控件。

源码/文档参考（相对项目根）：`web_console/static/app.js:361`; `web_console/static/app.js:597`。

### F-ACT-04

**Request cancellation**

范围：conditional。请求不等于已停止；原生runner可到当前invocation结束才确认。

源码/文档参考（相对项目根）：`web_console/static/app.js:616`; `web_console/static/app.js:656`; `docs/WEB_CONSOLE.md:56`。

### F-ACT-05

**Clear jobs浏览器可见性**

范围：enabled。仅隐藏本浏览器项目ID；没有UI恢复隐藏ID按钮，不清用户实际历史。

源码/文档参考（相对项目根）：`web_console/static/app.js:425`; `web_console/static/app.js:484`; `web_console/static/app.js:530`。

### F-REP-01

**Report library与显示名**

范围：enabled。无排序、批量选择或报告删除控件；本地时区命名。

源码/文档参考（相对项目根）：`web_console/static/app.js:738`; `web_console/static/app.js:762`; `docs/CONSOLE_0.2.2.md:188`。

### F-REP-02

**报告库搜索、筛选与加载旧报告**

范围：enabled。先加载200份；搜索仅覆盖已加载集合。

源码/文档参考（相对项目根）：`web_console/static/app.js:662`; `web_console/static/app.js:719`。

### F-REP-03

**报告打开、关闭与切换**

范围：enabled。同名按钮再次点击关闭；恢复焦点；版本代次保护异步切换。

源码/文档参考（相对项目根）：`web_console/static/app.js:782`; `web_console/static/app.js:798`。

### F-REP-04

**用例筛选、分页与Detail**

范围：enabled。每页100条；Detail显示单行JSON；Failed test cases only仅FAIL。

源码/文档参考（相对项目根）：`web_console/static/app.js:846`; `web_console/static/app.js:886`。

### F-REP-05

**报告摘要、计时和原始证据**

范围：enabled。cycles/ns按记录显示；大整数用精确文本；模拟fixture必须显式标非硬件。

源码/文档参考（相对项目根）：`web_console/static/app.js:812`; `web_console/static/app.js:843`; `docs/WEB_CONSOLE.md:78`。

### F-IO-01

**HTML、CSV、PDF下载及Export菜单**

范围：enabled。下载完整所选报告；PDF是分页摘要；通用HTML不承诺原生timing_report全部交互。

源码/文档参考（相对项目根）：`web_console/static/app.js:871`; `web_console/static/app.js:881`; `docs/WEB_CONSOLE.md:82`。

### F-IO-02

**Versioned CSV无损导入及身份冲突**

范围：enabled。相同证据幂等、同ID不同合法证据冲突；与checksum损坏分开测试。

源码/文档参考（相对项目根）：`web_console/static/app.js:901`; `web_console/app.py:274`; `web_console/report_io.py:117`; `docs/WEB_CONSOLE.md:80`。

### F-IO-03

**Legacy CSV部分恢复**

范围：enabled。只恢复现有字段，不补配置、时间或统计。

源码/文档参考（相对项目根）：`web_console/report_io.py:180`; `docs/WEB_CONSOLE.md:80`。

### F-IO-04

**CSV格式、校验与大小拒绝**

范围：enabled。精确边界为67108864字节；损坏文件不得改变已有报告。

源码/文档参考（相对项目根）：`web_console/report_io.py:17`; `web_console/report_io.py:117`。

### F-IO-05

**下载HTML的离线交互**

范围：enabled。通用HTML实际有Search/Target/Status、Rows per page 25/50/100、分页、Detail modal及配置details；没有独立Instruction下拉。

源码/文档参考（相对项目根）：`reporters/html.py:16`; `reporters/html.py:36`; `reporters/html.py:38`。

### F-DEV-01

**被动设备扫描与详情**

范围：conditional。依赖真实驱动/接口条件；扫描不打开串口、烧录或重启。无设备与发现失败必须区分，不伪造响应。

源码/文档参考（相对项目根）：`web_console/static/app.js:916`; `web_console/static/app.js:949`; `web_console/devices.py:359`。

### F-DEV-02

**检查对象与执行目标独立**

范围：conditional。至少两个真实设备才完整覆盖独立性。

源码/文档参考（相对项目根）：`web_console/static/app.js:938`; `web_console/static/app.js:942`; `web_console/static/index.html:45`。

### F-DEV-03

**创建与持久保存本地型号**

范围：enabled。本地型号强制UNVERIFIED。UI自动生成ID，无既有型号编辑/删除及独立参数详情页。

源码/文档参考（相对项目根）：`web_console/static/app.js:985`; `web_console/static/app.js:990`; `web_console/devices.py:109`; `web_console/devices.py:347`。

### F-DEV-04

**物理设备注册与身份范围**

范围：conditional。稳定chip身份可持久化，普通接口注册为服务器会话分配。注册写本地状态，不改变公共规则验证。

源码/文档参考（相对项目根）：`web_console/static/app.js:979`; `web_console/devices.py:391`; `web_console/devices.py:448`。

### F-DEV-05

**候选规则来源与验证范围**

范围：conditional。需真实匹配设备；人工确认一块板不推广同型号规则或其它物理单元。

源码/文档参考（相对项目根）：`web_console/static/app.js:959`; `web_console/devices.py:402`。

### F-CAT-01

**检查公共目录更新**

范围：conditional。UI无更新源编辑器；无源可测UNCONFIGURED，远程分支需受控HTTPS源。

源码/文档参考（相对项目根）：`web_console/static/app.js:998`; `web_console/devices.py:471`。

### F-CAT-02

**手动导入与保留本地记录**

范围：enabled。变更目录与快照，仅在可恢复专用状态执行。

源码/文档参考（相对项目根）：`web_console/static/index.html:107`; `web_console/static/app.js:1010`; `web_console/devices.py:510`。

### F-CAT-03

**目录模式及版本冲突保护**

范围：enabled。前端要求JSON对象；后端校验模式、版本、私有ID冲突与expected_version。

源码/文档参考（相对项目根）：`web_console/static/app.js:1488`; `web_console/devices.py:197`; `web_console/devices.py:514`。

### F-CAT-04

**高级文件驱动显式回滚**

范围：conditional。无专用回滚按钮；所选JSON对象原样提交，显式rollback控制文件可触发回滚。

源码/文档参考（相对项目根）：`web_console/static/app.js:1013`; `web_console/static/app.js:1488`; `web_console/devices.py:521`。

### F-ASSET-01

**文件选择与资产上传**

范围：enabled。上传存储不等于执行；无资产删除UI。

源码/文档参考（相对项目根）：`web_console/static/index.html:113`; `web_console/static/app.js:1048`; `web_console/static/app.js:1491`。

### F-ASSET-02

**文件类型ZIP与自动关联**

范围：enabled。静态发现选择器声明.asm而后端允许集合未含.asm，待真实浏览器验证，不记为实测失败。

源码/文档参考（相对项目根）：`web_console/assets.py:28`; `web_console/assets.py:181`; `web_console/assets.py:237`。

### F-ASSET-03

**内容身份版本与持久化**

范围：enabled。同filename和内容去重；同名改内容新版本；metadata可回读ID/version/hash/files。

源码/文档参考（相对项目根）：`web_console/assets.py:190`; `web_console/assets.py:252`; `web_console/static/app.js:1028`。

### F-ASSET-04

**上传路径与资源边界**

范围：enabled。用预制文件经原生文件选择器触发。纯UI不能独立证明临时清理或无目录外写入。

源码/文档参考（相对项目根）：`web_console/assets.py:55`; `web_console/assets.py:181`; `web_console/assets.py:206`。

### F-AVAL-01

**静态分层与独立数据契约**

范围：enabled。files/data/syntax/dependencies/contract/target/compile/offline/hardware独立。静态PASS不证明执行安全或硬件正确。

源码/文档参考（相对项目根）：`web_console/assets.py:74`; `web_console/assets.py:283`; `web_console/static/app.js:1028`。

### F-AVAL-02

**Python接口与主机运行**

范围：conditional。需可信代码与独立expected；核对worker完整报告及每case结果。

源码/文档参考（相对项目根）：`web_console/assets.py:325`; `docs/WEB_ASSET_CONTRACT.md:28`。

### F-AVAL-03

**C汇编与compile-only**

范围：conditional。需已安装匹配工具链；本轮不安装；compile-only无架构/硬件PASS。

源码/文档参考（相对项目根）：`web_console/assets.py:112`; `web_console/assets.py:339`; `docs/WEB_ASSET_CONTRACT.md:34`。

### F-AVAL-04

**执行失败与证据保留**

范围：conditional。PASS/FAIL/ERROR/TIMEOUT区分；顶层EXECUTED不代表逐case成功。

源码/文档参考（相对项目根）：`web_console/assets.py:377`; `docs/WEB_ASSET_CONTRACT.md:30`。

### F-AVAL-05

**ESP-IDF验证与真板范围**

范围：conditional。资产页不烧录；真实build/flash/serial从Run tests明确选板发起。

源码/文档参考（相对项目根）：`web_console/static/app.js:1041`; `web_console/assets.py:342`; `docs/WEB_ASSET_CONTRACT.md:42`。

### F-AVAL-06

**验证持久化与内容完整性**

范围：conditional。刷新检查持久化；篡改分支需环境维护者在专用测试状态另行制造真实文件故障，普通UI不可触发。

源码/文档参考（相对项目根）：`web_console/assets.py:305`; `web_console/assets.py:414`。

### F-AVAL-07

**验证页直接烧录设备**

范围：disabled。设计禁用路径，不解禁DOM、不注入API、不以host成功代替真板结果。

源码/文档参考（相对项目根）：`web_console/static/app.js:1042`; `web_console/assets.py:377`。

### F-SHELL-01

**真实导航、hash、页面历史与品牌入口**

范围：enabled。六个默认可见业务页。导航验证需核对页面内容、标题、breadcrumb、hash和活动项，不只检查链接存在。Skip link的#main与通用hash路由存在静态冲突风险，未实测、未判定缺陷。

源码/文档参考（相对项目根）：`web_console/static/index.html:13`; `web_console/static/index.html:17`; `web_console/static/app.js:250`; `web_console/static/app.js:1458`。

### F-SHELL-02

**侧栏折叠、图标导航、偏好和动画**

范围：enabled。桌面展开288px、折叠72px；动画180ms，footer需检查中间过程。≤700px切换横向导航；不要求通过脚本测量像素。

源码/文档参考（相对项目根）：`web_console/static/app.js:84`; `web_console/static/app.css:110`; `web_console/static/app.css:129`; `docs/UI_COMPONENTS.md:17`。

### F-SHELL-03

**外观切换与浏览器偏好**

范围：enabled。Switch appearance真实切换后跨页和刷新验证；测试结束恢复原外观。

源码/文档参考（相对项目根）：`web_console/static/index.html:28`; `web_console/static/app.js:1460`; `web_console/static/app.js:1510`。

### F-SHELL-04

**七个当前可达help tooltip**

范围：enabled。真实主机为Test source、Samples per case、Parallel boards、Automatic reconnect attempts、Automatic restart、Dependency profile、Task status and environment readiness，共7个。三项Action help定义没有对应HTML主机。历史隔离Blink十定义记录不能作为当前UI结果。

源码/文档参考（相对项目根）：`web_console/static/app.js:32`; `web_console/static/app.js:43`; `web_console/static/index.html:48`; `web_console/static/index.html:50`; `web_console/static/index.html:51`; `web_console/static/index.html:52`; `web_console/static/index.html:118`。

### F-SHELL-05

**键盘操作、可见焦点与Skip to workspace**

范围：enabled。使用真实键盘路径检查可达性。仅浏览器检查不能代替完整辅助技术兼容性认证。

源码/文档参考（相对项目根）：`web_console/static/index.html:13`; `web_console/static/index.html:16`; `web_console/static/app.css:1`; `web_console/static/app.js:250`。

### F-SHELL-06

**响应式布局、文字和局部滚动**

范围：enabled。实际浏览器视口与缩放需记录；旧的隔离几何测量不作为当前用户浏览器通过证据。

源码/文档参考（相对项目根）：`web_console/static/app.css:10`; `web_console/static/app.css:94`; `web_console/static/app.css:95`; `web_console/static/app.css:146`; `docs/UI_COMPONENTS.md:10`; `docs/UI_COMPONENTS.md:103`; `docs/TYPOGRAPHY_VALIDATION.md:3`。

### F-SHELL-07

**Refresh data真实数据刷新**

范围：enabled。刷新真实列表和证据，不创建测试或维护任务；与浏览器重新加载静态界面资源分开。

源码/文档参考（相对项目根）：`web_console/static/index.html:33`; `web_console/static/app.js:1435`; `web_console/static/app.js:1461`。

### F-DEP-01

**四单项真实readiness**

范围：enabled。Core、Native、Upstream、Console均需实际提交Check readiness、等待结果并与Activity核对。任务COMPLETED不等于环境READY。Upstream已有镜像时会运行临时容器版本探测，但不pull/build。

源码/文档参考（相对项目根）：`web_console/static/index.html:118`; `web_console/static/app.js:1238`; `web_console/dependencies.py:91`; `toolchains/manager.py:443`。

### F-DEP-02

**依赖证据、详情、轮询和profile隔离**

范围：enabled。真实job ID、日志、events、metadata和各项检查应对应；无证据不能冒充通过。

源码/文档参考（相对项目根）：`web_console/static/app.js:1067`; `web_console/static/app.js:1231`; `web_console/static/app.js:1262`; `web_console/static/app.js:1293`; `web_console/static/app.js:578`。

### F-DEP-03

**All readiness、父任务与单项证据继承**

范围：enabled。服务advertise capability时可达；一个父Activity，四项readiness与operation独立，全部实际READY才aggregate READY。

源码/文档参考（相对项目根）：`docs/ALL_DEPENDENCIES.md:3`; `docs/ALL_DEPENDENCIES.md:24`; `web_console/static/app.js:1090`; `web_console/static/app.js:1192`; `web_console/dependencies.py:205`。

### F-DEP-04

**安装准入、外部环境保护与忙碌拒绝**

范围：enabled。只验证真实证据驱动的允许/禁用状态不能替代实际安装。Console不在UI安装；外部/无独占所有权和忙碌条件需真实形成。

源码/文档参考（相对项目根）：`web_console/static/app.js:1210`; `web_console/dependencies.py:63`; `web_console/dependencies.py:95`; `web_console/dependencies.py:188`。

### F-DEP-05

**Core或Native实际受管安装**

范围：conditional。预留真实安装后检用例；当前仅文档，未经后续明确授权不得执行或为测试刻意破坏已有环境。

源码/文档参考（相对项目根）：`web_console/static/app.js:1321`; `web_console/static/app.js:1332`; `web_console/dependencies.py:122`。

### F-DEP-06

**All实际安装**

范围：conditional。All安装可能触发Upstream镜像pull或源码build，UI没有按profile排除入口。用户限制Upstream不构建，当前阻断该执行；不能作为已覆盖。

源码/文档参考（相对项目根）：`docs/ALL_DEPENDENCIES.md:13`; `web_console/dependencies.py:205`; `toolchains/manager.py:382`。

### F-DEP-07

**清理确认、Cancel、Escape与过期证据保护**

范围：enabled。真实清理准入仅Core/Native，要求完整新鲜readiness、独占所有权、精确目标和框架idle。Cancel/Escape只关闭对话框；确认后才提交清理。

源码/文档参考（相对项目根）：`web_console/static/index.html:121`; `web_console/static/app.js:1114`; `web_console/static/app.js:1495`。

### F-DEP-08

**实际确认清理与后检**

范围：conditional。预留破坏性操作；当前不可执行。取消对话框通过不能代替目标实际删除、preserved事实和恢复验证。

源码/文档参考（相对项目根）：`web_console/static/app.js:1149`; `web_console/static/app.js:1334`; `web_console/static/index.html:121`。

### F-DEP-09

**依赖并发、重复提交和真实取消**

范围：conditional。需要真实可观察活动窗口；任务过快完成、无并发前置时记录BLOCKED/未观察，禁止延迟注入或伪造结果。

源码/文档参考（相对项目根）：`web_console/static/app.js:1114`; `web_console/static/app.js:1214`; `web_console/static/app.js:1340`; `web_console/static/app.js:616`; `web_console/static/app.js:656`; `docs/ALL_DEPENDENCIES.md:24`。

### F-DEP-10

**旧服务All capability门控**

范围：conditional。仅已有真实旧服务可复用；不得本次改服务、删除feature字段或解除DOM门控来构造。

源码/文档参考（相对项目根）：`docs/ALL_DEPENDENCIES.md:34`; `web_console/static/app.js:180`; `web_console/static/app.js:1321`。

### F-REC-01

**真实session连接和服务版本**

范围：enabled。通过正常页面加载观察连接、版本和数据；不读取或输出session token。

源码/文档参考（相对项目根）：`web_console/static/app.js:173`; `web_console/static/app.js:193`; `web_console/static/app.js:1510`。

### F-REC-02

**真实断线和恢复**

范围：conditional。只接受真实连接失败条件。可另行允许浏览器正常UI切换Offline；不伪造HTTP状态或通过脚本替换fetch。精确403自动重试不保证可通过允许UI形成。

源码/文档参考（相对项目根）：`web_console/static/app.js:204`; `web_console/static/app.js:1241`; `web_console/static/app.js:1446`。

### F-REC-03

**页面前后台切换后的更新**

范围：enabled。轮询在document.hidden时暂停；回前台应重新更新真实任务，不创建重复任务。

源码/文档参考（相对项目根）：`web_console/static/app.js:1446`; `web_console/static/app.js:1508`。

### F-LIFE-01

**Stop console service与独立worker生命周期**

范围：conditional。必须作为最后维护窗口用例，已有恢复途径且另行授权才可执行。当前不停止或启动服务；仅看按钮不能算通过。

源码/文档参考（相对项目根）：`web_console/static/index.html:127`; `web_console/static/app.js:1507`。

### F-DB-01

**默认关闭数据库的可见性和路由门控**

范围：enabled。默认数据库UI隐藏，#database回Run，报告来源隐藏Test database；不检查已有连接或凭据。

源码/文档参考（相对项目根）：`web_console/settings.py:12`; `web_console/static/index.html:24`; `web_console/static/index.html:80`; `web_console/static/app.js:180`; `web_console/static/app.js:250`; `docs/DATABASE_FEATURE.md:3`。

### F-DB-02

**隐藏数据库完整连接、同步和history功能**

范围：disabled。未列为当前可见UI验收。连接测试、保存、credential store、同步、history和restore仍是完整产品范围缺口；当前没有正常UI可达入口，不通过API或解除hidden补测。后续独立授权feature-on隔离环境后才另建原子用例。

源码/文档参考（相对项目根）：`docs/DATABASE_FEATURE.md:14`; `web_console/static/index.html:123`; `web_console/static/app.js:1354`。

### F-DEP-11

**Upstream实际预置镜像安装**

范围：conditional。当前不可执行。未来批次授权覆盖安装且暂缓明确解除后，仅在既有受信预置digest镜像pull模式可证实且不构建源码时执行；若只能build或无法从允许来源确定模式，则BLOCKED。

源码/文档参考（相对项目根）：`toolchains/manager.py:382`; `toolchains/manager.py:601`; `web_console/dependencies.py:196`。

### F-DEP-12

**真实安装失败的诊断与后检**

范围：conditional。使用获准受管目标上真实发生的网络、下载或工具故障，不伪造后端失败。若没有自然故障条件则BLOCKED。检查失败事实、部分变更后的实际readiness及重复提交控制。

源码/文档参考（相对项目根）：`web_console/static/app.js:1244`; `web_console/static/app.js:1247`; `web_console/dependencies.py:231`。

## 当前证据缺口

- 所有 UI 功能尚未在本批次执行；历史软件和实机记录不填充本矩阵。
- 真实安装、清理、All install、双板、断连故障、服务停止和隐藏数据库需各自前置；不以控件可见或禁用替代成功执行。
- Upstream 安装/构建仍暂缓；其相关条件用例保留，不从总清单删除。
- 无正常 UI 入口的内部防御分支、后台无副作用属性、代码行/函数覆盖不由此矩阵保证。
- 100% 设计映射不能等同于全部可能行为或所有后端分支覆盖。
