# 完整 UI 用例：运行、Activity 与 Reports

文档 ID：`UI-CASES-RUN-REPORTS`。Schema：1.0。

由对应 JSON 生成；每例当前均为 NOT_RUN。用例中的操作和预期是未来执行规范，不是已观察结果。
参数化变体须逐项记录；条件未满足时按限制项登记 BLOCKED，不算通过。参见 [统一标准](TEST_CASE_STANDARD.md)。

| ID | 标题 | 优先级 | 套件 | 类型 |
| --- | --- | --- | --- | --- |
| [UI-RUN-001](#ui-run-001) | 组勾选与摘要按实际目录计数 | P1 | Smoke | positive |
| [UI-RUN-002](#ui-run-002) | Group numbers合法输入、Enter与去重 | P1 | Core | positive, boundary |
| [UI-RUN-003](#ui-run-003) | Group numbers格式错误不破坏已选集合 | P1 | Core | negative |
| [UI-RUN-004](#ui-run-004) | 不存在的组号被拒绝 | P1 | Core | negative |
| [UI-RUN-005](#ui-run-005) | 三种Test source与计划文案一致 | P1 | Smoke | positive |
| [UI-RUN-006](#ui-run-006) | 运行目标选择独立于设备检视 | P1 | Core | positive |
| [UI-RUN-007](#ui-run-007) | Scan移除已消失目标与空设备状态 | P1 | Extended | recovery, negative |
| [UI-RUN-008](#ui-run-008) | Samples边界接受与可见配置传值核对 | P1 | Core | positive, boundary |
| [UI-RUN-009](#ui-run-009) | Samples per case非法值阻止提交 | P1 | Core | negative, boundary |
| [UI-RUN-010](#ui-run-010) | Reconnect整数边界与非法值 | P1 | Core | positive, negative, boundary |
| [UI-RUN-011](#ui-run-011) | Native无组选择阻止提交 | P1 | Core | negative |
| [UI-RUN-012](#ui-run-012) | Native无目标阻止提交 | P1 | Smoke | negative |
| [UI-RUN-013](#ui-run-013) | Native未注册目标被明确阻止 | P1 | Extended | negative |
| [UI-RUN-014](#ui-run-014) | Uploaded asset未选择资产阻止提交 | P1 | Core | negative |
| [UI-RUN-015](#ui-run-015) | 硬件资产无板目标阻止提交 | P1 | Extended | negative |
| [UI-RUN-016](#ui-run-016) | Offline self-test任务到报告闭环 | P0 | Smoke | positive |
| [UI-RUN-017](#ui-run-017) | Host PASS资产真实执行与独立值核对 | P0 | Core | positive |
| [UI-RUN-018](#ui-run-018) | Host负预期产生FAIL并保留其它观察 | P0 | Core | negative |
| [UI-RUN-019](#ui-run-019) | Host显式error产生ERROR | P0 | Core | negative |
| [UI-RUN-020](#ui-run-020) | Native单板实际构建烧录与每case统计 | P0 | Extended | positive |
| [UI-RUN-021](#ui-run-021) | Native两板Serial顺序与结果隔离 | P1 | Extended | positive |
| [UI-RUN-022](#ui-run-022) | Native两板Parallel独立执行 | P1 | Extended | positive |
| [UI-RUN-023](#ui-run-023) | 真实Native NOT_READY阻止硬件成功 | P1 | Extended | negative |
| [UI-RUN-024](#ui-run-024) | 实际断联保留中断证据与有限恢复 | P1 | Extended | recovery, negative |
| [UI-RUN-025](#ui-run-025) | 浏览器短暂离线不重复提交后台任务 | P1 | Extended | recovery |
| [UI-RUN-026](#ui-run-026) | Automatic restart保持禁用且帮助准确 | P1 | Smoke | negative, accessibility |
| [UI-ACT-001](#ui-act-001) | Latest activities最新五项与跳转 | P1 | Smoke | positive, accessibility |
| [UI-ACT-002](#ui-act-002) | Activity各单一筛选精确匹配集合 | P1 | Core | positive |
| [UI-ACT-003](#ui-act-003) | Activity组合筛选取交集 | P1 | Core | positive, negative |
| [UI-ACT-004](#ui-act-004) | Search jobs完整ID、大小写与空白 | P1 | Smoke | positive, negative |
| [UI-ACT-005](#ui-act-005) | Clear filters复位所有条件 | P1 | Core | positive |
| [UI-ACT-006](#ui-act-006) | 无匹配筛选不篡改已选任务详情 | P2 | Core | negative |
| [UI-ACT-007](#ui-act-007) | 切换Job details与报告关联不串台 | P1 | Core | positive |
| [UI-ACT-008](#ui-act-008) | 当前进度区分真实总数与不确定阶段 | P1 | Core | positive, boundary |
| [UI-ACT-009](#ui-act-009) | Event history增量显示与滚动跟随 | P1 | Core | positive, recovery, accessibility |
| [UI-ACT-010](#ui-act-010) | 浏览器刷新后任务和事件持续可读 | P1 | Smoke | recovery |
| [UI-ACT-011](#ui-act-011) | Host Request cancellation真实终态与已有证据 | P0 | Core | negative, recovery |
| [UI-ACT-012](#ui-act-012) | Native取消在真实安全边界确认 | P1 | Extended | recovery |
| [UI-ACT-013](#ui-act-013) | Clear jobs对话框Cancel与Escape无隐藏 | P1 | Core | negative, accessibility |
| [UI-ACT-014](#ui-act-014) | Clear jobs确认仅隐藏批准且仍结束的快照 | P1 | Core | positive, recovery |
| [UI-ACT-015](#ui-act-015) | 隐藏偏好持久化及Clear filters不恢复隐藏ID | P1 | Core | positive, recovery |
| [UI-ACT-016](#ui-act-016) | 真实浏览器存储不可用时Session only | P2 | Extended | negative, recovery |
| [UI-REP-001](#ui-rep-001) | 报告库列、显示名与真实开始时间 | P1 | Smoke | positive, negative |
| [UI-REP-002](#ui-rep-002) | 报告库各单一筛选匹配元数据集合 | P1 | Core | positive |
| [UI-REP-003](#ui-rep-003) | 报告库搜索与多条件交集 | P1 | Core | positive, negative |
| [UI-REP-004](#ui-rep-004) | 库Clear filters及无匹配恢复 | P1 | Core | positive, negative |
| [UI-REP-005](#ui-rep-005) | Load older reports扩展搜索边界 | P1 | Extended | positive, boundary |
| [UI-REP-006](#ui-rep-006) | 报告名开关、Close report与焦点恢复 | P1 | Smoke | positive, accessibility |
| [UI-REP-007](#ui-rep-007) | 快速切换报告不残留旧内容 | P1 | Core | recovery |
| [UI-REP-008](#ui-rep-008) | 报告摘要和原始case集合一致 | P0 | Core | positive |
| [UI-REP-009](#ui-rep-009) | 用例Board、Instruction、Outcome单筛选 | P1 | Core | positive |
| [UI-REP-010](#ui-rep-010) | 用例组合搜索与清除复位分页 | P1 | Core | positive, negative |
| [UI-REP-011](#ui-rep-011) | Failed test cases only只选择FAIL | P0 | Smoke | positive, negative |
| [UI-REP-012](#ui-rep-012) | 0、1、100、101与205条分页边界 | P1 | Core | positive, boundary |
| [UI-REP-013](#ui-rep-013) | Detail展开原始单行与安全文本 | P1 | Core | positive, accessibility |
| [UI-REP-014](#ui-rep-014) | cycles与ns计时单位及缺失值 | P1 | Core | positive, boundary |
| [UI-REP-015](#ui-rep-015) | 超过JavaScript安全范围的整数精确显示 | P0 | Core | positive, boundary |
| [UI-REP-016](#ui-rep-016) | 部分恢复和非硬件声明准确 | P1 | Core | positive, negative |
| [UI-IO-001](#ui-io-001) | Export菜单键盘、关闭与焦点 | P1 | Smoke | positive, accessibility |
| [UI-IO-002](#ui-io-002) | CSV实际下载的完整typed内容 | P0 | Smoke | positive, boundary |
| [UI-IO-003](#ui-io-003) | HTML实际下载并保留完整观察 | P1 | Core | positive |
| [UI-IO-004](#ui-io-004) | PDF真实下载及摘要可读性 | P1 | Core | positive, boundary |
| [UI-IO-005](#ui-io-005) | 界面过滤不改变导出完整报告范围 | P1 | Core | positive |
| [UI-IO-006](#ui-io-006) | 导出CSV在空目标历史中的真实恢复 | P0 | Core | positive, recovery |
| [UI-IO-007](#ui-io-007) | 同run同证据重复导入幂等 | P0 | Core | positive |
| [UI-IO-008](#ui-io-008) | 同ID不同合法body冲突不覆盖 | P0 | Core | negative |
| [UI-IO-009](#ui-io-009) | Legacy部分恢复与原字符保留 | P1 | Core | positive, negative |
| [UI-IO-010](#ui-io-010) | 空、坏编码、NUL、CSV结构和版本拒绝 | P1 | Core | negative, boundary |
| [UI-IO-011](#ui-io-011) | payload checksum损坏独立拒绝 | P0 | Core | negative |
| [UI-IO-012](#ui-io-012) | 恰64MiB合法CSV输入边界 | P2 | Extended | positive, boundary |
| [UI-IO-013](#ui-io-013) | 64MiB加1字节被拒绝 | P1 | Extended | negative, boundary |
| [UI-IO-014](#ui-io-014) | 取消文件选择及同文件失败后可重试 | P1 | Core | negative, recovery |
| [UI-IO-015](#ui-io-015) | 真实浏览器离线导出失败与恢复 | P1 | Extended | negative, recovery |
| [UI-IO-016](#ui-io-016) | 下载HTML的搜索、组合筛选、分页与Detail | P1 | Core | positive, negative, boundary, accessibility |
| [UI-IO-017](#ui-io-017) | CSV展示防公式与canonical typed值无损 | P1 | Core | positive, negative, boundary |

## UI-RUN-001

**组勾选与摘要按实际目录计数**

修订：1；优先级：P1；套件：Smoke；类型：positive；状态：NOT_RUN。

功能：[F-RUN-01](COVERAGE_MATRIX.md#f-run-01)。数据：[TD-RUN-01](TEST_DATA.md#td-run-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 目录已加载且至少2组。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在Run tests点Clear，勾选G1、G2。 | 组卡勾选对应G1/G2；SELECTED GROUPS=2；CATALOG CASES=K1+K2。 | 目录清单、两组卡及摘要同屏截图。 |
| 2 | 取消G1，再点Select all。 | 先只剩G2及K2；Select all后选中实际N组，Cases=sum(K_i)。 | 两次选择集合与算术核对表。 |
| 3 | 再点Clear。 | 所有组取消，SELECTED GROUPS和CATALOG CASES均0。 | Clear后截图。 |

### 后置条件

- 没有提交任务。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-RUN-002

**Group numbers合法输入、Enter与去重**

修订：1；优先级：P1；套件：Core；类型：positive, boundary；状态：NOT_RUN。

功能：[F-RUN-01](COVERAGE_MATRIX.md#f-run-01)。数据：[TD-RUN-01](TEST_DATA.md#td-run-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 至少有G1/G2。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 输入G1号、空格、G2号、重复G1号，以逗号分隔，点Apply。 | 只选G1/G2各一次；输入栏标准化为当前目录顺序；摘要准确。 | 原输入文本、选择集合及摘要。 |
| 2 | 给G1数字补前导零后在输入栏按Enter。 | 仍映射同一G1；不新增虚构组、不提交任务。 | 输入与标准化结果截图。 |
| 3 | 输入空白并Apply。 | 选择集合变空；无格式错误。 | 空选择及零摘要截图。 |

### 后置条件

- 任务列表不因Apply/Enter新增。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-RUN-003

**Group numbers格式错误不破坏已选集合**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-RUN-01](COVERAGE_MATRIX.md#f-run-01)。数据：[TD-RUN-01](TEST_DATA.md#td-run-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- G1已选，保存选择和数量。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 逐项输入负数、小数、分号分隔、尾逗号；每项点Apply。 | 每项显示逗号分隔数字的明确错误；G1勾选及摘要仍为原集合。 | 输入变体、错误文案和原集合逐项截图。 |
| 2 | 在最后一项非法输入上按Enter。 | 同样报错，不提交任务。 | Enter后的错误和Activity基线。 |
| 3 | 改为合法G1号并Apply。 | 错误消失且选择可继续正常修改。 | 恢复截图。 |

### 后置条件

- 未创建运行任务。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-RUN-004

**不存在的组号被拒绝**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-RUN-01](COVERAGE_MATRIX.md#f-run-01)。数据：[TD-RUN-01](TEST_DATA.md#td-run-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 已确定U不在当前目录；G1已选。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 输入G1号加U并Apply。 | 显示Unknown group number及U；原勾选G1未被部分替换。 | 目录与错误截图。 |
| 2 | 只输入U并按Enter。 | 仍拒绝并保持原集合；无目录外组卡。 | 输入/错误/选择核对。 |
| 3 | 重新Apply合法G1号。 | 恢复正常，错误清除。 | 恢复结果。 |

### 后置条件

- 没有运行副作用。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-RUN-005

**三种Test source与计划文案一致**

修订：1；优先级：P1；套件：Smoke；类型：positive；状态：NOT_RUN。

功能：[F-RUN-02](COVERAGE_MATRIX.md#f-run-02)。数据：[TD-RUN-04](TEST_DATA.md#td-run-04), [TD-RUN-09](TEST_DATA.md#td-run-09)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- host资产已上传；硬件资产存在时才核对硬件子分支。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择Native，再切Offline console self-test。 | Native为Build, flash & run；Offline为Start offline self-test，说明不验证真实硬件，资产字段隐藏。 | 两种模式的按钮、预览、帮助截图。 |
| 2 | 切Uploaded test asset，先选host资产。 | 资产字段出现，按钮Run uploaded asset，预览说明host不使用板选择。 | 资产ID及预览截图。 |
| 3 | 若有硬件资产选择它，再切回Native。 | 硬件资产文案说明build/flash并显示板数；切回Native隐藏资产字段且恢复Native文案。 | 各阶段截图；硬件分支无数据则单独记BLOCKED。 |

### 后置条件

- 只切模式，没有点击开始。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-RUN-006

**运行目标选择独立于设备检视**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-RUN-03](COVERAGE_MATRIX.md#f-run-03)。数据：[TD-RUN-03](TEST_DATA.md#td-run-03)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 两块可枚举测试板存在；本例不启动运行。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | Run tests勾选A、B，再取消B。 | SELECTED BOARDS从2变1，预览与A端口一致。 | 选择/端口/摘要截图。 |
| 2 | 到Devices & models在Connected device选B检视，再返回Run tests。 | 检视不把B自动变成执行目标；A仍是唯一目标。 | 检视下拉与返回后选择截图。 |
| 3 | 取消A。 | 目标数0；没有注册或执行动作。 | 零目标截图。 |

### 后置条件

- 没有烧录或新任务。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 需要真实两板；不可用伪造DOM目标替代。

## UI-RUN-007

**Scan移除已消失目标与空设备状态**

修订：1；优先级：P1；套件：Extended；类型：recovery, negative；状态：NOT_RUN。

功能：[F-RUN-03](COVERAGE_MATRIX.md#f-run-03)。数据：[TD-RUN-02](TEST_DATA.md#td-run-02)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 测试板无活动任务；允许物理拔插；只断开专用板。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 勾选A并记录目标数和端口，拔掉A后点Run tests的Scan。 | 当前扫描不继续沿用A；A勾选被移除；若没有其它设备则显示No devices detected和0目标。 | 拔插时点、Scan后列表与摘要。 |
| 2 | 接回同一A并再Scan。 | A按真实当前身份出现；不会未经用户选择自行恢复执行勾选。 | 连接标签与端口/选择截图。 |
| 3 | 重新手动选择A。 | 目标数按当前列表正确更新。 | 重新选择证据。 |

### 后置条件

- 没有任何任务运行或固件更改。

### 清理与数据保留

- 恢复物理连接，通过UI取消本例选择。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 若其它设备存在，断言只针对A，不伪造空列表。

## UI-RUN-008

**Samples边界接受与可见配置传值核对**

修订：1；优先级：P1；套件：Core；类型：positive, boundary；状态：NOT_RUN。

功能：[F-RUN-04](COVERAGE_MATRIX.md#f-run-04), [F-RUN-05](COVERAGE_MATRIX.md#f-run-05)。数据：[TD-RUN-01](TEST_DATA.md#td-run-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 离线模式获准创建2个测试任务；选G1。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | Samples设1、Reconnect设0，提交Offline console self-test。 | 新增独立任务，运行页无Samples范围错误。 | 提交前配置及新job ID。 |
| 2 | 返回Run tests，Samples设10000再提交离线任务。 | 第二个独立任务被接受；无范围拒绝。 | 第二配置及job ID。 |
| 3 | 查看两任务关联报告原始配置；若该模式未保存此参数则记录可观察范围。 | 控件接受1/10000与任务创建可分别验收；仅当可见原始配置明确timing_repeats分别为1/10000时才判传值核对通过。若Activity/报告不暴露该字段，此步骤记BLOCKED，不能把任务接受当作传值已验证；也不宣称离线实际采样10000次。 | 报告原始配置或字段缺失记录。 |

### 后置条件

- 新增2个离线任务及可能报告，均明确非硬件。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 参数边界接受不等于Native计时重复数已实测；实际采样另见UI-RUN-020。

## UI-RUN-009

**Samples per case非法值阻止提交**

修订：1；优先级：P1；套件：Core；类型：negative, boundary；状态：NOT_RUN。

功能：[F-RUN-04](COVERAGE_MATRIX.md#f-run-04)。数据：[TD-RUN-01](TEST_DATA.md#td-run-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- Offline模式；记录Activity任务基线。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 逐项输入0、10001、1.5、空值，每项点Start offline self-test。 | 每项均显示1到10000整数错误；没有新job。 | 每输入值、toast、前后任务基线。 |
| 2 | 如浏览器原生number控件拒绝某项键入，记录控件拒绝而不改DOM。 | 原生拒绝有据；不得宣称已覆盖不可输入的后端路径。 | 控件实际值截图。 |
| 3 | 恢复100但不提交。 | 输入恢复，无新任务。 | 恢复配置。 |

### 后置条件

- 任务集合不变。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-RUN-010

**Reconnect整数边界与非法值**

修订：1；优先级：P1；套件：Core；类型：positive, negative, boundary；状态：NOT_RUN。

功能：[F-RUN-04](COVERAGE_MATRIX.md#f-run-04)。数据：[TD-RUN-01](TEST_DATA.md#td-run-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- Offline模式可创建2个边界测试任务；Samples=1。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 分别设Reconnect为0和10并各提交一次离线任务，记录ID。 | 两边界均接受；不承诺实际发生重连。 | 配置和2个job ID，记录的request字段。 |
| 2 | 分别设-1、11、0.5并尝试提交。 | 每项提示0到10整数限制，没有第三个新任务。 | 各输入/错误和任务ID集合。 |
| 3 | 清空Reconnect并记录当前行为，再恢复3。 | 当前Number('')按0处理，应记录为接受0的现有行为；如提交则记录新增任务，不写成必须拒绝。 | 空值行为、真实任务差异及恢复截图。 |

### 后置条件

- 仅合法0/10及可能空值分支创建测试任务。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-RUN-011

**Native无组选择阻止提交**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-RUN-04](COVERAGE_MATRIX.md#f-run-04)。数据：[TD-RUN-01](TEST_DATA.md#td-run-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- Native模式；目录已加载。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 点Clear确保无组；保留任意当前板选择但不新增注册。 | 组数0。 | 零组截图。 |
| 2 | 点Build, flash & run。 | 显示Select at least one instruction group；没有新任务。 | 错误文案及前后job ID集合。 |
| 3 | 选G1但不再点击开始。 | 能恢复有效选择，不发生运行。 | 恢复选择截图。 |

### 后置条件

- 没有构建、烧录或job创建。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-RUN-012

**Native无目标阻止提交**

修订：1；优先级：P1；套件：Smoke；类型：negative；状态：NOT_RUN。

功能：[F-RUN-04](COVERAGE_MATRIX.md#f-run-04)。数据：[TD-RUN-01](TEST_DATA.md#td-run-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- Native；已选G1。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 取消所有执行目标，Samples=1、Reconnect=0。 | 目标数0，预览无板。 | 完整配置截图。 |
| 2 | 点Build, flash & run。 | 显示Select at least one connected board；无新任务。 | 错误与前后任务ID集合。 |
| 3 | 离开页面返回核对没有误提交。 | Activity未增加本例任务。 | Activity列表证据。 |

### 后置条件

- 没有硬件动作。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-RUN-013

**Native未注册目标被明确阻止**

修订：1；优先级：P1；套件：Extended；类型：negative；状态：NOT_RUN。

功能：[F-RUN-04](COVERAGE_MATRIX.md#f-run-04)。数据：[TD-RUN-01](TEST_DATA.md#td-run-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 真实未确认model profile的测试设备可枚举；不解除既有注册制造条件。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选G1及真实无profile设备。 | 列表显示该设备实际未注册识别状态。 | 设备状态、端口与选择截图。 |
| 2 | 点Build, flash & run。 | 提示先在Devices确认model profile；没有运行任务。 | 错误及job基线。 |
| 3 | 仅取消目标，不为本用例确认注册。 | 目标0，历史注册未修改。 | 结束配置。 |

### 后置条件

- 没有烧录或注册写入。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 没有天然未注册设备时BLOCKED；禁止删用户注册或伪造profile缺失。

## UI-RUN-014

**Uploaded asset未选择资产阻止提交**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-RUN-04](COVERAGE_MATRIX.md#f-run-04)。数据：无独立 fixture。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- Uploaded test asset模式；Samples/ Reconnect有效。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 资产下拉保持Choose an uploaded asset，记录任务基线。 | 未选择asset ID。 | 配置及基线。 |
| 2 | 点Run uploaded asset。 | 显示Choose an uploaded test asset；没有新job。 | 错误文案与任务集合。 |
| 3 | 选择已存在资产但不运行。 | 预览正常更新；未自动执行。 | 资产选择后的预览。 |

### 后置条件

- 无代码执行。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-RUN-015

**硬件资产无板目标阻止提交**

修订：1；优先级：P1；套件：Extended；类型：negative；状态：NOT_RUN。

功能：[F-RUN-04](COVERAGE_MATRIX.md#f-run-04), [F-RUN-07](COVERAGE_MATRIX.md#f-run-07)。数据：[TD-RUN-09](TEST_DATA.md#td-run-09)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 已上传合法esp-idf-serial资产；所有板取消选择。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | Uploaded test asset选硬件资产。 | 按钮Build, flash & run，预览明确将构建/烧录。 | 资产ID、类型与预览。 |
| 2 | 点开始。 | 提示选择connected target并说明build/flash；无新job。 | 错误及任务ID基线。 |
| 3 | 取消资产选择。 | 本例未发生烧录。 | 最终选择与Activity截图。 |

### 后置条件

- 没有硬件执行。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-RUN-016

**Offline self-test任务到报告闭环**

修订：1；优先级：P0；套件：Smoke；类型：positive；状态：NOT_RUN。

功能：[F-RUN-05](COVERAGE_MATRIX.md#f-run-05)。数据：[TD-RUN-01](TEST_DATA.md#td-run-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 获准新增离线测试任务。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选Offline console self-test、Samples=1并开始。 | 提交后到Activity且有唯一新job ID，不只显示toast。 | 提交配置、job ID和页面导航。 |
| 2 | 跟随该job到真实终态，记录阶段、事件、错误与report入口。 | 终态与事件一致；有执行结果时可打开对应报告。 | 终态、关键事件及report ID。 |
| 3 | 点Inspect result report并查看原始证据。 | 报告对应该job且非硬件；verification_scope按记录为offline_fixture；数量与实际case集合一致。 | 报告摘要、来源、scope和完整case核对表。 |

### 后置条件

- 新增离线job/report被保留。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-RUN-017

**Host PASS资产真实执行与独立值核对**

修订：1；优先级：P0；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-RUN-07](COVERAGE_MATRIX.md#f-run-07)。数据：[TD-RUN-04](TEST_DATA.md#td-run-04)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 可信PASS资产已上传；允许执行该代码。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | Uploaded test asset选PASS资产；即使板被选择也记录host预览，再点击Run uploaded asset。 | 创建一个host资产任务，未将板选择当硬件执行目标。 | asset ID、配置、新job ID。 |
| 2 | 等待真实终态并从该job打开报告。 | 该资产正常执行，具有2条实际case。 | 终态、report ID与case ID集合。 |
| 3 | 逐例查看Detail及原始证据。 | sum-positive expected/actual=5，sum-negative=-5，两条PASS；host非硬件；配置关联正确资产。 | 两条case证据、非硬件标记和配置。 |

### 后置条件

- 保留host运行及报告。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-RUN-018

**Host负预期产生FAIL并保留其它观察**

修订：1；优先级：P0；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-RUN-07](COVERAGE_MATRIX.md#f-run-07)。数据：[TD-RUN-05](TEST_DATA.md#td-run-05)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 可信FAIL资产已上传；允许执行。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 通过Run tests实际提交FAIL资产并记录新job ID。 | 进入Activity，实际执行资产。 | 提交配置与ID。 |
| 2 | 到终态打开关联报告。 | 显示失败证据，2条case均保留，不因普通不匹配丢掉其它用例。 | 终态和case集合。 |
| 3 | 核对两条Detail。 | 第一条PASS actual=5；第二条FAIL expected=999/actual=-5；不是ERROR或全部PASS。 | 独立oracle与逐条字段核对。 |

### 后置条件

- 失败报告保留，不删除负样本。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-RUN-019

**Host显式error产生ERROR**

修订：1；优先级：P0；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-RUN-07](COVERAGE_MATRIX.md#f-run-07)。数据：[TD-RUN-06](TEST_DATA.md#td-run-06)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 可信ERROR资产已上传；允许执行。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 实际提交ERROR资产，跟随其job。 | 有新任务和真实运行阶段。 | asset/job IDs及事件。 |
| 2 | 终态打开报告并找sum-negative。 | 该case为ERROR，保留UI_FIXTURE_EXPECTED_ERROR。 | 状态及error文本。 |
| 3 | 核对sum-positive和计数。 | 首条PASS=5被保留；ERROR不作为FAIL/PASS，摘要与两条集合相符。 | 两条Detail与摘要。 |

### 后置条件

- 错误证据保留。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-RUN-020

**Native单板实际构建烧录与每case统计**

修订：1；优先级：P0；套件：Extended；类型：positive；状态：NOT_RUN。

功能：[F-RUN-06](COVERAGE_MATRIX.md#f-run-06)。数据：[TD-RUN-01](TEST_DATA.md#td-run-01), [TD-RUN-02](TEST_DATA.md#td-run-02)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 用户明确允许覆盖A固件；Native READY；独立expected清单可用。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | Native只选A/G1，Samples=3、Serial、Reconnect=0；核对计划后点Build, flash & run。 | 创建明确对应A/G1的真实任务；预览已揭示烧录。 | 物理/端口映射、提交配置和job ID。 |
| 2 | 跟随READY环境、board preparation、build/flash/execute阶段到实际终态。 | 环境READY先于板准备；失败显示真实范围与原因；成功必须有真实阶段证据。 | 阶段、事件、错误及板标签记录。 |
| 3 | 从job打开报告，逐case对照独立expected并核对sample_count/units/目标。 | K1集合、每板每case3个已记录样本及统计可核对；缺失/未运行不PASS；报告不改变公共model-rule状态。 | 完整集合/数值核对、原始build/flash/identity和timing证据。 |

### 后置条件

- 板固件已可能更改；真实任务和报告保留。

### 清理与数据保留

- 保留板当前固件及证据；仅经另行授权恢复旧固件，不在本用例自动恢复。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 无实机/独立oracle/烧录授权时BLOCKED；离线或synthetic报告不能补此覆盖。

## UI-RUN-021

**Native两板Serial顺序与结果隔离**

修订：1；优先级：P1；套件：Extended；类型：positive；状态：NOT_RUN。

功能：[F-RUN-06](COVERAGE_MATRIX.md#f-run-06)。数据：[TD-RUN-03](TEST_DATA.md#td-run-03)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 两板均允许烧录；无资源占用。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | Native选A/B/G1、Samples=1、Parallel boards关；提交。 | 预览Serial，任务明确两板。 | 配置、端口与job ID。 |
| 2 | 观察各子目标阶段及事件时间。 | 按Serial执行；不能把两板同时运行误标为串行；有可核对阶段先后证据。 | 每板阶段时间序列。 |
| 3 | 打开报告按Board逐板核对。 | A/B各自case集合及状态不串台，合计不遗漏、不重复，样本按每板记录。 | 两板集合与独立oracle。 |

### 后置条件

- 两板固件可能更改；保留全部结果。

### 清理与数据保留

- 保留硬件及结果；结束后仅取消页面选择。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 时间证据不足以判断先后则该断言BLOCKED，不以UI开关状态证明串行。

## UI-RUN-022

**Native两板Parallel独立执行**

修订：1；优先级：P1；套件：Extended；类型：positive；状态：NOT_RUN。

功能：[F-RUN-06](COVERAGE_MATRIX.md#f-run-06)。数据：[TD-RUN-03](TEST_DATA.md#td-run-03)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 两板独立且获准烧录；允许并发。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 同一A/B/G1开启Parallel boards并提交。 | 摘要Parallel，真实任务对应两板。 | 开关、配置和job ID。 |
| 2 | 观察独立子目标进度和事件时间。 | 在系统有能力并发时有真实阶段重叠；一板状态不覆盖另一板。 | 每板ID/进度/时间重叠证据。 |
| 3 | 报告按板比对case集合、sample及错误。 | 每板独立K1观察；没有混用actual/样本或漏板。 | 两板逐case核对表。 |

### 后置条件

- 生成并行硬件任务与报告。

### 清理与数据保留

- 保留证据；不私下清理固件/构建目录。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 若不能由可见时间确定并发，只报告UI提交Parallel且结果隔离，不宣称后台并发已证明。

## UI-RUN-023

**真实Native NOT_READY阻止硬件成功**

修订：1；优先级：P1；套件：Extended；类型：negative；状态：NOT_RUN。

功能：[F-RUN-06](COVERAGE_MATRIX.md#f-run-06)。数据：[TD-RUN-02](TEST_DATA.md#td-run-02)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 当前环境天然Native NOT_READY且已获准试提交；不卸载SDK来造故障。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 记录Dependencies中真实NOT_READY证据，Native选择A/G1。 | 当前缺失工具/路径的证据清晰。 | readiness及选板配置。 |
| 2 | 点Build, flash & run并查看该提交结果。 | 输入合法后仍由实际后端环境检查拒绝/阻断，显示原因，不出现虚构硬件PASS。 | 错误或blocked job ID及环境阶段。 |
| 3 | 核对Activity与可能报告。 | 若创建任务，真实终态和保留原因一致；没有成功flash事件或伪造已执行case。 | 事件与报告核对。 |

### 后置条件

- 不安装SDK、不删除依赖；可能新增阻断任务。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 当前SDK READY时BLOCKED，不能破坏环境制造NOT_READY；UI无flash事件不单独证明底层绝无硬件接触。

## UI-RUN-024

**实际断联保留中断证据与有限恢复**

修订：1；优先级：P1；套件：Extended；类型：recovery, negative；状态：NOT_RUN。

功能：[F-RUN-08](COVERAGE_MATRIX.md#f-run-08)。数据：[TD-RUN-03](TEST_DATA.md#td-run-03), [TD-RUN-09](TEST_DATA.md#td-run-09)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 明确允许对专用硬件做运行中断联；有稳定identity；另板可继续；有可观察串口阶段。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 对授权硬件资产或Native两板运行设置Reconnect=1；待A实际执行并记录观察后断开A。 | 显示真实断联与恢复尝试；B不被无故当成失败或停止。 | 断开时点、A/B事件与已记录case。 |
| 2 | 在有限窗口内接回同一A并等待真实终态。 | 身份重新确认，重试次数有界；不承诺原生runner任意case续跑；不得把中断未知case标PASS。 | identity/恢复次数/终态事件。 |
| 3 | 对照前后报告和原始证据。 | 既有观察保留，中断ERROR/NOT_RUN按实际记录；重连不伪称自动重启/重刷；B结果保留。 | 前后集合、错误、build/flash/serial事件。 |

### 后置条件

- 产生真实中断与恢复记录，固件可能已更改。

### 清理与数据保留

- 恢复物理连接；保留失败和中断记录。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 不能安全断联、没有稳定identity或UI无足够证据时BLOCKED；不得模拟serial/API；无额外flash事件不能单靠UI证明底层未重刷。

## UI-RUN-025

**浏览器短暂离线不重复提交后台任务**

修订：1；优先级：P1；套件：Extended；类型：recovery；状态：NOT_RUN。

功能：[F-RUN-08](COVERAGE_MATRIX.md#f-run-08)。数据：[TD-RUN-07](TEST_DATA.md#td-run-07)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 可信长host任务已运行；浏览器有正常UI可切网络Offline/Online；只影响该浏览器，不停服务器。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 记录长任务ID；通过浏览器正常网络设置切Offline并等待页面显示连接不可用。 | 连接状态降级；不误声称任务已停止，也不自动创建第二个run。 | 原job ID、Offline设置及连接提示。 |
| 2 | 通过相同浏览器设置恢复Online，等轮询恢复。 | 重新读取同一job并展示实际进展/终态；连接恢复。 | 前后同ID与恢复事件。 |
| 3 | 在Activity核对新增任务集合并打开结果。 | 只有最初提交的一个任务；报告/已记录事件延续。 | ID集合与report关联。 |

### 后置条件

- 后台长任务继续至实际终态；没有重复run。

### 清理与数据保留

- 恢复Online并关闭测试浏览器设置；保留任务。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 浏览器不提供正常UI网络设置时BLOCKED，不使用fetch monkeypatch/代理伪响应/停止用户服务。

## UI-RUN-026

**Automatic restart保持禁用且帮助准确**

修订：1；优先级：P1；套件：Smoke；类型：negative, accessibility；状态：NOT_RUN。

功能：[F-RUN-09](COVERAGE_MATRIX.md#f-run-09)。数据：无独立 fixture。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- Run tests已加载。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 用鼠标尝试点击Automatic restart开关，再用Tab遍历附近控件。 | 开关保持禁用且不启用；不能通过正常键盘操作打开。 | disabled外观、焦点顺序和开关状态。 |
| 2 | 打开Automatic restart帮助。 | 说明disabled、重连不restart/reflash；重要限制在页面可理解。 | 帮助文案截图。 |
| 3 | 不点击开始，切换Test source后再查看开关。 | 仍禁用，模式切换不出现隐藏的自动重启能力。 | 切模式前后状态。 |

### 后置条件

- 没有运行或重启动作。

### 清理与数据保留

- 通过UI还原本例选择/输入；保留任务、报告及下载证据，界面无删除能力时不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 不得修改DOM或直接提交auto_reset=true；当前没有可验收的自动重启功能。

## UI-ACT-001

**Latest activities最新五项与跳转**

修订：1；优先级：P1；套件：Smoke；类型：positive, accessibility；状态：NOT_RUN。

功能：[F-ACT-01](COVERAGE_MATRIX.md#f-act-01)。数据：[TD-ACT-01](TEST_DATA.md#td-act-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 至少6个已知真实任务；记录最新6个ID和时间。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在Run tests展开Latest activities并记录所有行。 | 最多展示最新5项，名称/类型、profile、时间和状态对应真实任务；不展示第6项。 | 五项ID对照清单及截图。 |
| 2 | 用Tab聚焦其中View details，等待至少两次实际轮询后激活。 | 焦点未因轮询丢失；进入Activity并选中对应job。 | 轮询前后焦点及目标job ID。 |
| 3 | 返回Run tests点View activities。 | 打开Activity；与最新任务关联行为一致，不创建新任务。 | 导航和选中ID。 |

### 后置条件

- 仅浏览，无任务状态更改。

### 清理与数据保留

- 清除本例筛选/搜索，恢复页面折叠状态；保留测试任务、报告与证据。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-ACT-002

**Activity各单一筛选精确匹配集合**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-ACT-02](COVERAGE_MATRIX.md#f-act-02)。数据：[TD-ACT-01](TEST_DATA.md#td-act-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- B及字段表完整，任务状态快照稳定。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 展开Filter，依次单独选择一个实际Status、Type、Profile、Instruction group，每次先Clear filters。 | 每次结果ID集合等于B中对应谓词集合；Profile/Group选项来自实际记录，不凭空补选项。 | 四组筛选条件、预期/实际IDs和数量。 |
| 2 | 分别选Status=Active及Finished。 | Active按真实活动集合；Finished不把UNKNOWN/待协调当作可隐藏完成项。 | 状态表与两个集合核对。 |
| 3 | 恢复各默认All。 | Filter(0)，显示完整可见B；Clear filters禁用。 | 默认控件、计数、完整IDs。 |

### 后置条件

- B未被隐藏或删除。

### 清理与数据保留

- 清除本例筛选/搜索，恢复页面折叠状态；保留测试任务、报告与证据。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 缺某字段/状态的自然数据则该子参数标BLOCKED，不编造该覆盖。

## UI-ACT-003

**Activity组合筛选取交集**

修订：1；优先级：P1；套件：Core；类型：positive, negative；状态：NOT_RUN。

功能：[F-ACT-02](COVERAGE_MATRIX.md#f-act-02)。数据：[TD-ACT-01](TEST_DATA.md#td-act-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 至少一个非空交集和一个空交集可从B独立算出。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 设置已知Status、Type、Profile、Group的非空组合。 | 结果ID集合精确等于四条件交集，Filter(n)计数正确。 | 条件、手算交集与实际IDs。 |
| 2 | 再加一个已知ID或搜索词形成更小集合。 | 搜索与其它条件相交，不把搜索结果并入条件集合。 | 五条件交集和列表计数。 |
| 3 | 改一条件构成已知空交集。 | 列表显示无匹配提示，数量0；没有别的任务混入。 | 空交集证明及截图。 |

### 后置条件

- 没有任务状态或数据写入。

### 清理与数据保留

- 清除本例筛选/搜索，恢复页面折叠状态；保留测试任务、报告与证据。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-ACT-004

**Search jobs完整ID、大小写与空白**

修订：1；优先级：P1；套件：Smoke；类型：positive, negative；状态：NOT_RUN。

功能：[F-ACT-02](COVERAGE_MATRIX.md#f-act-02)。数据：[TD-ACT-01](TEST_DATA.md#td-act-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 已知一完整job ID J，B中各可搜索字段已记录。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 清筛选并输入完整J。 | 只出现J；标题、详情与J一致。 | 完整输入及结果ID。 |
| 2 | 用同一已知文本的大小写变体及首尾空格搜索。 | 按实际可搜索字段大小写不敏感并trim；集合与独立字段表匹配。 | 各查询和预期/实际集合。 |
| 3 | 输入不在B任意字段的UI_FIXTURE_NO_MATCH_<执行编号>。 | 0匹配且显示empty提示。 | 唯一查询、B核对与空状态。 |

### 后置条件

- 查询不改变历史。

### 清理与数据保留

- 清除本例筛选/搜索，恢复页面折叠状态；保留测试任务、报告与证据。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-ACT-005

**Clear filters复位所有条件**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-ACT-02](COVERAGE_MATRIX.md#f-act-02)。数据：[TD-ACT-01](TEST_DATA.md#td-act-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 没有本例隐藏ID；B稳定。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 同时设置Status、Type、Profile、Group和Search jobs。 | 控件保持值且Filter(5)，列表对应交集。 | 五条件与结果。 |
| 2 | 点Clear filters。 | 四下拉复位默认All、搜索清空、Filter(0)、清除按钮禁用。 | 复位控件截图。 |
| 3 | 逐ID对照可见列表。 | 精确恢复B，不只是计数相同。 | B与恢复IDs对照表。 |

### 后置条件

- 无隐藏/删除副作用。

### 清理与数据保留

- 清除本例筛选/搜索，恢复页面折叠状态；保留测试任务、报告与证据。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-ACT-006

**无匹配筛选不篡改已选任务详情**

修订：1；优先级：P2；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-ACT-02](COVERAGE_MATRIX.md#f-act-02), [F-ACT-03](COVERAGE_MATRIX.md#f-act-03)。数据：[TD-ACT-01](TEST_DATA.md#td-act-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 先选一个已知J并保存其详情ID。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 搜索不匹配任何job的唯一词。 | 列表显示No jobs match；不是No jobs yet。 | 空列表及筛选摘要。 |
| 2 | 查看仍在详情区域的任务标识。 | 若详情保留J，必须仍明确J，不冒充搜索命中或新任务；页面不报错。 | 列表空状态与详情ID同屏。 |
| 3 | 清除搜索并再次选J。 | J正常可选，详情/事件不丢失。 | 恢复后的J详情。 |

### 后置条件

- 原任务仍存在。

### 清理与数据保留

- 清除本例筛选/搜索，恢复页面折叠状态；保留测试任务、报告与证据。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-ACT-007

**切换Job details与报告关联不串台**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-ACT-03](COVERAGE_MATRIX.md#f-act-03)。数据：[TD-ACT-01](TEST_DATA.md#td-act-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 至少两个已完成且有报告的不同job J1/J2。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 点J1再点J2，核对标题、完整ID、status及children。 | 详情最终属于J2；J1内容不混入J2。 | 两次详情ID/状态截图。 |
| 2 | 点J2的Inspect result report。 | 打开J2真实关联的report ID，而不是当前库首项。 | job/report映射与报告原始ID。 |
| 3 | 回Activity选J1并核对事件。 | 事件、错误、子目标归J1；没有J2事件串入。 | J1事件与原基线对照。 |

### 后置条件

- 只读浏览。

### 清理与数据保留

- 清除本例筛选/搜索，恢复页面折叠状态；保留测试任务、报告与证据。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-ACT-008

**当前进度区分真实总数与不确定阶段**

修订：1；优先级：P1；套件：Core；类型：positive, boundary；状态：NOT_RUN。

功能：[F-ACT-03](COVERAGE_MATRIX.md#f-act-03)。数据：[TD-RUN-07](TEST_DATA.md#td-run-07), [TD-RUN-02](TEST_DATA.md#td-run-02)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 有真实长任务；至少遇到一个可观察已知总数阶段及一个未知总数阶段。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 观察未知总数的运行阶段。 | 仅In progress及不确定轨道，不显示虚构0/100百分比；当前阶段明确。 | 阶段名、文案、轨道截图。 |
| 2 | 观察有明确current/total的阶段。 | 显示真实计数与case/sample/build steps等单位；不超过真实total；记录单位。 | 计数与事件中相应总数证据。 |
| 3 | 等待waiting或终态并核对。 | 等待/取消请求/终态各有真实状态，不能持续显示运行百分比冒充完成。 | 阶段转换与终态截图。 |

### 后置条件

- 不因观察重复提交任务。

### 清理与数据保留

- 清除本例筛选/搜索，恢复页面折叠状态；保留测试任务、报告与证据。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 没有自然出现某种进度数据时该分支BLOCKED；UI不能单独证明total来源可靠性。

## UI-ACT-009

**Event history增量显示与滚动跟随**

修订：1；优先级：P1；套件：Core；类型：positive, recovery, accessibility；状态：NOT_RUN。

功能：[F-ACT-03](COVERAGE_MATRIX.md#f-act-03)。数据：[TD-RUN-07](TEST_DATA.md#td-run-07)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 真实任务有持续新增事件，日志内容足够形成滚动。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 日志滚到底部，等待真实新事件。 | 新增事件可见且跟随底部；序号/时间不倒退，不重复已有行。 | 前后末尾序号、时间及滚动位置。 |
| 2 | 向上滚至中段并聚焦日志，等待新事件。 | 保留阅读位置，不强拉到底；Current stage仍显示当前状态。 | 前后中段相同行和新through编号。 |
| 3 | 再滚到底并核对Event history标签、计数和当前阶段。 | 近期事件与Current stage明确区分；最多显示最近500条；没有全部旧事件翻页按钮。 | 计数/through编号与阶段同屏。 |

### 后置条件

- 不修改任务。

### 清理与数据保留

- 清除本例筛选/搜索，恢复页面折叠状态；保留测试任务、报告与证据。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 不足500事件只验证当前可见窗口；不得声称已覆盖500截断边界。

## UI-ACT-010

**浏览器刷新后任务和事件持续可读**

修订：1；优先级：P1；套件：Smoke；类型：recovery；状态：NOT_RUN。

功能：[F-ACT-03](COVERAGE_MATRIX.md#f-act-03)。数据：[TD-RUN-07](TEST_DATA.md#td-run-07)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 已记录一个活动或已完成测试job J及事件序号，允许浏览器Reload。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选J并记完整ID、状态、近期事件末序号。 | 基线明确且可回查。 | 详情与事件截图。 |
| 2 | 用浏览器Reload，正常导航Activity并重新选择J。 | 同一J仍存在；活动任务显示实际新状态，结束任务显示真实终态；不重新提交run。 | 刷新后同ID、状态、任务新增集合。 |
| 3 | 核对刷新前已记录事件及关联报告。 | 仍可在UI窗口范围读到持久证据；报告映射不变；超出最近500条的不声称UI可全部恢复。 | 前后事件和report ID核对。 |

### 后置条件

- 没有重启服务或重复任务。

### 清理与数据保留

- 清除本例筛选/搜索，恢复页面折叠状态；保留测试任务、报告与证据。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-ACT-011

**Host Request cancellation真实终态与已有证据**

修订：1；优先级：P0；套件：Core；类型：negative, recovery；状态：NOT_RUN。

功能：[F-ACT-04](COVERAGE_MATRIX.md#f-act-04)。数据：[TD-RUN-07](TEST_DATA.md#td-run-07)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 专用长host任务正在运行；已记录取消前可见事件/观察；允许取消。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在该job点Request cancellation并立即记录状态。 | 出现真实Cancellation requested或已完成竞态；请求后按钮禁用/终态隐藏，不能把toast当已停止。 | job ID、请求时间、按钮和即时状态。 |
| 2 | 持续观察该job到实际终态及worker停止确认事件。 | 达到真实CANCELLED或实际完成的终态；没有永久把请求状态当完成；竞态结果如实记录。 | 终态、确认事件与时间。 |
| 3 | 打开可用报告/原始证据并刷新后复核。 | 取消前已持久记录的事件与观察保留；未知/未运行不PASS；没有结果报告时明确记录而不伪造。 | 前后证据清单、case状态与刷新后ID。 |

### 后置条件

- 专用任务被取消或已在竞态中完成；记录保留。

### 清理与数据保留

- 不恢复运行、不重放输入；保留取消与报告。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 仅UI不足以证明OS进程全部退出；如无停止确认，只可判该断言BLOCKED/未证实。

## UI-ACT-012

**Native取消在真实安全边界确认**

修订：1；优先级：P1；套件：Extended；类型：recovery；状态：NOT_RUN。

功能：[F-ACT-04](COVERAGE_MATRIX.md#f-act-04)。数据：[TD-RUN-02](TEST_DATA.md#td-run-02)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 真实Native专用任务正在运行；明确获准取消；板固件可被更改。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选中Native job并在当前invocation中请求取消。 | 先显示请求状态；不承诺立即停止或立即CANCELLED。 | 请求时阶段、job ID及时间。 |
| 2 | 等当前invocation实际结束并观察真实终态。 | 按runner安全边界确认；若先完成则保留真实完成状态；不提前宣称已停。 | 阶段结束、终态及确认事件。 |
| 3 | 核对关联报告及板/组范围。 | 取消前结果和中断/NOT_RUN证据保留；无虚构PASS；未自动续跑或额外请求。 | 报告case集合与原始事件。 |

### 后置条件

- 保留硬件取消证据；固件可能更改。

### 清理与数据保留

- 维持安全物理连接；不自动重刷旧固件。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 无实机授权则BLOCKED；不以host取消替代Native边界覆盖。

## UI-ACT-013

**Clear jobs对话框Cancel与Escape无隐藏**

修订：1；优先级：P1；套件：Core；类型：negative, accessibility；状态：NOT_RUN。

功能：[F-ACT-05](COVERAGE_MATRIX.md#f-act-05)。数据：[TD-ACT-02](TEST_DATA.md#td-act-02)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 仅筛选到本轮专用已结束job；保存匹配ID及时间。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 点Clear jobs核对对话框数量、scope、日期范围。 | 只描述当前匹配且已结束的专用任务；Cancel默认聚焦。 | 批准候选ID与对话框文本。 |
| 2 | 点Cancel；再打开后按Escape。 | 两次均关闭，焦点回Clear jobs；可见ID集合保持不变。 | 两次前后集合与焦点截图。 |
| 3 | 刷新后重新定位这些job和报告。 | 仍可见，没有持久隐藏；报告保留。 | 刷新后job/report IDs。 |

### 后置条件

- 未确认隐藏，无列表偏好变更。

### 清理与数据保留

- 清除本例筛选/搜索，恢复页面折叠状态；保留测试任务、报告与证据。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 仅凭UI无变化不宣称已经检查网络层无POST。

## UI-ACT-014

**Clear jobs确认仅隐藏批准且仍结束的快照**

修订：1；优先级：P1；套件：Core；类型：positive, recovery；状态：NOT_RUN。

功能：[F-ACT-05](COVERAGE_MATRIX.md#f-act-05)。数据：[TD-ACT-02](TEST_DATA.md#td-act-02)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 可安全限定仅专用测试job；禁止批准任何用户历史；有受控活动任务时记录其ID。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 打开Clear jobs，记录明确批准的finished ID快照A。 | 数量/scope/date与A相符；活动/unknown/待协调不列入可隐藏集合。 | A清单与对话框。 |
| 2 | 保持对话框至后台状态更新，再确认Clear jobs。 | 仅A中确认时仍匹配且可隐藏的ID消失；新结束但不在A中的job不能被顺便隐藏。 | 确认时状态、实际隐藏集合及toast。 |
| 3 | 核对活动任务及被隐藏job的报告。 | 活动/unknown/未解决仍可见；报告仍能在Reports打开；不据此宣称后台所有日志文件已验明。 | 剩余ID、报告ID与原始证据。 |

### 后置条件

- 仅改变本浏览器可见性；被隐藏ID无法通过现有UI恢复。

### 清理与数据保留

- 保留本轮隐藏偏好与测试记录，记录隐藏ID；不得编辑localStorage或后端恢复/删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 若无法在真实UI限定专用任务则BLOCKED；没有自然unknown/reconciliation数据则相关排除分支BLOCKED。

## UI-ACT-015

**隐藏偏好持久化及Clear filters不恢复隐藏ID**

修订：1；优先级：P1；套件：Core；类型：positive, recovery；状态：NOT_RUN。

功能：[F-ACT-05](COVERAGE_MATRIX.md#f-act-05), [F-ACT-02](COVERAGE_MATRIX.md#f-act-02)。数据：[TD-ACT-02](TEST_DATA.md#td-act-02)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- UI-ACT-014已仅隐藏专用ID，保存H；当前浏览器存储可用。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在Activity应用并Clear filters。 | H仍隐藏，清筛选只复位条件；summary显示隐藏数量。 | 清前后可见集合与H。 |
| 2 | 浏览器Reload，再看Activity与Reports。 | H在同浏览器同项目仍隐藏，对应报告仍在。 | 刷新后集合及报告ID。 |
| 3 | 若已有获准打开的另一浏览器同项目UI，核对同一H。 | 另一浏览器保留自己的列表，不继承本浏览器隐藏；若无第二浏览器只完成前两步并将该断言BLOCKED。 | 另一浏览器界面标识及H可见证据。 |

### 后置条件

- H保持隐藏，报告保留。

### 清理与数据保留

- 不私下删除浏览器偏好或恢复H；保留审计清单。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 项目fingerprint隔离若无第二个已打开项目UI，不编造覆盖或启动新服务。

## UI-ACT-016

**真实浏览器存储不可用时Session only**

修订：1；优先级：P2；套件：Extended；类型：negative, recovery；状态：NOT_RUN。

功能：[F-ACT-05](COVERAGE_MATRIX.md#f-act-05)。数据：[TD-ACT-02](TEST_DATA.md#td-act-02)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 专用测试浏览器上下文允许通过正常浏览器站点设置阻止localStorage；不能影响用户主历史；已确认该设置真实生效。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 通过浏览器站点设置阻止该测试上下文的站点数据，Reload。 | 若localStorage实际不可访问，Activity明确Session only；页面仍可浏览。 | 浏览器设置、可见notice。 |
| 2 | 仅对唯一专用job执行已审阅Clear jobs确认。 | 当前会话可隐藏并显示无法保存的Session only提示；不报为持久成功。 | job ID、确认与notice。 |
| 3 | 通过浏览器设置恢复站点数据并Reload。 | 原始job/报告存在；隐藏是否重现按本次无法持久保存的事实记录，不误称数据删除。 | 恢复设置及job/report IDs。 |

### 后置条件

- 没有后台删除；可能仅当前会话隐藏。

### 清理与数据保留

- 恢复本例浏览器站点设置；不清用户数据或手改存储。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 浏览器无正常UI可阻止localStorage或设置不造成真实失败时BLOCKED；禁止脚本throw/篡改Storage。

## UI-REP-001

**报告库列、显示名与真实开始时间**

修订：1；优先级：P1；套件：Smoke；类型：positive, negative；状态：NOT_RUN。

功能：[F-REP-01](COVERAGE_MATRIX.md#f-rep-01)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01), [TD-REP-02](TEST_DATA.md#td-rep-02)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 命名矩阵已经UI导入；浏览器本地时区已记录。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在Report library定位4份命名fixture，核对Report/Started/Status/Cases/Source。 | 列存在，原ID为副文本；Cases按真实scheduled/passed；Imported CSV来源正确。 | 4个ID、列值与原fixture核对表。 |
| 2 | 手算固定start在浏览器本地时间及名称范围。 | 只有NAME_ALL使用All_N_Groups；子集和不同catalog不冒充全目录；英文/下划线显示名与记录字段一致。 | 本地时间换算与三个显示名。 |
| 3 | 查看NAME_MISSING。 | Started为Not recorded，即使created_at存在；缺board/group/start不得臆造；UI_FIXTURE_MISSING按实际fallback显示。 | 缺失字段原文件及库行截图。 |

### 后置条件

- 没有修改保存的原报告。

### 清理与数据保留

- 清除本例报告/用例筛选并关闭报告；保留测试报告和下载证据，不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-REP-002

**报告库各单一筛选匹配元数据集合**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-REP-02](COVERAGE_MATRIX.md#f-rep-02)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01), [TD-REP-02](TEST_DATA.md#td-rep-02), [TD-IO-01](TEST_DATA.md#td-io-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 完整已加载基线R及每份status/source/board/groups已从原fixture或原始证据记录；有至少2种source时测试Source分支。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 展开Filter，单独选择Status，再分别单独选择Source/Board/Instruction group，每次Clear filters。 | 每次ID集合等于R对应元数据条件；Board/Group来自保存元数据而不是当前设备。 | 各谓词、预期/实际IDs。 |
| 2 | 核对Filter(n)、下拉选择和外部Search reports位置。 | 单一条件计数1，Search保持外部可见，不把折叠面板状态当筛选条件。 | 控件及计数截图。 |
| 3 | Clear filters后逐ID核对R。 | 完整恢复已加载R，且未加载报告不被宣称参与搜索。 | 恢复集合与scope提示。 |

### 后置条件

- 只读筛选。

### 清理与数据保留

- 清除本例报告/用例筛选并关闭报告；保留测试报告和下载证据，不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 没有Local run/Imported CSV混合数据时Source多分支BLOCKED；数据库Source仅功能启用且有真实数据才测。

## UI-REP-003

**报告库搜索与多条件交集**

修订：1；优先级：P1；套件：Core；类型：positive, negative；状态：NOT_RUN。

功能：[F-REP-02](COVERAGE_MATRIX.md#f-rep-02)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01), [TD-REP-02](TEST_DATA.md#td-rep-02)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 已加载完整R；ui-fixture-report-205-v1可定位。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 搜索完整原IDui-fixture-report-205-v1。 | 恰匹配此报告；以显示名片段、日期或status查询时集合可用R独立核对。 | 各查询与ID集合，不只数量。 |
| 2 | 叠加Status=FAIL、Source=Imported CSV、Board=UI_BOARD_A、Group=UI_SLL。 | 目标报告仍命中；最终集合等于五条件交集，Filter(5)。 | 独立交集与实际行。 |
| 3 | 改变其中一个条件使交集为空。 | 显示No matching reports，不能忽略冲突条件仍展示目标。 | 冲突条件及空结果。 |

### 后置条件

- 未改写报告。

### 清理与数据保留

- 清除本例报告/用例筛选并关闭报告；保留测试报告和下载证据，不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-REP-004

**库Clear filters及无匹配恢复**

修订：1；优先级：P1；套件：Core；类型：positive, negative；状态：NOT_RUN。

功能：[F-REP-02](COVERAGE_MATRIX.md#f-rep-02)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 已记录加载基线R。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 应用多个下拉及唯一不匹配查询UI_FIXTURE_LIBRARY_NO_MATCH_<执行编号>。 | 显示无匹配，库总数仍说明已加载总量而非伪装匹配数。 | 查询、计数和空行。 |
| 2 | 点Clear filters。 | 所有下拉回All，搜索清空，Filter(0)，清除按钮禁用。 | 控件复位截图。 |
| 3 | 核对恢复的库行ID集合。 | 与R精确相同，未删除任何报告。 | R与实际IDs对照。 |

### 后置条件

- R保留。

### 清理与数据保留

- 清除本例报告/用例筛选并关闭报告；保留测试报告和下载证据，不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-REP-005

**Load older reports扩展搜索边界**

修订：1；优先级：P1；套件：Extended；类型：positive, boundary；状态：NOT_RUN。

功能：[F-REP-02](COVERAGE_MATRIX.md#f-rep-02)。数据：[TD-REP-03](TEST_DATA.md#td-rep-03)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 报告库至少201份；完整原始ID清单可用；执行批次已接受大量fixture保留。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 浏览器正常Reload后打开Reports，记录初始加载集合L和scope提示；选择已知但不在L的旧ID O进行搜索。 | 初始加载200份并有Load older reports；提示仅搜已加载报告；O此时无匹配。 | L、O、loaded计数及scope。 |
| 2 | 点Load older reports，再搜O。 | 集合扩大、O可匹配；原先L中的ID不丢失且没有重复。 | 加载前后ID差集/交集及O行。 |
| 3 | 继续至全部加载并清搜索。 | Load older reports消失，scope说明All saved reports are loaded；最终ID集合等于完整清单。 | 最终完整IDs及无重复核对。 |

### 后置条件

- 仅加载已存数据，没有API种数。

### 清理与数据保留

- 清除本例报告/用例筛选并关闭报告；保留测试报告和下载证据，不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 数据不足201、未知完整集合或不允许大量fixture保留时BLOCKED；不能把API分页测试当浏览器覆盖。

## UI-REP-006

**报告名开关、Close report与焦点恢复**

修订：1；优先级：P1；套件：Smoke；类型：positive, accessibility；状态：NOT_RUN。

功能：[F-REP-03](COVERAGE_MATRIX.md#f-rep-03)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 库中有目标fixture。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 用键盘Tab到目标报告名并Enter。 | 详情打开且ID/标题对应目标，页面滚到详情。 | 触发按钮、详情ID及焦点。 |
| 2 | 点Close report。 | 详情隐藏，Export禁用/菜单关闭，焦点回该报告名；库保留。 | 关闭后详情与焦点截图。 |
| 3 | 再开目标并再次点同一报告名。 | 同名按钮关闭详情而非重复打开；原ID可继续搜索。 | 再次开关与焦点证据。 |

### 后置条件

- 没有删除报告。

### 清理与数据保留

- 清除本例报告/用例筛选并关闭报告；保留测试报告和下载证据，不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-REP-007

**快速切换报告不残留旧内容**

修订：1；优先级：P1；套件：Core；类型：recovery；状态：NOT_RUN。

功能：[F-REP-03](COVERAGE_MATRIX.md#f-rep-03)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01), [TD-REP-02](TEST_DATA.md#td-rep-02)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 两份ID、case集合明显不同的报告A/B可见。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 打开A，设置case搜索或Outcome筛选。 | A详情和筛选生效，有已知匹配集合。 | A ID、筛选与集合。 |
| 2 | 通过真实点击先A/B再A/B快速切换，最终选择B。 | 最终详情/原始证据/Export目标均为B；切到不同报告清除上份case条件。 | 最终ID、清空条件和B集合。 |
| 3 | Close report并等一次正常库轮询。 | 详情不会因旧异步结果重新打开；菜单保持关闭。 | 关闭后等待的界面与时间记录。 |

### 后置条件

- 无报告改写。

### 清理与数据保留

- 清除本例报告/用例筛选并关闭报告；保留测试报告和下载证据，不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 若真实点击未遇到异步重叠，只记录已观察切换结果，不宣称证明所有响应乱序。

## UI-REP-008

**报告摘要和原始case集合一致**

修订：1；优先级：P0；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-REP-05](COVERAGE_MATRIX.md#f-rep-05)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 205条fixture已导入。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 打开目标报告并记录TOTAL/PASS/FAIL/ERROR-TIMEOUT及meta。 | TOTAL=205，PASS=200，FAIL=1，ERROR/TIMEOUT=2；来源/provider/时间和原文件一致。 | 摘要与独立分布表。 |
| 2 | 展开Report metadata and original evidence。 | 原ID、configuration、205个case及非硬件标记可读，不能用摘要替代逐case证据。 | 原始证据截图及字段清单。 |
| 3 | 按原文件核对计数与特殊case201..205。 | FAIL/ERROR/TIMEOUT/NOT_RUN/SKIP各1，任何未执行case不计PASS。 | 特殊case字段和总集合核对。 |

### 后置条件

- 报告保持不变。

### 清理与数据保留

- 清除本例报告/用例筛选并关闭报告；保留测试报告和下载证据，不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-REP-009

**用例Board、Instruction、Outcome单筛选**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-REP-04](COVERAGE_MATRIX.md#f-rep-04)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 目标报告打开，case过滤清空。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 分别只选Board=UI_BOARD_A、UI_BOARD_B，每次Clear filters。 | A为103个奇数ID、B为102个偶数ID；翻页核对完整集合。 | 两个完整ID集合与计数。 |
| 2 | 分别只选Instruction=ADD、SLL。 | ADD=0001..0100共100，SLL=0101..0205共105。 | 完整IDs和分页边界。 |
| 3 | 逐项选择PASS/FAIL/ERROR/TIMEOUT/NOT_RUN/SKIP。 | 结果分别200/1/1/1/1/1；各状态精确对应独立oracle。 | 各状态集合、计数与控件值。 |

### 后置条件

- 未改变case结果。

### 清理与数据保留

- 清除本例报告/用例筛选并关闭报告；保留测试报告和下载证据，不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-REP-010

**用例组合搜索与清除复位分页**

修订：1；优先级：P1；套件：Core；类型：positive, negative；状态：NOT_RUN。

功能：[F-REP-04](COVERAGE_MATRIX.md#f-rep-04)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 205条报告打开。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 设置Board=UI_BOARD_B、Instruction=SLL、Outcome=PASS。 | 恰为0102..0200偶数50条，三个条件相交。 | 50条预期/实际ID集合及Filter(3)。 |
| 2 | 再搜索UI-CASE-0102，之后搜索UI-CASE-0201。 | 前者仅0102，Filter(4)；后者因board/outcome冲突为0，不能OR合并。 | 两次条件和结果集合。 |
| 3 | 先清搜索，选All回全量并翻至Next；再点Clear filters。 | 搜索/三下拉全清、Failed only解除，分页复位Page1，前100个ID正确。 | 复位控件、页码和首尾ID。 |

### 后置条件

- case原数据不变。

### 清理与数据保留

- 清除本例报告/用例筛选并关闭报告；保留测试报告和下载证据，不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-REP-011

**Failed test cases only只选择FAIL**

修订：1；优先级：P0；套件：Smoke；类型：positive, negative；状态：NOT_RUN。

功能：[F-REP-04](COVERAGE_MATRIX.md#f-rep-04)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 报告打开且全部case条件清空。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 展开Filter并点Failed test cases only。 | aria/可见pressed生效，Outcome=FAIL；仅UI-CASE-0201，不混ERROR/TIMEOUT/NOT_RUN。 | 按钮状态、Outcome及唯一ID。 |
| 2 | 改Outcome为ERROR。 | 仅0202，Failed only不再pressed；ERROR没有被错误归成PASS。 | ERROR集合与按钮状态。 |
| 3 | 再次点Failed only，再点一次解除。 | 先仅0201，再回全部205；其它筛选如无则Page1。 | 两次集合、状态与页码。 |

### 后置条件

- 结果分类不变。

### 清理与数据保留

- 清除本例报告/用例筛选并关闭报告；保留测试报告和下载证据，不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-REP-012

**0、1、100、101与205条分页边界**

修订：1；优先级：P1；套件：Core；类型：positive, boundary；状态：NOT_RUN。

功能：[F-REP-04](COVERAGE_MATRIX.md#f-rep-04)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01), [TD-REP-04](TEST_DATA.md#td-rep-04)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 分页边界fixture均已UI导入。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 分别打开0/1/100条报告。 | 均Page1 of1，Prev/Next禁用；0条显示无匹配观察，不显示通过；1/100条完整无多行。 | 三份ID集合、页码及按钮。 |
| 2 | 打开101条报告，Next再Previous。 | 首100条0001..0100；第二页仅0101；首尾按钮禁用准确；返回无重复/遗漏。 | 两页完整IDs和按钮状态。 |
| 3 | 打开205条报告，连续Next至末页。 | Page3仅0201..0205，Next禁用；Previous可回，三页并集205且互不重叠。 | 三页分区和集合运算记录。 |

### 后置条件

- 只读分页。

### 清理与数据保留

- 清除本例报告/用例筛选并关闭报告；保留测试报告和下载证据，不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-REP-013

**Detail展开原始单行与安全文本**

修订：1；优先级：P1；套件：Core；类型：positive, accessibility；状态：NOT_RUN。

功能：[F-REP-04](COVERAGE_MATRIX.md#f-rep-04)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 205条报告打开，第一页可见case0001。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 对case0001用键盘激活Detail。 | 新增跨列单行JSON，按钮变Close/expanded；内容只属0001。 | 按钮状态与展开内容。 |
| 2 | 核对notes、expected/actual及measurement。 | '<b>UI_FIXTURE_TEXT</b>'作为文字出现，不被渲染成HTML；字段与原fixture一致。 | 字面文本、字段核对截图。 |
| 3 | 激活Close，再展开其它case Detail。 | 原展开行移除；新展开对应新case，原表格结果不变。 | 关闭后行数及新case ID。 |

### 后置条件

- 没有DOM注入或case修改。

### 清理与数据保留

- 清除本例报告/用例筛选并关闭报告；保留测试报告和下载证据，不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-REP-014

**cycles与ns计时单位及缺失值**

修订：1；优先级：P1；套件：Core；类型：positive, boundary；状态：NOT_RUN。

功能：[F-REP-05](COVERAGE_MATRIX.md#f-rep-05)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 205条报告打开。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 查看奇数PASS例0001与偶数PASS例0002及Detail。 | 0001 Mean=10 cycles/Std.dev.=2 cycles/Samples=3；0002=100 ns/10 ns/3。 | 两行与原measurement字段。 |
| 2 | 独立核对三样本矩、均值和样本标准差。 | cycles用8/10/12得到mean10、sd2；ns用90/100/110得到mean100、sd10；不混单位或跨case合并。 | 手算记录与Detail sums。 |
| 3 | 查看202..205缺失统计。 | 缺失显示—或明确缺失；不从其它case补值或标Samples=3。 | 缺失行与原文件对照。 |

### 后置条件

- 统计未被重算覆盖原证据。

### 清理与数据保留

- 清除本例报告/用例筛选并关闭报告；保留测试报告和下载证据，不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-REP-015

**超过JavaScript安全范围的整数精确显示**

修订：1；优先级：P0；套件：Core；类型：positive, boundary；状态：NOT_RUN。

功能：[F-REP-05](COVERAGE_MATRIX.md#f-rep-05)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- fixture第200例使用真实JSON整数9223372036854775807。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 搜索UI-CASE-0200。 | 仅该例且Expected/Actual逐字为9223372036854775807，不变成9223372036854776000或科学记数截断。 | 两个单元格完整文本。 |
| 2 | 展开Detail和Report metadata原始证据。 | 十进制字符串/文本仍精确；允许浏览器安全桥接将大整数显示为字符串。 | Detail与raw对应字符。 |
| 3 | 与原fixture以及后续真实下载CSV的typed payload比较。 | 数值证据精确；原始integer类型的无损性须由文件检查验收，不能只凭UI文本判通过。 | 原文件/下载文件字段对照，未下载则该断言BLOCKED。 |

### 后置条件

- 无舍入改写。

### 清理与数据保留

- 清除本例报告/用例筛选并关闭报告；保留测试报告和下载证据，不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-REP-016

**部分恢复和非硬件声明准确**

修订：1；优先级：P1；套件：Core；类型：positive, negative；状态：NOT_RUN。

功能：[F-REP-05](COVERAGE_MATRIX.md#f-rep-05), [F-IO-03](COVERAGE_MATRIX.md#f-io-03)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01), [TD-IO-03](TEST_DATA.md#td-io-03)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- canonical非硬件与legacy两份fixture已UI导入。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 打开canonical非硬件fixture。 | 明确This report does not establish real-hardware verification或等效来源说明，不显示真实native硬件已验证。 | provider/scope及notice。 |
| 2 | 打开legacy报告，检查partial notice及原始metadata。 | 明确Partial restoration、missing字段；configuration/版本/统计缺项不重建。 | notice、import_metadata及缺失字段。 |
| 3 | 检查legacy无统计的case和库Started。 | 无统计不猜值；缺start的库行Not recorded；已有PASS/FAIL按实际保留。 | 库时间、行统计与原CSV。 |

### 后置条件

- fixture未冒充实机结果。

### 清理与数据保留

- 清除本例报告/用例筛选并关闭报告；保留测试报告和下载证据，不私下删除。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-IO-001

**Export菜单键盘、关闭与焦点**

修订：1；优先级：P1；套件：Smoke；类型：positive, accessibility；状态：NOT_RUN。

功能：[F-IO-01](COVERAGE_MATRIX.md#f-io-01)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 报告详情已打开且有有效report ID。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 用Tab聚焦Export，ArrowDown打开；用ArrowUp/Down、Home、End移动。 | 菜单只有CSV/PDF；焦点按键在两项间正确移动，Home到CSV/End到PDF。 | 菜单项及各键后焦点记录。 |
| 2 | 分别用Escape、Tab、点外部关闭再打开。 | 每次关闭且expanded=false；Esc回Export，Tab可继续正常顺序，不困住焦点。 | 关闭状态、焦点顺序截图。 |
| 3 | 选择CSV激活一次真实下载。 | 菜单关闭，焦点回Export，文件实际出现；独立HTML按钮始终可用。 | 焦点、下载记录及文件名。 |

### 后置条件

- 一次CSV下载，不修改报告。

### 清理与数据保留

- 保留实际下载文件、测试导入记录及核对证据；清除页面筛选并关闭详情，不私下删除报告。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-IO-002

**CSV实际下载的完整typed内容**

修订：1；优先级：P0；套件：Smoke；类型：positive, boundary；状态：NOT_RUN。

功能：[F-IO-01](COVERAGE_MATRIX.md#f-io-01), [F-IO-02](COVERAGE_MATRIX.md#f-io-02)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 目标报告205条；允许保存和检查下载文件。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 点Export→CSV，经浏览器下载/保存提示完成真实文件保存。 | 文件非空、.csv，名称为可读报告名+净化ID前8字符后缀（浏览器重复下载重命名另记）。 | 下载记录、绝对保存位置、字节大小与文件名。 |
| 2 | 通过允许的文件检查方式解析下载CSV；只检查文件，不调用应用。 | 固定11列、1个run+205个case顺序记录；每payload SHA-256正确；case_count=205；case ID集合完整。 | 文件检查输出、行数、SHA核对和集合差异清单。 |
| 3 | 对照独立oracle核对configuration、205个case typed值与measurement。 | case200为精确JSON integer 9223372036854775807，201 actual403、两种单位及各状态均保持；无凭空raw样本。 | 字段逐项/集合对照，保存本文件作为TD-IO-01。 |

### 后置条件

- 真实CSV文件留存；没有报告更改。

### 清理与数据保留

- 保留实际下载文件、测试导入记录及核对证据；清除页面筛选并关闭详情，不私下删除报告。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 允许用标准库只读检查已下载文件；不把直接调用export_csv/接口当下载测试。

## UI-IO-003

**HTML实际下载并保留完整观察**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-IO-01](COVERAGE_MATRIX.md#f-io-01), [F-IO-05](COVERAGE_MATRIX.md#f-io-05)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 报告打开；浏览器允许打开实际下载的本地HTML。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 点独立HTML按钮并完成下载。 | 得到可打开的.html文件，可读名称+短ID后缀正确。 | 下载记录、文件名、大小。 |
| 2 | 从浏览器下载列表打开该实际文件。 | 本地HTML显示原run ID、状态/计数、Measurement and accounting、Run configuration and evidence，而非服务器错误页。 | 本地文件位置栏、报告摘要截图。 |
| 3 | 展开配置details并用该HTML原始证据/文件检查核对205条记录。 | 完整case集合、configuration、measurement和大整数精确保留；UI_FIXTURE_TEXT按字面渲染，不当HTML执行。 | 集合、精确字符、配置及安全文本核对。 |

### 后置条件

- 保留完整HTML及其来源report ID。

### 清理与数据保留

- 保留实际下载文件、测试导入记录及核对证据；清除页面筛选并关闭详情，不私下删除报告。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 不得把新造HTML或源码render函数输出替代真实下载文件；原生timing_report另有功能，不要求此导出完全一致。

## UI-IO-004

**PDF真实下载及摘要可读性**

修订：1；优先级：P1；套件：Core；类型：positive, boundary；状态：NOT_RUN。

功能：[F-IO-01](COVERAGE_MATRIX.md#f-io-01)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- PDF导出依赖已实际可用；不为本例安装依赖。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 点Export→PDF，保存并从下载列表打开。 | 实际PDF能被浏览器PDF viewer解析；文件名/短ID后缀正确。 | 下载记录、文件大小及viewer首屏。 |
| 2 | 核对Run、Status、Provider、Recorded observations、Test accounting等摘要。 | run ID与所选报告一致；205 observations和已记录counts准确；未记录Target/elapsed按Unspecified/Not recorded，不编造。 | PDF字段与原fixture对照。 |
| 3 | 逐页浏览/缩放，检查页脚Page编号、边缘、长字段换行及measurement说明。 | 已生成页面均无遮挡/裁切/重叠，Summary only清晰；PDF作为摘要无需逐case全量或交互。 | 每页截图、页数和可读性记录。 |

### 后置条件

- PDF文件保留。

### 清理与数据保留

- 保留实际下载文件、测试导入记录及核对证据；清除页面筛选并关闭详情，不私下删除报告。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 仅1页时多页断言标未覆盖/BLOCKED，不把205条case数误当PDF必205行；后端依赖缺失记录BLOCKED/实际错误，不安装修复。

## UI-IO-005

**界面过滤不改变导出完整报告范围**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-IO-01](COVERAGE_MATRIX.md#f-io-01)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 报告原始205条；下载文件可检查。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在报告过滤Outcome=FAIL并搜索UI-CASE-0201。 | 表格仅1条匹配，报告原ID不变。 | 筛选、1条ID和原report ID。 |
| 2 | 分别真实下载CSV、HTML和PDF。 | 三种文件都针对该完整报告，而非仅表格匹配行。 | 三个下载记录/文件名。 |
| 3 | 检查CSV/HTML完整集合及PDFRecorded observations。 | CSV/HTML仍205条（包含PASS和其它状态），PDF摘要仍205；过滤条件不被误存为报告数据。 | 完整ID集合、PDF摘要与UI1条对照。 |

### 后置条件

- 保留3文件；原报告不变。

### 清理与数据保留

- 保留实际下载文件、测试导入记录及核对证据；清除页面筛选并关闭详情，不私下删除报告。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-IO-006

**导出CSV在空目标历史中的真实恢复**

修订：1；优先级：P0；套件：Core；类型：positive, recovery；状态：NOT_RUN。

功能：[F-IO-02](COVERAGE_MATRIX.md#f-io-02)。数据：[TD-IO-01](TEST_DATA.md#td-io-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 有用户已打开且获准使用的独立测试历史UI，目标库确无原run ID；版本兼容；不可私下删原报告制造空库。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在目标UI搜索原ID，记录无匹配；点Import CSV选择真实下载TD-IO-01。 | 确由文件选择器上传；导入后打开该原ID的报告。 | 目标UI/原ID不存在基线、文件路径与导入结果。 |
| 2 | 核对来源/配置/完整case和typed内容。 | 目标库新增原ID；205 IDs、状态、expected/actual、大整数和统计精确恢复；允许来源包装显示Imported CSV。 | 导入前后差集和完整oracle对照。 |
| 3 | 再从恢复报告真实导出CSV并比较canonical字段。 | 除明确可解释的导入包装元数据，canonical证据和原ID无损；不能只比较成功toast。 | 两下载文件内容差异清单。 |

### 后置条件

- 目标历史保留新恢复测试报告。

### 清理与数据保留

- 保留实际下载文件、测试导入记录及核对证据；清除页面筛选并关闭详情，不私下删除报告。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 没有独立且原ID不存在的已打开UI时此恢复用例BLOCKED；同库已有报告只覆盖幂等，不冒充首次恢复；不启动新服务制造环境。

## UI-IO-007

**同run同证据重复导入幂等**

修订：1；优先级：P0；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-IO-02](COVERAGE_MATRIX.md#f-io-02)。数据：[TD-IO-01](TEST_DATA.md#td-io-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 目标UI已有同一ID和相同canonical报告；记录库中此ID行数与原证据。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 用Import CSV上传同一实际下载文件。 | 导入成功/幂等提示后仍对应原ID，没有第二个不同ID副本。 | 文件路径、原ID与导入后库行。 |
| 2 | 再次选择同一文件上传。 | input已复位允许同文件再次选择；仍没有重复证据或错误覆盖。 | 第二次操作及ID集合。 |
| 3 | 打开原报告对照完整canonical内容。 | 所有case、数值、统计及配置仍与基线一致；库新增集合为空。 | 前后ID差集及内容比较。 |

### 后置条件

- 原报告及重复导入记录按产品行为保留。

### 清理与数据保留

- 保留实际下载文件、测试导入记录及核对证据；清除页面筛选并关闭详情，不私下删除报告。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-IO-008

**同ID不同合法body冲突不覆盖**

修订：1；优先级：P0；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-IO-02](COVERAGE_MATRIX.md#f-io-02)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01), [TD-IO-02](TEST_DATA.md#td-io-02)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 原report201.actual=403已保存；CONFLICT.csv已用标准库独立证明全部checksum合法。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 核对CONFLICT文件仅case201 actual404且run ID保持相同，sha256已正确重算。 | 文件是合法versioned CSV，不是checksum坏文件。 | 离线文件差异与checksum检查。 |
| 2 | 通过Import CSV上传CONFLICT.csv。 | 显示身份/内容冲突并拒绝覆盖，不应误报payload checksum mismatch。 | 实际错误文案及目标ID。 |
| 3 | 重新打开原报告并核对库ID集合。 | 201.actual仍403，205条集合及其它字段不变，无新冒名副本。 | 前后字段和ID差集。 |

### 后置条件

- 原报告完整保留；冲突输入文件留存。

### 清理与数据保留

- 保留实际下载文件、测试导入记录及核对证据；清除页面筛选并关闭详情，不私下删除报告。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-IO-009

**Legacy部分恢复与原字符保留**

修订：1；优先级：P1；套件：Core；类型：positive, negative；状态：NOT_RUN。

功能：[F-IO-03](COVERAGE_MATRIX.md#f-io-03)。数据：[TD-IO-03](TEST_DATA.md#td-io-03)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- legacy两例及独立LEGACY_FORMULA文件已按配方准备。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | Import CSV上传两例legacy文件。 | 新legacy-<文件sha256前20位>报告，IMPORTED_PARTIAL及Partial restoration可见。 | 文件hash、实际ID与partial提示。 |
| 2 | 核对两例及missing元数据。 | PASS1/FAIL1；expected/actual为5/5、7/8；首例10 cycles/sd2/n3，第二例缺统计；不补配置/时间。 | 原CSV与两条Detail、missing清单。 |
| 3 | 另上传LEGACY_FORMULA并核对原字符串。 | 字符串'=1+1'逐字保留，case_id='=UI_FORMULA'，不执行公式或去除原撇号。 | 原文件字符与Detail对照。 |

### 后置条件

- 保留两个明确partial的测试报告，不伪称实机。

### 清理与数据保留

- 保留实际下载文件、测试导入记录及核对证据；清除页面筛选并关闭详情，不私下删除报告。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-IO-010

**空、坏编码、NUL、CSV结构和版本拒绝**

修订：1；优先级：P1；套件：Core；类型：negative, boundary；状态：NOT_RUN。

功能：[F-IO-04](COVERAGE_MATRIX.md#f-io-04)。数据：[TD-IO-04](TEST_DATA.md#td-io-04)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 所有字节fixture已独立检查；目标原报告库基线已记录。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 依次UI上传EMPTY/HEADER_DUP/WIDTH/NON_UTF8/NUL/MALFORMED，每次记录具体结果。 | 分别非空、重复header、行宽、UTF-8、NUL或malformed错误；不导入任何报告。 | 每文件字节说明、错误及ID差集。 |
| 2 | 依次UI上传VERSION_BAD/ORDER_BAD/COUNT_BAD。 | 分别unsupported version、case order、metadata count等实际错误；正确校验的结构错不应伪称checksum坏。 | 每变体变更清单、checksum合法性及错误文本。 |
| 3 | 刷新Reports，重新打开原基线报告。 | 库集合无新增损坏报告，原证据无变化；后续正常文件仍能选。 | 刷新后集合与原报告字段。 |

### 后置条件

- 所有无效文件被拒绝，原历史保留。

### 清理与数据保留

- 保留实际下载文件、测试导入记录及核对证据；清除页面筛选并关闭详情，不私下删除报告。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 本用例参数化共享拒绝/无写入判据，但每文件必须单独留下结果，不能一项通过代替全部。

## UI-IO-011

**payload checksum损坏独立拒绝**

修订：1；优先级：P0；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-IO-04](COVERAGE_MATRIX.md#f-io-04)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01), [TD-IO-02](TEST_DATA.md#td-io-02)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- CHECKSUM_BAD.csv保留旧SHA；原case201.actual=403。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 只读检查坏文件，证明确有payload405与旧SHA不匹配。 | 其它header、record顺序、ID均合法；故障只在checksum。 | 文件差异与独立SHA结果。 |
| 2 | 通过Import CSV上传CHECKSUM_BAD.csv。 | 明确payload checksum mismatch或等效校验失败，不误称合法内容身份冲突。 | 实际错误与文件路径。 |
| 3 | 重新打开原报告201并核对库集合。 | actual仍403；未生成新报告或覆盖原body。 | 前后字段与ID差集。 |

### 后置条件

- 原报告保留，坏输入不写入历史。

### 清理与数据保留

- 保留实际下载文件、测试导入记录及核对证据；清除页面筛选并关闭详情，不私下删除报告。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-IO-012

**恰64MiB合法CSV输入边界**

修订：1；优先级：P2；套件：Extended；类型：positive, boundary；状态：NOT_RUN。

功能：[F-IO-04](COVERAGE_MATRIX.md#f-io-04)。数据：[TD-IO-05](TEST_DATA.md#td-io-05)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 专用测试资源允许大文件；size/hash/规范已由标准库准备检查；原ID尚不存在。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 只读检查EXACT文件大小和合法性。 | 文件精确67108864字节，payload checksum正确，canonical report本身不超限。 | 大小断言、SHA和结构检查。 |
| 2 | 真实Import CSV上传该文件，记录从选择到结果的耗时。 | 边界内文件被接受，ui-fixture-size-exact-v1出现；如浏览器卡死/错误如实失败，不能因文案smaller随意改判拒绝正确。 | 文件选择、耗时、结果ID或真实错误。 |
| 3 | 在UI确认原ID及fixture非硬件身份，可用时重新导出检查padding。 | 恢复内容与原文件一致，未截断padding、未制造case；0 case不算硬件PASS。 | 原ID、padding长度及0-case证据。 |

### 后置条件

- 可能保留约64MiB测试报告和下载；事先已有批次存储授权。

### 清理与数据保留

- 保留实际下载文件、测试导入记录及核对证据；清除页面筛选并关闭详情，不私下删除报告。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 无足够资源/保存授权时BLOCKED，不降低尺寸冒充边界通过；不自动删除大报告。

## UI-IO-013

**64MiB加1字节被拒绝**

修订：1；优先级：P1；套件：Extended；类型：negative, boundary；状态：NOT_RUN。

功能：[F-IO-04](COVERAGE_MATRIX.md#f-io-04)。数据：[TD-IO-05](TEST_DATA.md#td-io-05)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- OVERSIZE文件精确67108865字节；记录原报告库基线。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 只读核对OVERSIZE是EXACT末尾追加1字节LF，实际大小正确。 | 与边界文件仅长度+1，原payload内容及SHA不变。 | 字节大小与文件差异。 |
| 2 | 真实Import CSV选择OVERSIZE。 | 因64MiB限制拒绝；不能开始部分恢复或创建报告。 | 上传错误与耗时。 |
| 3 | 核对库集合及已存在EXACT/其它原报告。 | 无新增/覆盖；原报告仍可打开。 | ID差集和原字段截图。 |

### 后置条件

- 超限输入不持久化成报告。

### 清理与数据保留

- 保留实际下载文件、测试导入记录及核对证据；清除页面筛选并关闭详情，不私下删除报告。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 只能通过真实文件选择/上传触发；不改Content-Length或直接请求接口。

## UI-IO-014

**取消文件选择及同文件失败后可重试**

修订：1；优先级：P1；套件：Core；类型：negative, recovery；状态：NOT_RUN。

功能：[F-IO-02](COVERAGE_MATRIX.md#f-io-02)。数据：[TD-IO-01](TEST_DATA.md#td-io-01), [TD-IO-02](TEST_DATA.md#td-io-02)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 原报告基线明确；合法下载及checksum坏文件存在。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 点Import CSV打开原生文件选择器再Cancel。 | 没有上传、toast成功或库变更；原详情不被关闭/覆盖。 | 选择器取消前后界面与集合。 |
| 2 | 上传CHECKSUM_BAD，待失败后再选择同一文件。 | 两次均真实触发并报校验错误；file input重置，不因同文件选择而无反应。 | 两次选择/错误时间与文件名。 |
| 3 | 随后选择合法TD-IO-01。 | 正常接受/幂等，报告内容无损；失败未毒化上传状态。 | 恢复结果及report ID。 |

### 后置条件

- 保留原报告及错误记录。

### 清理与数据保留

- 保留实际下载文件、测试导入记录及核对证据；清除页面筛选并关闭详情，不私下删除报告。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。

## UI-IO-015

**真实浏览器离线导出失败与恢复**

修订：1；优先级：P1；套件：Extended；类型：negative, recovery；状态：NOT_RUN。

功能：[F-IO-01](COVERAGE_MATRIX.md#f-io-01)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 浏览器正常UI支持网络Offline/Online；目标报告已加载；不停止服务器。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 通过浏览器正常设置切Offline，再点Export→CSV。 | 真实下载请求失败，有错误而非虚假prepared成功；无新文件，原详情保留。 | Offline设置、错误、下载列表时间。 |
| 2 | 恢复Online并等待连接恢复。 | 已有report ID/选择保留，页面可继续操作。 | Online设置与当前报告ID。 |
| 3 | 再次点Export→CSV并实际保存。 | 本次成功产生合法完整CSV；内容属于同一报告。 | 新下载记录、文件内容与ID。 |

### 后置条件

- 最终浏览器Online，保留成功文件和失败证据。

### 清理与数据保留

- 恢复网络设置；不重启或停止服务，不删除文件/报告。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 没有正常浏览器网络设置时BLOCKED；不能注入fetch错误、伪造HTTP响应或调用接口造错。

## UI-IO-016

**下载HTML的搜索、组合筛选、分页与Detail**

修订：1；优先级：P1；套件：Core；类型：positive, negative, boundary, accessibility；状态：NOT_RUN。

功能：[F-IO-05](COVERAGE_MATRIX.md#f-io-05)。数据：[TD-REP-01](TEST_DATA.md#td-rep-01)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- UI-IO-003实际下载的205观察HTML已在浏览器打开；明确这是本地文件。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在本地HTML设Target=UI_BOARD_B、Status=PASS，搜索UI-CASE-0102，再改为UI-CASE-0201。 | 前者唯一0102；后者0（Target/Status交集不满足）；清空条件恢复205；无独立Instruction下拉。 | 本地URL、各条件及预期/实际IDs。 |
| 2 | Rows per page分别选25/50/100，使用Next/Previous核对首尾和末页。 | 205条时页数分别9/5/3，末页均5条；切页大小复位第一页；各页并集205且无重复。 | 每种大小的页码、首末ID与全集核对。 |
| 3 | 用键盘激活某行Detail，核对raw后点Close并再次打开后Esc。 | modal显示该行input/expected/actual/measurement精确证据，Close/Esc关闭；配置details可展开；不把ns值冒充Mean cycles。 | Detail内容、按钮/焦点、关闭状态及配置。 |

### 后置条件

- 只操作本地已下载HTML，无服务器数据更改。

### 清理与数据保留

- 清除本地HTML筛选或关闭该下载标签；保留文件和证据。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 泛用HTML仅公开Search/Target/Status，不能按原生timing_report假设独立group/Instruction控件；若某浏览器阻止本地脚本，记录BLOCKED而不改浏览器安全开关或重建文件。

## UI-IO-017

**CSV展示防公式与canonical typed值无损**

修订：1；优先级：P1；套件：Core；类型：positive, negative, boundary；状态：NOT_RUN。

功能：[F-IO-01](COVERAGE_MATRIX.md#f-io-01), [F-IO-02](COVERAGE_MATRIX.md#f-io-02)。数据：[TD-IO-06](TEST_DATA.md#td-io-06)。

### 前置条件

- 用户已打开目标版本浏览器UI；执行批次授权已覆盖本例所列副作用；当前文档编写轮不执行。
- 公式外观fixture已通过UI导入，明确这些只是测试字符串。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 打开fixture并查看三例Detail，随后真实导出CSV。 | 原case IDs、'=1+1'/'-7'字符串和大整数逐字精确；下载确实来自该报告。 | 三行Detail和下载文件。 |
| 2 | 只读解析下载的展示列与payload_json。 | =、+、@开头的展示case_id和负target前有安全撇号；payload保留原字符串与精确integer，不把展示转义写回canonical。 | 展示列/typed payload逐字段对照。 |
| 3 | 用该下载CSV经Import CSV再次上传并复核Detail。 | 幂等/正常恢复后原字符和类型证据保留，没有执行电子表格公式或丢值。 | 导入结果、原ID及三例内容。 |

### 后置条件

- 保留fixture、CSV与安全字符证据。

### 清理与数据保留

- 保留实际下载文件、测试导入记录及核对证据；清除页面筛选并关闭详情，不私下删除报告。

### 限制与条件不足处理

- 只用真实浏览器点击、键盘、文件选择、上传、下载及文件内容检查；禁止直接API/fetch、控制台脚本、修改DOM、模拟响应。
- 前提、fixture或自然故障条件不足时记BLOCKED及原因；不得mock补覆盖，不得安装依赖或私下删除历史。
- 不在启用公式执行的电子表格里打开输入；此测试检验文件/字符语义，不运行任何公式。
