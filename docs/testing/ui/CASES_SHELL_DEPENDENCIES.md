# 完整 UI 用例：全局界面、依赖与生命周期

文档 ID：`UI-CASES-SHELL-DEPENDENCIES`。Schema：1.0。

由对应 JSON 生成；每例当前均为 NOT_RUN。用例中的操作和预期是未来执行规范，不是已观察结果。
参数化变体须逐项记录；条件未满足时按限制项登记 BLOCKED，不算通过。参见 [统一标准](TEST_CASE_STANDARD.md)。

| ID | 标题 | 优先级 | 套件 | 类型 |
| --- | --- | --- | --- | --- |
| [UI-SHELL-001](#ui-shell-001) | 六个可见导航页实际切换 | P0 | Smoke | positive |
| [UI-SHELL-002](#ui-shell-002) | 品牌入口返回Run tests | P1 | Core | positive |
| [UI-SHELL-003](#ui-shell-003) | 页面hash重新加载和浏览器历史 | P1 | Core | positive, recovery |
| [UI-SHELL-004](#ui-shell-004) | 未知hash安全回退 | P2 | Core | negative |
| [UI-SHELL-005](#ui-shell-005) | 折叠侧栏后的真实图标导航 | P1 | Core | positive, accessibility |
| [UI-SHELL-006](#ui-shell-006) | 侧栏偏好跨页面和reload保留 | P2 | Core | positive, recovery |
| [UI-SHELL-007](#ui-shell-007) | 侧栏展开折叠中间帧footer稳定 | P2 | Core | positive |
| [UI-SHELL-008](#ui-shell-008) | Switch appearance切换及偏好保留 | P1 | Core | positive, recovery |
| [UI-SHELL-009](#ui-shell-009) | 七个真实tooltip的hover和focus内容 | P1 | Core | positive, accessibility |
| [UI-SHELL-010](#ui-shell-010) | tooltip固定、重复点击和三种关闭方式 | P2 | Core | negative, accessibility |
| [UI-SHELL-011](#ui-shell-011) | 长tooltip在窄视口的可读和关闭 | P2 | Extended | boundary, accessibility |
| [UI-SHELL-012](#ui-shell-012) | Skip to workspace保留当前业务页 | P1 | Core | accessibility, negative |
| [UI-SHELL-013](#ui-shell-013) | 键盘可达、焦点和禁用控件语义 | P1 | Core | accessibility |
| [UI-SHELL-014](#ui-shell-014) | 700px导航断点边界 | P2 | Extended | boundary |
| [UI-SHELL-015](#ui-shell-015) | instruction grid桌面、手机和窄手机布局 | P2 | Extended | boundary |
| [UI-SHELL-016](#ui-shell-016) | Refresh data刷新真实记录且不产生新任务 | P0 | Smoke | positive |
| [UI-SHELL-017](#ui-shell-017) | 200%缩放后的workspace与局部滚动 | P2 | Extended | boundary, accessibility |
| [UI-DEP-001](#ui-dep-001) | Core framework真实readiness与Activity一致 | P0 | Smoke | positive |
| [UI-DEP-002](#ui-dep-002) | Native board execution真实readiness与所有权事实 | P0 | Smoke | positive |
| [UI-DEP-003](#ui-dep-003) | Upstream ACT4真实检查遵守不构建限制 | P1 | Core | positive, negative |
| [UI-DEP-004](#ui-dep-004) | Console environment真实检查与禁止安装清理 | P1 | Core | positive, negative |
| [UI-DEP-005](#ui-dep-005) | 依赖details在真实轮询更新中保持可读 | P1 | Core | positive, accessibility |
| [UI-DEP-006](#ui-dep-006) | 四profile证据隔离与新检查替换 | P1 | Core | positive, recovery |
| [UI-DEP-007](#ui-dep-007) | All dependencies真实四项聚合检查 | P0 | Smoke | positive, negative |
| [UI-DEP-008](#ui-dep-008) | 较新All证据继承与更新单项覆盖 | P1 | Core | positive, recovery |
| [UI-DEP-009](#ui-dep-009) | 外部或无所有权环境拒绝安装与清理 | P1 | Extended | negative |
| [UI-DEP-010](#ui-dep-010) | Clear Cancel不提交删除且可观察环境保持 | P1 | Core | negative, recovery |
| [UI-DEP-011](#ui-dep-011) | Clear Escape不提交删除且清除待确认状态 | P1 | Core | negative, accessibility, recovery |
| [UI-DEP-012](#ui-dep-012) | 清理dialog过期证据被真实并发失效 | P1 | Extended | negative |
| [UI-DEP-013](#ui-dep-013) | 真实忙碌期间禁止安装和清理 | P1 | Extended | negative |
| [UI-DEP-014](#ui-dep-014) | All与Upstream不能进入清理确认 | P1 | Core | negative |
| [UI-DEP-015](#ui-dep-015) | Core实际安装和真实后检预留 | P1 | Extended | positive, recovery |
| [UI-DEP-016](#ui-dep-016) | Native实际安装与外部环境保护预留 | P1 | Extended | positive, negative, recovery |
| [UI-DEP-017](#ui-dep-017) | All实际安装与逐profile后检预留 | P1 | Extended | positive, recovery |
| [UI-DEP-018](#ui-dep-018) | 实际清理独占Core或Native及恢复预留 | P1 | Extended | positive, recovery |
| [UI-DEP-019](#ui-dep-019) | 真实All check取消和NOT_RUN边界 | P1 | Extended | negative, recovery |
| [UI-DEP-020](#ui-dep-020) | 旧服务隐藏All capability | P2 | Extended | negative |
| [UI-REC-001](#ui-rec-001) | 正常页面加载建立真实session | P0 | Smoke | positive |
| [UI-REC-002](#ui-rec-002) | 真实断线保留已有依赖证据 | P1 | Extended | negative, recovery |
| [UI-REC-003](#ui-rec-003) | 恢复连接后继续同job且不重复提交 | P1 | Extended | recovery |
| [UI-REC-004](#ui-rec-004) | 浏览器回前台恢复真实任务更新 | P2 | Core | recovery |
| [UI-LIFE-001](#ui-life-001) | Stop console service真实停机预留 | P1 | Extended | positive, recovery |
| [UI-LIFE-002](#ui-life-002) | 独立worker跨console停机继续预留 | P1 | Extended | positive, recovery |
| [UI-DB-001](#ui-db-001) | 默认隐藏Test database导航与报告来源 | P1 | Core | negative |
| [UI-DB-002](#ui-db-002) | 直接#database跳转被默认门控拦截 | P1 | Core | negative |
| [UI-DB-003](#ui-db-003) | 正常刷新和session重建后数据库继续隐藏 | P2 | Core | negative, recovery |
| [UI-DEP-021](#ui-dep-021) | Upstream预置镜像实际安装成功与工具后检 | P1 | Extended | positive, recovery |
| [UI-DEP-022](#ui-dep-022) | 真实受管安装失败保留错误与实际后检 | P1 | Extended | negative, recovery |
| [UI-DEP-023](#ui-dep-023) | All实际安装中途取消及逐profile后检 | P1 | Extended | negative, recovery |

## UI-SHELL-001

**六个可见导航页实际切换**

修订：1；优先级：P0；套件：Smoke；类型：positive；状态：NOT_RUN。

功能：[F-SHELL-01](COVERAGE_MATRIX.md#f-shell-01)。数据：[TD-SHELL-01](TEST_DATA.md#td-shell-01)。

### 前置条件

- 控制台通过当前真实浏览器入口正常连接。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 依次点击Run tests、Activity、Reports、Devices & models、Test assets、Dependencies；每次等待页面实际数据或明确空状态。 | 只有目标view可见，未出现永久Loading、空白覆盖或其他view叠加。 | 每页截图，记录目标页和实际加载/空状态。 |
| 2 | 每页核对地址hash、页面h1、breadcrumb、浏览器标题和活动导航项。 | 五处指向同一功能页；返回前页后业务内容仍可正常显示。 | 逐页记录hash和五处对应值。 |

### 后置条件

- 不产生run、安装、清理或数据库任务。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-SHELL-002

**品牌入口返回Run tests**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-SHELL-01](COVERAGE_MATRIX.md#f-shell-01)。数据：[TD-SHELL-01](TEST_DATA.md#td-shell-01)。

### 前置条件

- 已正常显示Dependencies页。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 点击左上RISC-V Tests品牌或折叠状态RV标志。 | 实际转到Run tests，hash为#run，h1与breadcrumb同步。 | 点击前后页面和地址截图。 |
| 2 | 使用左侧Dependencies再返回原页。 | Dependencies内容能正常显示；品牌导航未创建新任务。 | 原依赖证据/空状态与Activity记录对照。 |

### 后置条件

- 仅改变当前页面。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-SHELL-003

**页面hash重新加载和浏览器历史**

修订：1；优先级：P1；套件：Core；类型：positive, recovery；状态：NOT_RUN。

功能：[F-SHELL-01](COVERAGE_MATRIX.md#f-shell-01)。数据：[TD-SHELL-01](TEST_DATA.md#td-shell-01)。

### 前置条件

- Activity和Dependencies可从真实UI到达。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 从Activity转Dependencies，使用浏览器Back，再Forward。 | 每次hash、标题、活动项和实际页面均与历史目标一致。 | 两次历史操作的地址和页面截图。 |
| 2 | 在#dependencies用浏览器Reload，等待session和数据加载。 | 仍打开Dependencies并恢复真实已有依赖证据，不重复创建检查任务。 | 刷新后页面及Activity同job ID对照。 |

### 后置条件

- 原维护任务不因reload被重新提交。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-SHELL-004

**未知hash安全回退**

修订：1；优先级：P2；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-SHELL-01](COVERAGE_MATRIX.md#f-shell-01)。数据：[TD-SHELL-01](TEST_DATA.md#td-shell-01)。

### 前置条件

- 当前服务页面可正常加载。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 通过浏览器地址栏将同一控制台地址片段改为#ui-invalid-view并访问。 | 显示Run tests作为未知view回退；不显示空页面或隐藏的database。 | 实际地址、h1、breadcrumb、活动导航截图。 |
| 2 | 点击Dependencies，再用正常导航返回Run tests。 | 路由仍可继续工作，无导航卡死。 | 后续两页实际内容截图。 |

### 后置条件

- hash可能保留未知值直到下一次正常导航；不把未知hash必须改写为#run作为额外要求。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-SHELL-005

**折叠侧栏后的真实图标导航**

修订：1；优先级：P1；套件：Core；类型：positive, accessibility；状态：NOT_RUN。

功能：[F-SHELL-02](COVERAGE_MATRIX.md#f-shell-02)。数据：[TD-SHELL-01](TEST_DATA.md#td-shell-01), [TD-SHELL-02](TEST_DATA.md#td-shell-02)。

### 前置条件

- 实际viewport宽度大于700px。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在Dependencies点击Collapse sidebar，悬停或键盘聚焦折叠后的Activity图标。 | 保留RV、导航图标、连接点、外观图标和Expand sidebar；Activity有可辨名称提示。 | 折叠状态与图标提示截图。 |
| 2 | 点击Activity图标，再点击Expand sidebar。 | 实际Activity内容加载，展开后标签恢复且当前项仍是Activity。 | 实际导航结果和展开后的当前项截图。 |

### 后置条件

- 业务数据不因折叠而改变。

### 清理与数据保留

- 恢复开始时侧栏状态。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-SHELL-006

**侧栏偏好跨页面和reload保留**

修订：1；优先级：P2；套件：Core；类型：positive, recovery；状态：NOT_RUN。

功能：[F-SHELL-02](COVERAGE_MATRIX.md#f-shell-02)。数据：[TD-SHELL-01](TEST_DATA.md#td-shell-01)。

### 前置条件

- 桌面宽度且浏览器允许正常本地偏好保存。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 将侧栏切换为与基线相反状态，导航到另一个可见业务页。 | 侧栏保持所选状态，导航实际可用。 | 导航前后侧栏截图。 |
| 2 | 浏览器Reload，等待页面加载，然后再次切换侧栏。 | 偏好在此浏览器保留；仍可再次切换，不出现无法展开状态。 | 刷新前后状态与再次切换证据。 |

### 后置条件

- 不声明已验证localStorage失败分支；没有正常UI形成失败条件时该分支未覆盖。

### 清理与数据保留

- 恢复原侧栏偏好。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-SHELL-007

**侧栏展开折叠中间帧footer稳定**

修订：1；优先级：P2；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-SHELL-02](COVERAGE_MATRIX.md#f-shell-02)。数据：[TD-SHELL-01](TEST_DATA.md#td-shell-01), [TD-SHELL-02](TEST_DATA.md#td-shell-02)。

### 前置条件

- 桌面宽度、页面可完整看到侧栏底部。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 连续执行一次折叠和展开，使用正常屏幕录制或连续截图记录完整动画过程。 | workspace随侧栏移动；toggle与导航图标高度稳定；footer、连接点、外观图标过程中不被文字换行顶起。 | 包含动画中间过程的录制或连续截图，不能只用终点截图。 |
| 2 | 动画结束后分别滚动业务页、再次操作导航和外观入口。 | 控件保持可用，无重叠、裁切导致不可点或异常页级横向滚动。 | 终态页面和实际操作结果截图。 |

### 后置条件

- 仅浏览器可视判断，不宣称脚本像素采样覆盖。

### 清理与数据保留

- 恢复原侧栏状态。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-SHELL-008

**Switch appearance切换及偏好保留**

修订：1；优先级：P1；套件：Core；类型：positive, recovery；状态：NOT_RUN。

功能：[F-SHELL-03](COVERAGE_MATRIX.md#f-shell-03)。数据：[TD-SHELL-01](TEST_DATA.md#td-shell-01)。

### 前置条件

- 桌面侧栏底部Switch appearance可达。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 点击Switch appearance，检查Dependencies状态、按钮和日志，再导航Activity。 | 实际主题切换，文本、焦点、状态和日志仍可读，跨页保持。 | 两页主题截图。 |
| 2 | 浏览器Reload并等待数据恢复，再切回基线主题。 | 所选主题在reload后保持，切回后恢复基线且业务记录不变。 | reload后和恢复后的截图。 |

### 后置条件

- 无新业务任务。

### 清理与数据保留

- 恢复开始时主题。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-SHELL-009

**七个真实tooltip的hover和focus内容**

修订：1；优先级：P1；套件：Core；类型：positive, accessibility；状态：NOT_RUN。

功能：[F-SHELL-04](COVERAGE_MATRIX.md#f-shell-04)。数据：[TD-SHELL-03](TEST_DATA.md#td-shell-03)。

### 前置条件

- Run tests与Dependencies正常可达。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 依次找到Test source、Samples per case、Parallel boards、Automatic reconnect attempts、Automatic restart的问号，以及Dependencies的两个问号；逐个hover。 | 七个实际help均显示与标签一致的说明；不存在的Action help主机不计入当前可达触发器。 | 七项标签和实际说明对应截图/记录。 |
| 2 | 移开指针，使用Tab逐个聚焦相应问号，再移焦到正常控件。 | focus可打开帮助，失焦关闭；问号不切换旁边switch或提交表单。 | 键盘focus与字段/开关未被改变的证据。 |

### 后置条件

- 未更改任何运行参数或switch。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-SHELL-010

**tooltip固定、重复点击和三种关闭方式**

修订：1；优先级：P2；套件：Core；类型：negative, accessibility；状态：NOT_RUN。

功能：[F-SHELL-04](COVERAGE_MATRIX.md#f-shell-04)。数据：[TD-SHELL-03](TEST_DATA.md#td-shell-03)。

### 前置条件

- Dependency profile help可见。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 点击问号固定tooltip，移开指针，再点击同一问号。 | 固定后可继续阅读；第二次点击关闭，业务选择不变。 | 两次点击前后tooltip与profile截图。 |
| 2 | 再次打开，分别用Escape和外部非业务空白处点击关闭；然后从一个help移到另一个help。 | 两种关闭均有效，同一时刻不残留多个旧tooltip。 | Escape、外部点击和切换help后的截图。 |

### 后置条件

- 没有启动dependency操作。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-SHELL-011

**长tooltip在窄视口的可读和关闭**

修订：1；优先级：P2；套件：Extended；类型：boundary, accessibility；状态：NOT_RUN。

功能：[F-SHELL-04](COVERAGE_MATRIX.md#f-shell-04)。数据：[TD-SHELL-02](TEST_DATA.md#td-shell-02), [TD-SHELL-03](TEST_DATA.md#td-shell-03)。

### 前置条件

- 可以通过正常浏览器UI取得约390px窄视口。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在窄视口打开Task status and environment readiness说明，正常滚动tooltip到末尾。 | 说明保持在viewport可读范围，所有段落和状态定义可达到，不因截断丢失Clear说明。 | tooltip顶部和末尾截图，记录实际viewport。 |
| 2 | 关闭后重新打开，滚动页面或通过正常窗口resize。 | 浮层正确关闭，不留固定位置残影；Dependencies仍可继续操作。 | 滚动/resize后页面和后续正常选择profile的证据。 |

### 后置条件

- 不通过脚本设置tooltip位置或尺寸。

### 清理与数据保留

- 恢复原窗口大小和缩放。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-SHELL-012

**Skip to workspace保留当前业务页**

修订：1；优先级：P1；套件：Core；类型：accessibility, negative；状态：NOT_RUN。

功能：[F-SHELL-01](COVERAGE_MATRIX.md#f-shell-01), [F-SHELL-05](COVERAGE_MATRIX.md#f-shell-05)。数据：[TD-SHELL-01](TEST_DATA.md#td-shell-01)。

### 前置条件

- 已显示Dependencies且当前焦点可通过正常Tab返回文档开头。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 用键盘Tab聚焦Skip to workspace，记录当前Dependencies，再按Enter。 | 跳过侧栏进入当前workspace；当前业务页应仍为Dependencies，不应意外切回Run tests。 | 操作前后h1、hash、焦点/滚动位置截图。 |
| 2 | 继续Tab到当前workspace首个可交互控件并操作profile选择。 | 焦点路径可继续完成当前页工作，不陷入隐藏页或失去焦点。 | 后续键盘到达控件及实际选择结果。 |

### 后置条件

- 静态风险：href=#main会被通用hash路由解释为未知页并回退Run；当前未实测，不预填FAIL。

### 清理与数据保留

- 恢复原页面。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-SHELL-013

**键盘可达、焦点和禁用控件语义**

修订：1；优先级：P1；套件：Core；类型：accessibility；状态：NOT_RUN。

功能：[F-SHELL-05](COVERAGE_MATRIX.md#f-shell-05)。数据：[TD-SHELL-01](TEST_DATA.md#td-shell-01)。

### 前置条件

- 控制台正常连接；未打开模态dialog。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 只用Tab、Shift+Tab、Enter、Space遍历可见导航、Refresh data、profile select、help与details。 | 焦点可见且顺序符合页面；导航和details实际生效，没有键盘死路。 | 键盘路径记录和关键焦点截图。 |
| 2 | 观察disabled安装/清理和Automatic restart；以正常键盘尝试到达和激活。 | 禁用控件不能触发业务操作；帮助按钮仍与其字段独立可达。 | Activity无新操作记录及字段状态证据。 |

### 后置条件

- 不解除disabled，不通过快捷键绕过准入。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-SHELL-014

**700px导航断点边界**

修订：1；优先级：P2；套件：Extended；类型：boundary；状态：NOT_RUN。

功能：[F-SHELL-02](COVERAGE_MATRIX.md#f-shell-02), [F-SHELL-06](COVERAGE_MATRIX.md#f-shell-06)。数据：[TD-SHELL-02](TEST_DATA.md#td-shell-02)。

### 前置条件

- 可取得约701px与700px真实viewport。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在701px桌面状态折叠侧栏，再将viewport调整至700px。 | 700px使用横向可滚动导航，桌面toggle隐藏；main不保留桌面空白侧栏偏移。 | 两侧断点截图和实际viewport记录。 |
| 2 | 横向滚动导航并进入Dependencies，再回到701px展开。 | 所有六页入口可到达；回桌面后偏好和展开入口有效，不发生内容被rail覆盖。 | 窄屏实际导航结果和回桌面截图。 |

### 后置条件

- 不以窗口外尺寸代替记录的viewport。

### 清理与数据保留

- 恢复原viewport和侧栏状态。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-SHELL-015

**instruction grid桌面、手机和窄手机布局**

修订：1；优先级：P2；套件：Extended；类型：boundary；状态：NOT_RUN。

功能：[F-SHELL-06](COVERAGE_MATRIX.md#f-shell-06)。数据：[TD-SHELL-02](TEST_DATA.md#td-shell-02)。

### 前置条件

- Run tests中真实instruction catalog已加载；只观察不启动run。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 分别在预登记1920px、1280px桌面和390px手机viewport查看instruction cards；无法取得的实例记BLOCKED，不缩减参数集。 | 桌面呈多列；390px采用两列；编号、instruction、case count顺序正确，文字不为塞入一行而缩小。 | 各viewport卡片截图与实际尺寸。 |
| 2 | 调整到370px再到369px，滚动检查首末卡片。 | ≤370px窄手机采用单列；卡片内容和checkbox可达，无页面横向溢出或首末卡片丢失。 | 边界和首末卡片截图。 |

### 后置条件

- 不改变组选项，不以静态CSS通过替代浏览器布局证据。

### 清理与数据保留

- 恢复原viewport。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-SHELL-016

**Refresh data刷新真实记录且不产生新任务**

修订：1；优先级：P0；套件：Smoke；类型：positive；状态：NOT_RUN。

功能：[F-SHELL-07](COVERAGE_MATRIX.md#f-shell-07)。数据：[TD-SHELL-04](TEST_DATA.md#td-shell-04)。

### 前置条件

- 已有可识别的真实列表记录或明确空状态。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 记录当前Activity最新job及Reports/Devices可见基线，点击顶部Refresh data并等待忙碌态结束。 | 按钮恢复可用；实际数据/空状态完成刷新，无永久busy；错误若存在应明示而非全局假成功。 | 刷新前后数据和按钮状态截图。 |
| 2 | 进入Activity核对任务数量及最新ID，再回Dependencies。 | 未因Refresh data新增run、check、install或clear任务；已有依赖证据仍对应原job。 | Activity前后ID与Dependencies metadata对照。 |

### 后置条件

- Refresh data不是浏览器Reload；不宣称已加载新静态资源。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-SHELL-017

**200%缩放后的workspace与局部滚动**

修订：1；优先级：P2；套件：Extended；类型：boundary, accessibility；状态：NOT_RUN。

功能：[F-SHELL-06](COVERAGE_MATRIX.md#f-shell-06), [F-SHELL-05](COVERAGE_MATRIX.md#f-shell-05)。数据：[TD-SHELL-01](TEST_DATA.md#td-shell-01), [TD-SHELL-02](TEST_DATA.md#td-shell-02)。

### 前置条件

- 可通过正常浏览器菜单调整缩放；依赖证据或列表有足够内容。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 记录基线缩放，通过浏览器正常菜单设为200%，检查导航、profile、按钮、日志和details。 | 文字、标签和动作仍可读可达；必要表格/日志在局部容器滚动，页面不出现无法到达的操作。 | 缩放值与关键内容截图。 |
| 2 | 键盘展开长details并滚动至末尾，再恢复原缩放。 | 内容末尾与主要操作可达；恢复后业务数据与选择保持。 | 末尾内容和恢复后的页面证据。 |

### 后置条件

- 不宣称已覆盖屏幕阅读器或所有浏览器平台。

### 清理与数据保留

- 恢复基线缩放、viewport。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-DEP-001

**Core framework真实readiness与Activity一致**

修订：1；优先级：P0；套件：Smoke；类型：positive；状态：NOT_RUN。

功能：[F-DEP-01](COVERAGE_MATRIX.md#f-dep-01), [F-DEP-02](COVERAGE_MATRIX.md#f-dep-02)。数据：[TD-DEP-01](TEST_DATA.md#td-dep-01)。

### 前置条件

- 服务连接；无维护变更占用。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择Core framework，点击Check readiness，等待新任务达到真实终态。 | 创建真实core check job；页面分别显示Task status和Environment readiness；不得把COMPLETED自动解释为READY。 | 开始、进行中如可观察、终态截图及metadata job ID。 |
| 2 | 展开实际checks与Dependency result metadata，再点View activities并打开同ID。 | profile、实际检查结果、任务终态、阶段和events与同job相符；缺失组件如实显示。 | Dependencies与Activity同job的对应证据。 |

### 后置条件

- 仅创建检查job、日志和events；不安装/删除环境。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-DEP-002

**Native board execution真实readiness与所有权事实**

修订：1；优先级：P0；套件：Smoke；类型：positive；状态：NOT_RUN。

功能：[F-DEP-01](COVERAGE_MATRIX.md#f-dep-01), [F-DEP-02](COVERAGE_MATRIX.md#f-dep-02)。数据：[TD-DEP-01](TEST_DATA.md#td-dep-01)。

### 前置条件

- 当前环境允许readiness探测，不打开serial或执行硬件测试。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择Native board execution，点击Check readiness，等待终态。 | 真实native检查完成或显示明确失败原因；环境NOT_READY也是有效结果，不自动修复。 | native job ID、实际readiness与检查项截图。 |
| 2 | 查看Environment paths、ownership、Install permitted、Clear permitted等实际有记录字段，再在Activity打开同job。 | SDK/工具/Python事实来自本任务；无记录字段不捏造；Activity状态和日志一致。 | 字段证据与同job Activity对照。 |

### 后置条件

- 不执行编译、刷写、serial连接或安装。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-DEP-003

**Upstream ACT4真实检查遵守不构建限制**

修订：1；优先级：P1；套件：Core；类型：positive, negative；状态：NOT_RUN。

功能：[F-DEP-01](COVERAGE_MATRIX.md#f-dep-01), [F-DEP-02](COVERAGE_MATRIX.md#f-dep-02)。数据：[TD-DEP-01](TEST_DATA.md#td-dep-01)。

### 前置条件

- 用户允许Upstream版本探测；当前不允许构建镜像。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择Upstream ACT4，仅点击Check readiness，等待实际结果。 | 真实检查Linux container engine和已有镜像工具版本；无镜像时如实NOT_READY，不自动pull或build。 | 检查项、reason、diagnostics和metadata job ID。 |
| 2 | 在Activity核对同job行动为check，并查看实际可用worker/diagnostics证据。 | 没有install/pull/build阶段；已有镜像可能出现docker run --rm --pull=never临时容器探测，不能误称完全不运行容器。 | 同job action、阶段和实际记录的命令证据；无记录时写明证据边界。 |

### 后置条件

- 不点击Install；不安装Docker/WSL；不读取用户配置补证据。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。
- 若用户进一步限制不运行任何容器，本例及All check需BLOCKED。

## UI-DEP-004

**Console environment真实检查与禁止安装清理**

修订：1；优先级：P1；套件：Core；类型：positive, negative；状态：NOT_RUN。

功能：[F-DEP-01](COVERAGE_MATRIX.md#f-dep-01), [F-DEP-04](COVERAGE_MATRIX.md#f-dep-04), [F-DEP-07](COVERAGE_MATRIX.md#f-dep-07)。数据：[TD-DEP-01](TEST_DATA.md#td-dep-01)。

### 前置条件

- 当前console正常运行。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择Console environment，点击Check readiness，等待真实终态并打开Activity同job。 | 实际检查console运行环境，readiness和Activity相符；显示launcher维护解释。 | ui profile、readiness、reason和Activity同job证据。 |
| 2 | 核对Install managed dependencies与Clear installed dependencies，用正常鼠标/键盘尝试激活禁用动作。 | 两者均不可执行，无install/clear任务；不能删除正在使用的console环境。 | 禁用状态和Activity无新增变更任务对照。 |

### 后置条件

- 未修改console运行环境。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-DEP-005

**依赖details在真实轮询更新中保持可读**

修订：1；优先级：P1；套件：Core；类型：positive, accessibility；状态：NOT_RUN。

功能：[F-DEP-02](COVERAGE_MATRIX.md#f-dep-02)。数据：[TD-DEP-01](TEST_DATA.md#td-dep-01)。

### 前置条件

- 真实依赖检查存在足够日志/检查项；可观察更新窗口。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在真实check运行期间展开Technical details、Full dependency diagnostics、Worker stdout and stderr、Persisted task events及Dependency result metadata；聚焦并滚动一个长输出。 | 各输出有明确来源，无输出时明确说明，不伪造日志。 | 展开面板、来源名称、同job ID和输出截图。 |
| 2 | 保持该面板等待真实轮询更新，再使用键盘继续阅读。 | 同job更新不意外折叠、不抢走日志焦点或重置阅读位置；新job不错误复用旧check披露内容。 | 更新前后面板开合、滚动位置与焦点录制/截图。 |

### 后置条件

- 未产生额外变更任务。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。
- 没有可观察轮询或长输出时相关断言BLOCKED，不注入日志或延迟。

## UI-DEP-006

**四profile证据隔离与新检查替换**

修订：1；优先级：P1；套件：Core；类型：positive, recovery；状态：NOT_RUN。

功能：[F-DEP-02](COVERAGE_MATRIX.md#f-dep-02)。数据：[TD-DEP-01](TEST_DATA.md#td-dep-01)。

### 前置条件

- 四单项已有真实检查终态。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 依次切换四单项并记录各自metadata job ID、profile和readiness。 | 证据对应所选profile，不串用其他单项结果。 | 四项ID/profile/readiness对照表。 |
| 2 | 在Core发起一次新的Check readiness，完成后切到Native再回Core。 | Core显示新job；Native保留其原实际证据，不被Core覆盖。 | 新旧Core ID及Native不变证据。 |

### 后置条件

- 只新增一次core check任务。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-DEP-007

**All dependencies真实四项聚合检查**

修订：1；优先级：P0；套件：Smoke；类型：positive, negative；状态：NOT_RUN。

功能：[F-DEP-03](COVERAGE_MATRIX.md#f-dep-03)。数据：[TD-DEP-02](TEST_DATA.md#td-dep-02)。

### 前置条件

- All dependencies由真实服务advertise且UI可选；允许Upstream版本探测。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择All dependencies，点击Check readiness并等待真实终态。 | 产生一个父maintenance job；四项均有真实readiness/action行，不因某项缺失或失败隐藏剩余profile。 | 父job ID、四项状态和整体状态截图。 |
| 2 | 逐项核对Core、Native、Upstream、Console行，再到Activity打开父job。 | 每行readiness和operation outcome独立；只有四项均实际READY才整体READY；Activity同父ID、阶段和日志一致，无捏造子job。 | 四行与父Activity详情对照。 |

### 后置条件

- 仅检查和临时版本探测，不安装、pull、build或删除。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-DEP-008

**较新All证据继承与更新单项覆盖**

修订：1；优先级：P1；套件：Core；类型：positive, recovery；状态：NOT_RUN。

功能：[F-DEP-03](COVERAGE_MATRIX.md#f-dep-03), [F-DEP-02](COVERAGE_MATRIX.md#f-dep-02)。数据：[TD-DEP-01](TEST_DATA.md#td-dep-01), [TD-DEP-02](TEST_DATA.md#td-dep-02)。

### 前置条件

- 先有真实单项检查，再有时间较新的完整All check。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | All check完成后逐个选择四单项，查看readiness、Evidence source与metadata。 | 各单项显示All中相应实际结果，提示共享父job/log，旧权限不继续作为当前证据。 | All四行与各单项同父ID对应记录。 |
| 2 | 再单独检查Core并等待终态；查看Core和另一个单项。 | Core切换到自己的较新job；另一个单项仍来自All，不混用旧新事实。 | 较新Core ID与其余All来源对照。 |

### 后置条件

- 只新增允许的check任务。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-DEP-009

**外部或无所有权环境拒绝安装与清理**

修订：1；优先级：P1；套件：Extended；类型：negative；状态：NOT_RUN。

功能：[F-DEP-04](COVERAGE_MATRIX.md#f-dep-04), [F-DEP-07](COVERAGE_MATRIX.md#f-dep-07)。数据：[TD-DEP-05](TEST_DATA.md#td-dep-05)。

### 前置条件

- 自然真实环境的当前readiness报告external/unowned且不允许变更。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择该Core或Native profile，完成真实Check readiness并查看ownership及permission事实。 | UI如实显示外部/无独占所有权与不允许安装、清理，不声称owned。 | 最新job ID、ownership和permission证据。 |
| 2 | 通过正常UI尝试激活禁用的Install与Clear，随后检查Activity。 | 不能提交变更、不能打开未经许可的删除确认；无新增install/clear任务。 | 操作前后Activity ID对照及禁用状态。 |

### 后置条件

- 外部SDK、Python和共享工具未被测试动作修改。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。
- 无真实external/unowned前置则BLOCKED，禁止改receipt制造。

## UI-DEP-010

**Clear Cancel不提交删除且可观察环境保持**

修订：1；优先级：P1；套件：Core；类型：negative, recovery；状态：NOT_RUN。

功能：[F-DEP-07](COVERAGE_MATRIX.md#f-dep-07)。数据：[TD-DEP-03](TEST_DATA.md#td-dep-03)。

### 前置条件

- 真实Core或Native满足清理准入；框架idle、证据完整，精确target已记录。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 记录当前profile、target、readiness、ownership和最新job；点击Clear installed dependencies，核对dialog内容与精确目标。 | dialog针对所选独占环境，包含永久删除、需重装及preserved范围，Cancel初始获焦。 | 基线和确认dialog截图，不点击确认按钮。 |
| 2 | 点击Cancel，观察dialog关闭和焦点，然后在Activity检查最近操作。 | 未提交clear job；焦点回Clear或profile；原profile与证据保持。 | 关窗后的焦点/页面和Activity无clear记录。 |
| 3 | 回该profile点击Check readiness并等待终态，与基线对比。 | 仅新增check，原环境路径、ownership和readiness等可观察事实保持；无Removed paths事实。 | 前后两次真实check及Activity对照。 |

### 后置条件

- Cancel只证明未提交清理及UI可观察状态保持，不证明文件逐字节一致。

### 清理与数据保留

- 如仍有dialog，仅使用Cancel关闭。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-DEP-011

**Clear Escape不提交删除且清除待确认状态**

修订：1；优先级：P1；套件：Core；类型：negative, accessibility, recovery；状态：NOT_RUN。

功能：[F-DEP-07](COVERAGE_MATRIX.md#f-dep-07)。数据：[TD-DEP-03](TEST_DATA.md#td-dep-03)。

### 前置条件

- 以新的完整readiness再次满足Core或Native清理准入。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 记录profile、target和当前job，打开Clear installed dependencies dialog，然后按Escape。 | dialog关闭，焦点回Clear或profile，无删除任务提交。 | 打开/关闭状态、焦点和Activity无clear证据。 |
| 2 | 重新打开dialog，核对目标仍来自当前新鲜证据，再按Escape。 | 重新打开有效，不保留上次过期pending；Escape可再次退出。 | 第二次dialog目标和退出证据。 |
| 3 | 重新Check readiness并与基线比对，同时检查Activity。 | 只有新check任务；环境路径、ownership、readiness等可观察事实保持，无clear任务。 | 前后readiness和Activity对照。 |

### 后置条件

- 不会以Esc能关窗替代实际未提交和后检。

### 清理与数据保留

- 如果仍有dialog，用Escape或Cancel关闭。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-DEP-012

**清理dialog过期证据被真实并发失效**

修订：1；优先级：P1；套件：Extended；类型：negative；状态：NOT_RUN。

功能：[F-DEP-07](COVERAGE_MATRIX.md#f-dep-07), [F-DEP-09](COVERAGE_MATRIX.md#f-dep-09)。数据：[TD-DEP-03](TEST_DATA.md#td-dep-03), [TD-DEP-04](TEST_DATA.md#td-dep-04)。

### 前置条件

- Core/Native可打开清理dialog；允许第二真实UI页形成新的独立readiness任务。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在第一页打开Clear dialog并记录精确target；第二真实UI页面仅发起允许的Check readiness，使框架真实busy或证据更新。 | 第二页有真实新check job，不使用API、DOM或伪造事件。 | 两个页面与新job的对应截图。 |
| 2 | 回第一页等待实际轮询；观察dialog和清理错误提示，检查Activity。 | 旧确认失效并关闭或被拒绝，要求重新检查；无clear提交。 | 失效提示、关闭状态与Activity无clear证据。 |
| 3 | 等待check结束，在第一页完成新鲜检查，重新打开dialog再Cancel。 | 只有基于新证据才可重新进入确认，旧快照不可复用。 | 新job、重新打开的target和取消后记录。 |

### 后置条件

- 不点击任何真实删除确认。

### 清理与数据保留

- 关闭额外测试页，保留原浏览器入口；确认dialog均取消。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。
- 无法形成真实并发/更新窗口则BLOCKED；不人为延迟服务。

## UI-DEP-013

**真实忙碌期间禁止安装和清理**

修订：1；优先级：P1；套件：Extended；类型：negative；状态：NOT_RUN。

功能：[F-DEP-04](COVERAGE_MATRIX.md#f-dep-04), [F-DEP-09](COVERAGE_MATRIX.md#f-dep-09)。数据：[TD-DEP-03](TEST_DATA.md#td-dep-03), [TD-DEP-04](TEST_DATA.md#td-dep-04)。

### 前置条件

- 有满足准入的Core/Native证据；允许形成真实活动check或已有授权Offline self-test。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 从真实UI发起允许任务，在Activity确认实际ACTIVE，再回原Core/Native profile。 | 框架busy状态是真实job，不依赖伪造；变更按钮按忙碌规则禁用。 | Activity ACTIVE ID及Dependencies按钮/说明截图。 |
| 2 | 用正常UI尝试Install与Clear并检查Activity；等待任务真实终态后刷新证据。 | 忙碌期间无变更任务；idle且新鲜权限成立后恢复正常准入，未误用旧busy或旧权限。 | 尝试前后任务ID及终态后按钮状态。 |

### 后置条件

- 只运行已授权的非硬件任务；不为测试点击变更动作。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。
- 任务窗口不足则BLOCKED，不能仅凭静态禁用断言并发通过。

## UI-DEP-014

**All与Upstream不能进入清理确认**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-DEP-03](COVERAGE_MATRIX.md#f-dep-03), [F-DEP-07](COVERAGE_MATRIX.md#f-dep-07)。数据：[TD-DEP-01](TEST_DATA.md#td-dep-01), [TD-DEP-02](TEST_DATA.md#td-dep-02)。

### 前置条件

- All真实可选，Upstream有实际检查结果。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择All，完成或显示其真实检查；核对Clear及Select an individual profile说明，尝试正常激活。 | Clear不可用，不打开dialog、不产生清理任务。 | All状态、说明与Activity对照。 |
| 2 | 选择Upstream ACT4并核对Clear与共享container policy，再尝试正常激活。 | 共享镜像/engine不被认领为独占环境，Clear始终不可执行，无clear任务。 | Upstream policy、禁用状态和无clear记录。 |

### 后置条件

- 不对disabled按钮编程点击，不调用aggregate clear API。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-DEP-015

**Core实际安装和真实后检预留**

修订：1；优先级：P1；套件：Extended；类型：positive, recovery；状态：NOT_RUN。

功能：[F-DEP-05](COVERAGE_MATRIX.md#f-dep-05)。数据：[TD-DEP-06](TEST_DATA.md#td-dep-06)。

### 前置条件

- 当前不满足执行许可；未来需执行批次授权覆盖且暂缓明确解除真实Core安装且自然存在eligible missing managed依赖。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 未来获得许可后，先以UI完成Core Check readiness，确认最新missing、ownership和Install permitted；不符合则停止。 | 安装准入来自真实新鲜证据，未安装前不写READY或PASS。 | 安装前job ID、missing及permission截图。 |
| 2 | 仅在明确许可下点击Install managed dependencies，跟踪真实Activity至终态，再执行Check readiness。 | 安装job、日志、operation outcome与真实后检一致；只有实际安装成功且后检READY才判本成功路径PASS。失败保持失败事实，不因后检READY掩盖安装错误。 | 安装job及后检job对应证据。 |

### 后置条件

- 当前必须保持NOT_RUN；执行后记录真实安装副作用与未解决缺失。

### 清理与数据保留

- 未来仅按另行批准恢复方案处理，不自动删除安装。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。
- 本轮不得执行安装；未授权记BLOCKED，不能以UI-DEP-009或按钮状态替代。

## UI-DEP-016

**Native实际安装与外部环境保护预留**

修订：1；优先级：P1；套件：Extended；类型：positive, negative, recovery；状态：NOT_RUN。

功能：[F-DEP-05](COVERAGE_MATRIX.md#f-dep-05)。数据：[TD-DEP-06](TEST_DATA.md#td-dep-06)。

### 前置条件

- 当前不满足执行许可；未来需执行批次授权覆盖且暂缓明确解除Native安装，实际为可受管缺失环境且非adopted external。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 未来获准后从Native真实readiness核对SDK、tools、Python路径和ownership/permission。 | 任一采用外部只读环境或不允许安装时不提交；需要的宿主OS prerequisites明确显示。 | 真实Native前检路径/permission和阻断原因。 |
| 2 | 只有全满足已授权条件才通过UI安装，跟踪Activity，然后真实重新检查Native。 | 实际安装成功且真实Native后检READY才满足本成功路径；失败或BLOCKED理由及后检如实保留，不能替代安装成功。不得打开serial、编译硬件测试或修改外部SDK/Python。 | 安装任务、后检任务、实际日志和preserved事实。 |

### 后置条件

- 当前保持NOT_RUN，不能声称外部文件已逐字节验证。

### 清理与数据保留

- 未来按独立获准的恢复方案处理。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。
- 本轮不安装Native或OS prerequisites；缺条件明确BLOCKED。

## UI-DEP-017

**All实际安装与逐profile后检预留**

修订：1；优先级：P1；套件：Extended；类型：positive, recovery；状态：NOT_RUN。

功能：[F-DEP-06](COVERAGE_MATRIX.md#f-dep-06)。数据：[TD-DEP-02](TEST_DATA.md#td-dep-02), [TD-DEP-07](TEST_DATA.md#td-dep-07)。

### 前置条件

- 当前不可执行；未来执行批次覆盖All安装且用户暂缓已明确解除。
- Upstream不构建限制仍须满足；若All可能build且无法从正常既有证据保证合规，则BLOCKED，不执行。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 未来条件成立后选择All dependencies，执行真实Check readiness，记录四项missing、readiness、ownership及eligible install证据；逐项核对既有运行说明与Upstream限制。 | 只有存在真实eligible missing项且批次覆盖全部可能变更才继续；不能从按钮存在推断安装已完成。 | 四项前检、父check ID、安装准入与Upstream边界证据。 |
| 2 | 在条件确实满足的授权批次内点击Install managed dependencies，跟踪一个真实父Activity直到终态，查看各profile operation和diagnostics。 | 顺序处理四项；READY项SKIPPED；只尝试允许的缺失受管项；Console只检查且SKIPPED；失败不阻止其余可处理结果被记录。 | 父install job ID、四行operation、实际阶段和日志。 |
| 3 | 安装结束后执行All Check readiness，再对有尝试的profile查看/执行单项后检，与安装行readiness和父job核对。 | 逐profile后检反映实际环境；只有四项实际READY才aggregate READY；安装ERROR仍保留，即使后检READY；单项证据来源与最新真实任务相符。 | 安装与后检两个父ID、受影响单项后检和失败保留对照。 |

### 后置条件

- 当前保持NOT_RUN；在现有限制下无法满足完整前置时结果为BLOCKED，不进入安装成功PASS分子。
- 不把任务COMPLETED、允许按钮或人工遵守限制当作All安装成功。

### 清理与数据保留

- 保留实际安装、检查、错误和日志证据；不自动删除环境或共享镜像，按批次已批准恢复策略处理。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 执行批次必须覆盖所需动作且用户对此动作的暂缓已明确解除；条件缺失记录BLOCKED。不得为测试前置修改应用或配置，归档保持暂停。
- 当前禁止点击All Install；用户Upstream不构建要求持续生效，不能改应用/配置绕开。
- 该用户限制不是应用现有拒绝分支；UI没有逐profile排除入口，不能把人工遵守限制计为应用拒绝功能PASS。

## UI-DEP-018

**实际清理独占Core或Native及恢复预留**

修订：1；优先级：P1；套件：Extended；类型：positive, recovery；状态：NOT_RUN。

功能：[F-DEP-08](COVERAGE_MATRIX.md#f-dep-08)。数据：[TD-DEP-08](TEST_DATA.md#td-dep-08)。

### 前置条件

- 当前不可执行；未来执行批次授权覆盖且暂缓明确解除删除、精确target、保留范围与恢复方案均确认。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 未来许可成立后完成新鲜readiness，在Clear dialog逐字核对profile、精确目标和preserved范围。 | 只允许指定独占Core/Native目标；任何不匹配则Cancel，不能继续。 | 前检job、目标和确认内容证据。 |
| 2 | 仅在另行授权下点击确认，跟踪真实clear job终态，再重新Check readiness。 | 实际operation、Removed paths、Preserved items、后检和Activity同事实；已清环境不再被误报原READY。 | clear任务、removed/preserved、后检job对照。 |
| 3 | 按获准方案从正常入口恢复，再做readiness后检。 | 恢复后真实可用性得到确认，不能只凭安装任务COMPLETED收尾。 | 恢复记录和最终readiness。 |

### 后置条件

- 当前NOT_RUN；Cancel/Escape通过不代表此项通过。

### 清理与数据保留

- 未来按获准恢复计划执行；如失败保留事实并上报，不自创删除路径。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。
- 本轮不点击真正Clear确认；不能从UI证明全部保留文件逐字节未变。

## UI-DEP-019

**真实All check取消和NOT_RUN边界**

修订：1；优先级：P1；套件：Extended；类型：negative, recovery；状态：NOT_RUN。

功能：[F-DEP-03](COVERAGE_MATRIX.md#f-dep-03), [F-DEP-09](COVERAGE_MATRIX.md#f-dep-09)。数据：[TD-DEP-02](TEST_DATA.md#td-dep-02), [TD-DEP-04](TEST_DATA.md#td-dep-04)。

### 前置条件

- All可用且实际检查有足够运行窗口；仅检查、无安装。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 通过UI发起All Check readiness，立即到Activity打开真实父job，在ACTIVE时点Cancel。 | 显示Cancellation requested，不能立即声称worker已停止；重复取消受限。 | 父ID、取消前状态和取消请求后状态。 |
| 2 | 等待实际终态再回All，逐行核对已完成、当前及未处理profile。 | 取消在安全profile边界生效；未处理项NOT_RUN，已得证据保留；父任务与Dependencies一致。 | 终态、四行readiness/operation和events对照。 |

### 后置条件

- 若任务先完成导致未能取消，记录BLOCKED/未观察，不能算取消成功。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。
- 不通过安装制造长任务，不注入延迟或伪造CANCELLED。

## UI-DEP-020

**旧服务隐藏All capability**

修订：1；优先级：P2；套件：Extended；类型：negative；状态：NOT_RUN。

功能：[F-DEP-10](COVERAGE_MATRIX.md#f-dep-10)。数据：[TD-DEP-09](TEST_DATA.md#td-dep-09)。

### 前置条件

- 用户已提供真实正常运行的旧服务浏览器入口；当前不安装或启动。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在该真实旧服务通过Dependencies正常UI查看profile选项。 | All dependencies隐藏且不可通过正常select选中，四单项仍可见。 | 服务可见版本及profile选项截图。 |
| 2 | 选择可用的Core，仅通过正常UI完成Check readiness并核对Activity。 | 单项功能仍工作，没有把unsupported All操作提交给旧服务。 | Core真实check和Activity证据。 |

### 后置条件

- 当前服务若支持All，本例条件不成立，不伪造旧服务。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。
- 不得移除feature字段、修改DOM或直调All接口。

## UI-REC-001

**正常页面加载建立真实session**

修订：1；优先级：P0；套件：Smoke；类型：positive；状态：NOT_RUN。

功能：[F-REC-01](COVERAGE_MATRIX.md#f-rec-01)。数据：[TD-SHELL-01](TEST_DATA.md#td-shell-01)。

### 前置条件

- 当前已有正常运行的用户浏览器控制台入口。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在当前真实入口用浏览器Reload，观察连接标记、版本和初始数据加载。 | 由Connecting过渡为Service connected，显示实际Framework版本，页面数据完成或明示错误。 | 连接状态、可见版本和数据截图。 |
| 2 | 导航Dependencies再点击Refresh data，观察实际数据和连接状态。 | session可支撑真实后续UI读取，不出现伪在线空壳或重复初始化任务。 | 后续页面加载结果与Activity任务对照。 |

### 后置条件

- 不读取或输出session token；精确403 retry分支仍未覆盖。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-REC-002

**真实断线保留已有依赖证据**

修订：1；优先级：P1；套件：Extended；类型：negative, recovery；状态：NOT_RUN。

功能：[F-REC-02](COVERAGE_MATRIX.md#f-rec-02)。数据：[TD-REC-01](TEST_DATA.md#td-rec-01), [TD-DEP-01](TEST_DATA.md#td-dep-01)。

### 前置条件

- 另行允许真实浏览器Offline条件；已有完整依赖检查证据。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 记录当前job ID与readiness，通过浏览器正常UI进入真实Offline，回控制台等待轮询或点击Refresh data。 | 显示Reconnecting或明确服务不可用；不声称新任务已成功提交。 | Offline设置、连接提示和错误截图。 |
| 2 | 在断线期间查看已有Dependencies和Activity显示，勿启动新run或安装。 | 已记录证据保留，刷新失败有说明；不把UNKNOWN、旧记录或空白当新READY。 | 断线前后同job证据对照。 |

### 后置条件

- 只验证真实失败条件，非合成响应。

### 清理与数据保留

- 通过浏览器正常UI恢复Online；继续UI-REC-003。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。
- 当前不执行Offline设置；不停止服务代替本前置。

## UI-REC-003

**恢复连接后继续同job且不重复提交**

修订：1；优先级：P1；套件：Extended；类型：recovery；状态：NOT_RUN。

功能：[F-REC-02](COVERAGE_MATRIX.md#f-rec-02), [F-REC-01](COVERAGE_MATRIX.md#f-rec-01)。数据：[TD-REC-01](TEST_DATA.md#td-rec-01)。

### 前置条件

- UI-REC-002或真实自然断线已形成；恢复条件允许且原job已记录。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 通过浏览器正常UI恢复Online，等待轮询，必要时点Refresh data。 | Service connected恢复，实际数据继续加载；原证据可追溯而非重建假结果。 | 恢复前后连接与同job截图。 |
| 2 | 进入Activity和Dependencies比对原job终态、events与readiness。 | 同job内容更新一致，没有因重连新增重复run/check/install/clear。 | 恢复前后任务ID和事件对照。 |

### 后置条件

- 环境若真实发生外部变化据实记录，不预设readiness恒定。

### 清理与数据保留

- 恢复基线浏览器联网设置。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-REC-004

**浏览器回前台恢复真实任务更新**

修订：1；优先级：P2；套件：Core；类型：recovery；状态：NOT_RUN。

功能：[F-REC-03](COVERAGE_MATRIX.md#f-rec-03)。数据：[TD-REC-02](TEST_DATA.md#td-rec-02)。

### 前置条件

- 已有允许的可在后台完成任务，当前job ID已记录。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在Activity打开该真实job后切到已有其他浏览器页，使控制台处于后台；不关闭服务。 | 不进行额外业务提交；任务由真实worker自行继续。 | 切后台前job ID、状态与时间记录。 |
| 2 | 回到原控制台前台，等待正常刷新，必要时用Refresh data。 | 同job显示最新实际状态/终态和events；无重复job，页面可继续操作。 | 回前台后同job记录和任务列表对照。 |

### 后置条件

- 不宣称已逐个验证所有隐藏期间轮询次数；只验证用户可见恢复结果。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-LIFE-001

**Stop console service真实停机预留**

修订：1；优先级：P1；套件：Extended；类型：positive, recovery；状态：NOT_RUN。

功能：[F-LIFE-01](COVERAGE_MATRIX.md#f-life-01)。数据：[TD-LIFE-01](TEST_DATA.md#td-life-01)。

### 前置条件

- 当前不可执行；未来维护窗口、业务idle、独立许可和正常恢复入口已确认；安排最后执行。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 未来获得许可后记录版本和业务基线，点击底部Stop console service。 | 真实发出停止动作，显示shutdown requested及独立worker继续说明，连接转为不可用。 | 点击、toast、连接状态和时间证据。 |
| 2 | 等待服务实际停止后用浏览器正常Reload验证不可连接，再由用户通过已确认的正式入口恢复。 | 不是仅本地改为红点；服务确实不可连接，恢复后session和真实页面数据重建。 | 停止后真实不可连接画面和恢复后的可见版本/数据。 |

### 后置条件

- 本轮不执行Stop或restart；服务停止成功不能推出worker已停止。

### 清理与数据保留

- 未来由用户按既有正式入口恢复；恢复失败保留记录。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。
- 执行批次未覆盖或暂缓未明确解除时保持NOT_RUN，不能只看按钮就算覆盖。

## UI-LIFE-002

**独立worker跨console停机继续预留**

修订：1；优先级：P1；套件：Extended；类型：positive, recovery；状态：NOT_RUN。

功能：[F-LIFE-01](COVERAGE_MATRIX.md#f-life-01)。数据：[TD-LIFE-01](TEST_DATA.md#td-life-01), [TD-LIFE-02](TEST_DATA.md#td-life-02)。

### 前置条件

- 当前不可执行；未来允许的真实独立worker正在运行，已另行授权console停机和正常恢复。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 未来记录真实worker的job ID、当前stage和events，在获准维护窗口通过UI停止console。 | console停止时明确提示worker独立；不能据提示直接宣称worker实际继续。 | 停机前同job事实及停止提示。 |
| 2 | 用户通过既有正式入口恢复console后，从正常UI打开同job并检查后续events、阶段和最终结果。 | 有跨停机时段实际推进的证据，ID连续且无重启/重复执行假象；报告若产生可正常打开。 | 前后同job时间线、终态和真实结果证据。 |

### 后置条件

- 若无足够长真实任务窗口，本例BLOCKED；不创建假job或修改时间戳。

### 清理与数据保留

- 未来确认console已恢复，按原授权处理仍运行的worker。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。
- 本轮不启动worker、停止或启动服务，不把提示文本视为实际生命周期覆盖。

## UI-DB-001

**默认隐藏Test database导航与报告来源**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-DB-01](COVERAGE_MATRIX.md#f-db-01)。数据：[TD-DB-01](TEST_DATA.md#td-db-01)。

### 前置条件

- 当前正常服务采用database关闭的默认模式。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在展开和折叠侧栏检查六个业务页入口，并进入Reports打开Source正常下拉列表。 | Test database导航和数据库Source不可见且不可正常选择；现有Local run、Imported CSV等仍可用。 | 侧栏和Source完整可见选项截图。 |
| 2 | 通过键盘遍历导航和Source选项，不操作已有连接或凭据。 | 隐藏数据库控件没有成为可正常激活的入口，常规导航仍能使用。 | 键盘路径和实际可见选择结果记录。 |

### 后置条件

- 不解除hidden，不调用数据库API。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-DB-002

**直接#database跳转被默认门控拦截**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-DB-01](COVERAGE_MATRIX.md#f-db-01)。数据：[TD-DB-01](TEST_DATA.md#td-db-01)。

### 前置条件

- database关闭；当前真实控制台正常连接。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 从Dependencies通过浏览器地址栏访问同控制台的#database。 | 实际跳回Run tests，hash变为#run；database表单和已有连接未暴露。 | 地址、h1、breadcrumb、活动项和未显示DB表单截图。 |
| 2 | 再用正常导航打开Dependencies并浏览器Reload。 | 业务页正常恢复，门控不会让导航或初始化卡死。 | 后续页面实际加载和连接状态证据。 |

### 后置条件

- 不读取数据库连接/密码，不使用API绕过门控。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。

## UI-DB-003

**正常刷新和session重建后数据库继续隐藏**

修订：1；优先级：P2；套件：Core；类型：negative, recovery；状态：NOT_RUN。

功能：[F-DB-01](COVERAGE_MATRIX.md#f-db-01), [F-SHELL-07](COVERAGE_MATRIX.md#f-shell-07), [F-REC-01](COVERAGE_MATRIX.md#f-rec-01)。数据：[TD-DB-01](TEST_DATA.md#td-db-01)。

### 前置条件

- database关闭且默认六页正常可达。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 点击Refresh data，等待真实加载完成，检查导航和Reports Source。 | 数据库入口与来源仍隐藏，没有刷新后短暂暴露连接表单。 | 刷新前后导航和Source截图或录制。 |
| 2 | 用浏览器Reload重建session后重复检查，并打开一个现有本地报告或明确空状态。 | 门控持续有效；本地报告正常可达，不能因隐藏database而使Reports失效。 | 重新加载后门控和本地Reports实际结果。 |

### 后置条件

- 只能证明UI门控和本地可用性；不能从UI证明后台从未构造DB manager或访问数据库。

### 清理与数据保留

- 无额外清理；保留实际记录和证据，不删除或隐藏Activity。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 条件缺失记录BLOCKED；除执行批次授权覆盖且暂缓明确解除的条件用例外，不修改应用或配置、不安装依赖、不清理环境、不启动或停止服务；归档保持暂停。
- 完整连接、保存、同步、history、restore归F-DB-02 disabled缺口，未列当前可见UI验收。

## UI-DEP-021

**Upstream预置镜像实际安装成功与工具后检**

修订：1；优先级：P1；套件：Extended；类型：positive, recovery；状态：NOT_RUN。

功能：[F-DEP-11](COVERAGE_MATRIX.md#f-dep-11), [F-DEP-02](COVERAGE_MATRIX.md#f-dep-02)。数据：[TD-DEP-10](TEST_DATA.md#td-dep-10)。

### 前置条件

- 当前不可执行；未来执行批次覆盖Upstream安装且暂缓已明确解除。
- 仅使用已存在且可证实的digest镜像pull模式，Linux engine可用；不构建源码，无法证实则BLOCKED。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 未来条件成立后，在Upstream ACT4点击Check readiness并记录最新缺失、Linux engine结果和Install permitted；核对既有获准说明确认预置镜像pull路径。 | 仅真实NOT_READY且安装允许、模式符合不构建限制时继续；READY环境不为凑安装测试强制破坏。 | 安装前check job、permission、engine及镜像模式证据。 |
| 2 | 在授权批次内点击Install managed dependencies，跟踪Activity同job直到实际终态，查看完整阶段和diagnostics。 | 真实安装取得预置镜像并记录实际结果，不出现源码build；错误如实显示，不因按钮busy结束就判成功。 | install job ID、真实pull阶段/日志、任务终态与诊断。 |
| 3 | 再通过Check readiness核对六个工具版本与engine，将结果和安装job相互关联。 | 只有实际后检READY且工具版本满足检查要求才判安装成功；后检NOT_READY/ERROR作为真实结果保留。 | 后检job、各工具检查结果和Activity对照。 |

### 后置条件

- 当前保持NOT_RUN；不将此成功路径与仅检查版本的UI-DEP-003混为同一覆盖。

### 清理与数据保留

- 保留真实新增镜像、job和证据；不自动删除共享镜像，按批次批准的恢复计划处理。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 执行批次必须覆盖所需动作且用户对此动作的暂缓已明确解除；条件缺失记录BLOCKED。不得为测试前置修改应用或配置，归档保持暂停。
- 当前不执行Upstream安装；不安装Docker/WSL；禁止源码build，条件缺失BLOCKED。

## UI-DEP-022

**真实受管安装失败保留错误与实际后检**

修订：1；优先级：P1；套件：Extended；类型：negative, recovery；状态：NOT_RUN。

功能：[F-DEP-05](COVERAGE_MATRIX.md#f-dep-05), [F-DEP-12](COVERAGE_MATRIX.md#f-dep-12), [F-DEP-02](COVERAGE_MATRIX.md#f-dep-02)。数据：[TD-DEP-06](TEST_DATA.md#td-dep-06), [TD-DEP-11](TEST_DATA.md#td-dep-11)。

### 前置条件

- 当前不可执行；未来执行批次覆盖指定受管安装且暂缓已明确解除。
- 具有范围可控的真实自然下载/网络/工具故障；没有实际故障条件则BLOCKED。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 未来条件成立后，在指定Core或Native profile真实Check readiness，记录缺失、所有权和允许安装事实。 | 只在获准独占受管目标上继续；不为制造失败破坏现有正常环境。 | 前检job、目标和ownership/permission。 |
| 2 | 从真实UI提交一次Install managed dependencies，观察自然失败，等待实际终态并展开worker/diagnostics。 | 真实已尝试安装后显示ERROR/FAILED、实际失败阶段和诊断；不在网络/工具失败后伪报完成或READY。如果仅准入BLOCKED且没有实际安装尝试，本失败处理用例记BLOCKED。 | 失败install job、实际错误、阶段和日志。 |
| 3 | 失败后只运行Check readiness，核对可能已部分安装的真实环境，并在Activity再次打开失败job。 | 原安装失败保持可见；新的readiness反映实际状态，即使READY也不覆盖错误；没有未经用户操作自动重复安装。 | 失败job保留、后检job和任务数量对照。 |

### 后置条件

- 保留真实失败及部分安装副作用记录；当前NOT_RUN，未自然失败不能记为此例PASS。

### 清理与数据保留

- 不自动重试、清理或改配置；按批次已批准的恢复策略处理受管目标并保留失败证据。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 执行批次必须覆盖所需动作且用户对此动作的暂缓已明确解除；条件缺失记录BLOCKED。不得为测试前置修改应用或配置，归档保持暂停。
- 不伪造HTTP、下载源、退出码或后台状态；不使用浏览器Offline冒充后端下载网络失败。
- 准入拒绝不能替代实际安装失败；没有真实失败attempt时不得将本例记PASS。

## UI-DEP-023

**All实际安装中途取消及逐profile后检**

修订：1；优先级：P1；套件：Extended；类型：negative, recovery；状态：NOT_RUN。

功能：[F-DEP-06](COVERAGE_MATRIX.md#f-dep-06), [F-DEP-09](COVERAGE_MATRIX.md#f-dep-09), [F-DEP-03](COVERAGE_MATRIX.md#f-dep-03)。数据：[TD-DEP-12](TEST_DATA.md#td-dep-12)。

### 前置条件

- 当前不可执行；未来执行批次覆盖All实际安装和取消且暂缓已明确解除。
- Upstream不构建约束得到满足或相关限制明确解除；具有真实可观察中途安装窗口。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 未来条件成立后，先All Check readiness，记录四项基线与eligible missing项，再从UI点击Install managed dependencies。 | 产生一个真实All install父job，READY项跳过、Console只检查不安装；开始阶段和profile进度可追踪。 | 前检四行、install父ID和开始阶段。 |
| 2 | 在真实安装仍ACTIVE时从Activity打开父job点击Cancel，等待实际安全profile边界终态。 | Cancellation requested与实际停止区分；不承诺立即回滚或中断当前profile；重复取消受限。 | 取消请求时阶段、请求状态及实际终态events。 |
| 3 | 回All检查四行operation/readiness，再对已尝试或部分变更的profile分别真实Check readiness。 | 未处理项NOT_RUN；已完成/失败/已尝试的结果和日志保留；单项后检反映实际部分安装状态，不把取消当清理或回滚。 | All四行、父events及受影响单项后检ID对照。 |

### 后置条件

- 当前NOT_RUN；窗口太短无法取消则BLOCKED/未观察，不算取消通过。
- 保留真实部分安装副作用，未自动继续后续profile或重试安装。

### 清理与数据保留

- 不自动删除已安装部分；按执行批次批准的恢复策略处理，保留父任务、失败与取消证据。

### 限制与条件不足处理

- 当前仅文档规划，本次不得执行用例。
- 未来执行从用户当前打开的真实浏览器UI开始；不直接调用API、fetch、脚本注入、修改DOM、解除disabled或伪造后台结果。
- 执行批次必须覆盖所需动作且用户对此动作的暂缓已明确解除；条件缺失记录BLOCKED。不得为测试前置修改应用或配置，归档保持暂停。
- 当前不运行All install；禁止用源码构建或注入延时凑取消窗口。
