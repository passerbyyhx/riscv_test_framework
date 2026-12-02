# 完整 UI 用例：设备、目录与资产

文档 ID：`UI-CASES-DEVICES-ASSETS`。Schema：1.0。

由对应 JSON 生成；每例当前均为 NOT_RUN。用例中的操作和预期是未来执行规范，不是已观察结果。
参数化变体须逐项记录；条件未满足时按限制项登记 BLOCKED，不算通过。参见 [统一标准](TEST_CASE_STANDARD.md)。

| ID | 标题 | 优先级 | 套件 | 类型 |
| --- | --- | --- | --- | --- |
| [UI-DEV-001](#ui-dev-001) | 无设备扫描与注册保护 | P1 | Smoke | positive |
| [UI-DEV-002](#ui-dev-002) | 设备详情切换与执行目标独立 | P0 | Smoke | positive |
| [UI-DEV-003](#ui-dev-003) | 创建本地型号并刷新回读 | P0 | Smoke | positive |
| [UI-DEV-004](#ui-dev-004) | 名称与JSON对象负面校验 | P1 | Core | negative |
| [UI-DEV-005](#ui-dev-005) | 共享匹配字面值与USB边界 | P1 | Core | negative, boundary |
| [UI-DEV-006](#ui-dev-006) | 名称规格深度与编码大小边界 | P1 | Extended | boundary, negative |
| [UI-DEV-007](#ui-dev-007) | 稳定chip身份注册与参数持久化 | P0 | Core | positive |
| [UI-DEV-008](#ui-dev-008) | 无稳定身份注册仅服务器会话分配 | P1 | Core | positive |
| [UI-DEV-009](#ui-dev-009) | 注册缺选择超长alias及拔出竞争 | P1 | Core | negative, recovery |
| [UI-DEV-010](#ui-dev-010) | 候选规则标签不被物理注册提升 | P1 | Core | positive |
| [UI-DEV-011](#ui-dev-011) | 接拔重扫保留有效目标剔除失效目标 | P1 | Core | recovery |
| [UI-CAT-001](#ui-cat-001) | 无源更新检查保留离线目录 | P1 | Core | positive |
| [UI-CAT-002](#ui-cat-002) | 远程发现更新不自动应用 | P1 | Core | positive |
| [UI-CAT-003](#ui-cat-003) | 离线导入持久保留私有型号与注册 | P0 | Core | positive |
| [UI-CAT-004](#ui-cat-004) | 完全相同目录重复导入幂等 | P1 | Core | positive, recovery |
| [UI-CAT-005](#ui-cat-005) | 坏JSON非对象目录及旧选择清除 | P1 | Core | negative |
| [UI-CAT-006](#ui-cat-006) | 目录模式及规则证据负面矩阵 | P1 | Extended | negative, boundary |
| [UI-CAT-007](#ui-cat-007) | 同版内容冲突和降级保护 | P1 | Core | negative, recovery |
| [UI-CAT-008](#ui-cat-008) | 公共更新不得覆盖私有型号ID | P1 | Core | negative |
| [UI-CAT-009](#ui-cat-009) | 文件包装旧expected_version保护 | P1 | Core | negative |
| [UI-CAT-010](#ui-cat-010) | 已下载更新并发版本保护 | P1 | Extended | negative, recovery |
| [UI-CAT-011](#ui-cat-011) | 高级回滚控制文件及无快照错误 | P1 | Extended | positive, negative, recovery |
| [UI-CAT-012](#ui-cat-012) | 远程失败及网络恢复仍可用离线目录 | P1 | Extended | negative, recovery |
| [UI-ASSET-001](#ui-asset-001) | 空资产库与无资产操作保护 | P1 | Smoke | positive |
| [UI-ASSET-002](#ui-asset-002) | 单文件上传持久化与Run选择回读 | P0 | Smoke | positive |
| [UI-ASSET-003](#ui-asset-003) | 多选文件自动关联bundle | P1 | Core | positive |
| [UI-ASSET-004](#ui-asset-004) | 扩展名矩阵与asm静态契约疑点核实 | P1 | Core | positive, negative |
| [UI-ASSET-005](#ui-asset-005) | 同内容去重同名新版本保留旧版 | P0 | Core | positive, recovery |
| [UI-ASSET-006](#ui-asset-006) | 上传字节和basename长度边界 | P1 | Extended | negative, boundary |
| [UI-ASSET-007](#ui-asset-007) | 坏空ZIP及不支持成员拒绝 | P1 | Core | negative |
| [UI-ASSET-008](#ui-asset-008) | ZIP相对路径遍历保护 | P1 | Extended | negative |
| [UI-ASSET-009](#ui-asset-009) | ZIP碰撞链接特殊文件和加密保护 | P1 | Extended | negative |
| [UI-ASSET-010](#ui-asset-010) | ZIP成员数展开量和压缩比限额 | P1 | Extended | boundary, negative |
| [UI-ASSET-011](#ui-asset-011) | 无manifest推断和多程序歧义 | P1 | Core | positive, negative |
| [UI-ASSET-012](#ui-asset-012) | 独立程序可存储但无oracle不得执行 | P1 | Core | negative |
| [UI-ASSET-013](#ui-asset-013) | 键盘文件选择取消和Unicode文本显示 | P1 | Extended | positive, accessibility |
| [UI-AVAL-001](#ui-aval-001) | Python静态分层和未执行范围 | P0 | Smoke | positive |
| [UI-AVAL-002](#ui-aval-002) | 缺独立数据不就绪且执行阻止 | P1 | Core | negative |
| [UI-AVAL-003](#ui-aval-003) | JSON和YAML纯数据验证持久化 | P1 | Core | positive |
| [UI-AVAL-004](#ui-aval-004) | 数据case格式数量及JSON值边界 | P1 | Extended | negative, boundary |
| [UI-AVAL-005](#ui-aval-005) | Python语法接口与导入依赖分层 | P1 | Core | negative |
| [UI-AVAL-006](#ui-aval-006) | manifest与文件引用错误层 | P1 | Core | negative |
| [UI-AVAL-007](#ui-aval-007) | 编译器源码flags依赖静态限制 | P1 | Core | negative, boundary |
| [UI-AVAL-008](#ui-aval-008) | target类型能力及架构限制 | P1 | Core | negative |
| [UI-AVAL-009](#ui-aval-009) | Python主机显式执行真实PASS | P0 | Core | positive |
| [UI-AVAL-010](#ui-aval-010) | 独立预期不匹配的真实FAIL | P1 | Core | negative |
| [UI-AVAL-011](#ui-aval-011) | 缺失重复未知输出和异常ERROR | P1 | Extended | negative |
| [UI-AVAL-012](#ui-aval-012) | 缺Python依赖仅显式运行暴露 | P1 | Core | negative, recovery |
| [UI-AVAL-013](#ui-aval-013) | 主机C编译运行FAIL和语法错误 | P1 | Core | positive |
| [UI-AVAL-014](#ui-aval-014) | 汇编多源关联与真实主机执行 | P1 | Extended | positive |
| [UI-AVAL-015](#ui-aval-015) | compile-only范围和单单元限制 | P1 | Extended | positive, negative |
| [UI-AVAL-016](#ui-aval-016) | 有界超时及部分实际结果保留 | P1 | Extended | negative, recovery |
| [UI-AVAL-017](#ui-aval-017) | 验证结果刷新列表与入口同步 | P1 | Core | positive |
| [UI-AVAL-018](#ui-aval-018) | ESP-IDF资产页静态验证不烧录 | P1 | Core | positive |
| [UI-AVAL-019](#ui-aval-019) | 明确选板运行资产获得真实板卡证据 | P0 | Extended | positive |
| [UI-AVAL-020](#ui-aval-020) | 真实存储内容故障的完整性保护 | P1 | Extended | negative, recovery |
| [UI-AVAL-021](#ui-aval-021) | 被测函数输入不包含expected字段 | P1 | Extended | positive |

## UI-DEV-001

**无设备扫描与注册保护**

修订：1；优先级：P1；套件：Smoke；类型：positive；状态：NOT_RUN。

功能：[F-DEV-01](COVERAGE_MATRIX.md#f-dev-01)。数据：[TD-DEV-01](TEST_DATA.md#td-dev-01)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 进入 Devices & models，记录设备列表，点击 Scan devices。 | 正常无设备显示空列表和No serial devices found；发现/驱动失败须区别记录。 | 扫描结束notice及全图。 |
| 2 | 用键盘查看 Connected device 与 Confirm device registration。 | 无可选设备且不能提交注册，不出现虚构设备。 | 选择项与禁用状态。 |
| 3 | 进入Run tests再返回Devices，重复Scan。 | 无凭空出现的目标或注册，结果与人工无设备条件一致。 | 两页空列表和重复扫描结果。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 保留界面/报告证据与本轮测试记录；不删除用户数据。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-DEV-002

**设备详情切换与执行目标独立**

修订：1；优先级：P0；套件：Smoke；类型：positive；状态：NOT_RUN。

功能：[F-DEV-01](COVERAGE_MATRIX.md#f-dev-01), [F-DEV-02](COVERAGE_MATRIX.md#f-dev-02)。数据：[TD-DEV-02](TEST_DATA.md#td-dev-02)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 两块可区分获准真实设备已连接；人工标签与端口已对应。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | Scan后在Run tests只选物理板A。 | 目标端口对应实物A，未选B。 | A勾选状态及端口。 |
| 2 | 进入Devices点击B的Inspect，再用Connected device切A/B。 | 端口、USB、身份、参数随检查对象变化，无上一设备残留。 | A/B逐项详情。 |
| 3 | 回Run tests核对勾选，再回Devices检查B。 | 执行目标仍只有A；检查对象改变不改变执行选择。 | 返回前后目标集合。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 保留界面/报告证据与本轮测试记录；不删除用户数据。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-DEV-003

**创建本地型号并刷新回读**

修订：1；优先级：P0；套件：Smoke；类型：positive；状态：NOT_RUN。

功能：[F-DEV-03](COVERAGE_MATRIX.md#f-dev-03)。数据：[TD-DEV-03](TEST_DATA.md#td-dev-03)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 填写Model name、Manufacturer、Chip family、Hardware revision、Specifications与Shared model matching features。 | 所有输入符合精确fixture配方。 | 填写后表单。 |
| 2 | 点击Save local model profile，展开Model profile。 | 出现唯一名称与local来源且可选择；不只看成功toast。 | 新下拉选项及来源。 |
| 3 | 刷新并Scan，再选择新型号。 | 同型号仍可用；无独立详情页时只断言名称来源持久，参数由UI-DEV-007注册回读验证。 | 刷新后的选项及关联用例记录。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-DEV-004

**名称与JSON对象负面校验**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-DEV-03](COVERAGE_MATRIX.md#f-dev-03)。数据：[TD-DEV-04](TEST_DATA.md#td-dev-04)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 逐次填写空/空白名称、坏JSON或非对象specs/match，其余字段保持合法。 | 每次只有一个目标缺陷，唯一名称可追踪。 | 每个变体输入。 |
| 2 | 点击Save local model profile，记录原生表单或应用错误。 | 非法输入明确阻止，不产生正常创建结果。 | 错误原文。 |
| 3 | Scan并刷新核对同名前缀，再保存合法对照。 | 负例没有新增可用型号，合法对照可保存；不声称磁盘未写任何临时数据。 | 选项前后对照和合法ID。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-DEV-005

**共享匹配字面值与USB边界**

修订：1；优先级：P1；套件：Core；类型：negative, boundary；状态：NOT_RUN。

功能：[F-DEV-03](COVERAGE_MATRIX.md#f-dev-03)。数据：[TD-DEV-04](TEST_DATA.md#td-dev-04)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 逐个填写serial_number/mac/未知键及非法vid/pid/product。 | 只改变匹配字段，避免其它错误遮蔽。 | match原文。 |
| 2 | 分别Save，随后提交vid=65535及十六进制字符串合法对照。 | 未知键/负数/65536/布尔/空product拒绝；合法边界接受。 | 逐变体错误或新选项。 |
| 3 | 刷新再核对型号列表。 | 合法样本持续可选，负例无可见记录；无参数详情时不声称归一值已独立回读。 | 刷新后选项矩阵。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-DEV-006

**名称规格深度与编码大小边界**

修订：1；优先级：P1；套件：Extended；类型：boundary, negative；状态：NOT_RUN。

功能：[F-DEV-03](COVERAGE_MATRIX.md#f-dev-03)。数据：[TD-DEV-04](TEST_DATA.md#td-dev-04), [TD-DEV-05](TEST_DATA.md#td-dev-05)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 填256/257字符名称及深度、字符串、数组、总编码边界fixture。 | 每次独立目标边界，记录精确长度/字节与层数。 | 输入与计数配方。 |
| 2 | 逐项Save并记录结果。 | 合法限内样本可保存；超限明确拒绝，不被无关字段错误遮蔽。 | 逐样本错误/创建结果。 |
| 3 | 刷新核对唯一名称与local来源。 | 仅接受样本可选；有限JSON要求没有被绕过。 | 刷新选项及边界矩阵。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-DEV-007

**稳定chip身份注册与参数持久化**

修订：1；优先级：P0；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-DEV-04](COVERAGE_MATRIX.md#f-dev-04), [F-DEV-03](COVERAGE_MATRIX.md#f-dev-03)。数据：[TD-DEV-02](TEST_DATA.md#td-dev-02), [TD-DEV-03](TEST_DATA.md#td-dev-03)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 稳定native USB测试板与本地型号实际可用；允许注册及安全接拔，不执行固件。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择稳定chip身份A、本地测试profile和唯一Local nickname。 | 身份、profile及实物对应。 | 注册前Identity scope/ID、profile、alias。 |
| 2 | 点击Confirm device registration，再Scan和Inspect A。 | 已注册状态与alias回读，Parameters含ram/clock/tags及R1。 | 注册详情和Parameters。 |
| 3 | 刷新；在无活动任务时人工安全接拔A再Scan。 | 同一物理身份注册持续，不串到B。 | 刷新/接拔前后身份、alias与参数。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-DEV-008

**无稳定身份注册仅服务器会话分配**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-DEV-04](COVERAGE_MATRIX.md#f-dev-04)。数据：[TD-DEV-02](TEST_DATA.md#td-dev-02), [TD-DEV-03](TEST_DATA.md#td-dev-03)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 真实无稳定chip身份接口可用；未来新服务会话由批次环境管理提供，不在此例擅自重启。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | Inspect仅usb_interface身份的真实桥接设备。 | 没有稳定Identity ID，不把桥接serial当chip。 | scope/ID/serial详情。 |
| 2 | 选择profile及唯一alias并确认，再Scan。 | 提示session only，同服务器会话显示session_assigned及alias。 | 提示原文和重扫详情。 |
| 3 | 刷新浏览器；在批次已有允许的新服务器会话条件后重新Scan同接口。 | 浏览器刷新仍可能保留服务器会话；真正新服务器会话中无持久注册；无该条件时此子断言受限。 | 刷新和新会话标识、registration对照。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。
- 不将浏览器刷新当服务器会话结束；不能注入状态制造session-only证据。

## UI-DEV-009

**注册缺选择超长alias及拔出竞争**

修订：1；优先级：P1；套件：Core；类型：negative, recovery；状态：NOT_RUN。

功能：[F-DEV-04](COVERAGE_MATRIX.md#f-dev-04)。数据：[TD-DEV-02](TEST_DATA.md#td-dev-02), [TD-DEV-03](TEST_DATA.md#td-dev-03)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 安全接拔测试板；原注册和alias已记录。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选设备但保持Choose a model尝试确认，再选profile并填257字符alias。 | 缺profile明确错误，未静默采用其它型号。 | 缺项错误与alias输入。 |
| 2 | 提交长alias后重扫核对原注册；恢复短alias，人工拔当前板后立即确认。 | 超长alias/已断开设备明确拒绝，不覆盖旧注册。 | 两次错误及旧alias。 |
| 3 | 重连接Scan并Inspect，必要时以合法短alias恢复本批次注册。 | 设备对应正确，负样本alias未落成可见注册。 | 重扫profile/alias与实物对应。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-DEV-010

**候选规则标签不被物理注册提升**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-DEV-05](COVERAGE_MATRIX.md#f-dev-05), [F-DEV-04](COVERAGE_MATRIX.md#f-dev-04)。数据：[TD-DEV-02](TEST_DATA.md#td-dev-02), [TD-CAT-01](TEST_DATA.md#td-cat-01)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 匹配真实共享USB字段的测试规则已经UI导入；两板才完整覆盖。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 对具有匹配公共规则的板Inspect。 | 候选显示source、matched fields、status和scope，仍需确认。 | 候选标签及scope。 |
| 2 | 选择候选profile确认该物理板，重扫检查。 | 设备注册成功，但规则验证状态不因确认升级。 | 注册前后候选状态。 |
| 3 | Inspect另一块未注册同类板。 | 不能把它自动标为已注册；合成HARDWARE_TESTED标签只验证显示，不证明真实硬件。 | 第二板身份/recognition/候选。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-DEV-011

**接拔重扫保留有效目标剔除失效目标**

修订：1；优先级：P1；套件：Core；类型：recovery；状态：NOT_RUN。

功能：[F-DEV-01](COVERAGE_MATRIX.md#f-dev-01), [F-DEV-02](COVERAGE_MATRIX.md#f-dev-02)。数据：[TD-DEV-02](TEST_DATA.md#td-dev-02)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 无活动任务占用，允许人工安全接拔。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | Run中选A/B，Devices检查B，记录所选集合。 | 实物与端口对应，无任务在执行。 | 选择与详情基线。 |
| 2 | 人工拔B后点击Scan devices。 | B消失、A仍选中；失效B不映射成A，详情无错误残留。 | 扫描后列表/勾选/详情。 |
| 3 | 重连B后Scan并检查目标集合。 | B身份正确，需按实际设计显式重新选择；检查动作不会执行或自动新增错误目标。 | 重连端口、身份及选择。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 保留界面/报告证据与本轮测试记录；不删除用户数据。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-CAT-001

**无源更新检查保留离线目录**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-CAT-01](COVERAGE_MATRIX.md#f-cat-01)。数据：[TD-CAT-05](TEST_DATA.md#td-cat-05)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 专用状态已由环境维护者确认为未配置源，不读取私人配置。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 进入Public catalog updates，记录公共/local选项和现版。 | 现目录正常可读。 | 版本与选项基线。 |
| 2 | 点击Check for updates，展开返回信息。 | 无源时UNCONFIGURED且说明手动导入可用，无伪造下载。 | 状态和返回展示。 |
| 3 | Scan并刷新核对profile。 | 检查未自动改变目录，原型号可用。 | 刷新前后选项。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 保留界面/报告证据与本轮测试记录；不删除用户数据。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-CAT-002

**远程发现更新不自动应用**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-CAT-01](COVERAGE_MATRIX.md#f-cat-01)。数据：[TD-CAT-01](TEST_DATA.md#td-cat-01), [TD-CAT-05](TEST_DATA.md#td-cat-05)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 受控GitHub HTTPS源已配置且真有更高合法版。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 记录旧版和profile名，点击Check for updates。 | 真实受控源有新版时显示UPDATE AVAILABLE及新旧版。 | 返回版本与状态。 |
| 2 | 不点Apply，Scan并展开Model profile。 | 仍为旧版profile内容，新目录未自动生效。 | 旧profile对照。 |
| 3 | 重复Check并刷新后再核对目录。 | 提示仍准确且未自动应用。 | 两次检查与刷新后目录。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 保留界面/报告证据与本轮测试记录；不删除用户数据。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-CAT-003

**离线导入持久保留私有型号与注册**

修订：1；优先级：P0；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-CAT-02](COVERAGE_MATRIX.md#f-cat-02)。数据：[TD-CAT-01](TEST_DATA.md#td-cat-01), [TD-DEV-03](TEST_DATA.md#td-dev-03), [TD-DEV-02](TEST_DATA.md#td-dev-02)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 专用可恢复状态，起始版本与快照恢复方案已记录；本地测试profile及注册存在。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 记录起始版本/local型号/注册，展开Apply a catalog data file选择V1。 | JSON选择尚不改变目录，可核对文件名。 | 导入前基线与文件名。 |
| 2 | 点击Apply selected catalog，查看返回再Scan。 | APPLIED且version/previous_version正确；public更新可选，local与注册仍在。 | 真实Apply回执（APPLIED/version/previous_version，注意随后Check覆盖风险）及重扫后公共/local选项和注册；可读回执缺失记受限。 |
| 3 | 刷新，选择新公共profile，再回读原注册参数。 | 目录持久且私有参数/alias保留，不仅toast成功。 | 刷新后公共/local和Parameters。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。
- 必须分别核对Apply回执与刷新后的实际目录；回执被自动Check覆盖而不可核实时，不宣称完整通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。
- 用批次授权的显式快照回滚恢复起始目录；无匹配快照时保留并标待恢复，不擅改文件。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。
- 静态实现风险待浏览器验证：Apply返回先写result，随后自动checkCatalog可能覆盖同区，使APPLIED/UNCHANGED/previous_version瞬时可见。要在真实UI保留可读Apply证据（必要时获准屏幕录制回看）；若无法读取则此断言受限/未通过，不以toast或后续Check JSON冒充Apply返回，不注入拦截。

## UI-CAT-004

**完全相同目录重复导入幂等**

修订：1；优先级：P1；套件：Core；类型：positive, recovery；状态：NOT_RUN。

功能：[F-CAT-02](COVERAGE_MATRIX.md#f-cat-02), [F-CAT-03](COVERAGE_MATRIX.md#f-cat-03)。数据：[TD-CAT-01](TEST_DATA.md#td-cat-01), [TD-CAT-03](TEST_DATA.md#td-cat-03)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择已应用过且字节完全相同的V1。 | 对照当前版和内容一致。 | 当前版与文件配方。 |
| 2 | 点击Apply并查看返回。 | UNCHANGED，不递增版本或重复profile。 | 真实Apply的UNCHANGED回执，不能拿后续自动Check JSON替代；被覆盖无法取证时记受限。 |
| 3 | 刷新检查选项数量与原注册。 | 同ID无重复，版本和私有记录不变。 | 前后选项/注册。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。
- 必须分别核对Apply回执与刷新后的实际目录；回执被自动Check覆盖而不可核实时，不宣称完整通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。
- 静态实现风险待浏览器验证：Apply返回先写result，随后自动checkCatalog可能覆盖同区，使APPLIED/UNCHANGED/previous_version瞬时可见。要在真实UI保留可读Apply证据（必要时获准屏幕录制回看）；若无法读取则此断言受限/未通过，不以toast或后续Check JSON冒充Apply返回，不注入拦截。

## UI-CAT-005

**坏JSON非对象目录及旧选择清除**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-CAT-03](COVERAGE_MATRIX.md#f-cat-03)。数据：[TD-CAT-02](TEST_DATA.md#td-cat-02)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 依次选择坏JSON、[]、null文件。 | 明确Cannot read catalog或JSON object错误，不得到正常候选。 | 每个选择后的错误。 |
| 2 | 检查Apply状态并Scan型号。 | 无效候选不能正常应用，当前目录不变。 | 按钮状态与当前选项。 |
| 3 | 先选合法V1后换无效文件，再核对Apply和现目录。 | 无效新选择不误用先前合法候选应用；未点Apply前不改变目录。 | 选择切换与目录证据。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-CAT-006

**目录模式及规则证据负面矩阵**

修订：1；优先级：P1；套件：Extended；类型：negative, boundary；状态：NOT_RUN。

功能：[F-CAT-03](COVERAGE_MATRIX.md#f-cat-03)。数据：[TD-CAT-02](TEST_DATA.md#td-cat-02)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 逐个选择合法JSON对象但schema/profile/validation/source错误的文件。 | 一次一目标错误，不被根JSON问题遮蔽。 | 选择文件与缺陷配方。 |
| 2 | Apply并记录模式错误。 | 错误明确且无APPLIED；缺evidence/scope不能声称已验证。 | 逐样本错误原文。 |
| 3 | 刷新重扫核对目录，再用合法对照继续。 | 拒绝不替换现版或local；合法对照仍可用。 | 前后版本/选项矩阵。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-CAT-007

**同版内容冲突和降级保护**

修订：1；优先级：P1；套件：Core；类型：negative, recovery；状态：NOT_RUN。

功能：[F-CAT-03](COVERAGE_MATRIX.md#f-cat-03)。数据：[TD-CAT-03](TEST_DATA.md#td-cat-03)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选同版不同profile内容文件并Apply。 | 同版冲突明确拒绝，原内容保留。 | 错误与原profile名。 |
| 2 | 再选低版本目录Apply。 | 要求新版或显式回滚，不静默降级。 | 版本错误原文。 |
| 3 | 刷新扫描核对版本、公共profile和注册。 | 两次拒绝均无覆盖。 | 状态对照。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-CAT-008

**公共更新不得覆盖私有型号ID**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-CAT-03](COVERAGE_MATRIX.md#f-cat-03), [F-CAT-02](COVERAGE_MATRIX.md#f-cat-02)。数据：[TD-CAT-03](TEST_DATA.md#td-cat-03), [TD-DEV-03](TEST_DATA.md#td-dev-03), [TD-DEV-02](TEST_DATA.md#td-dev-02)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 真实测试板已注册到TD-DEV-03本地profile；Inspect可见Profile ID。仅创建local下拉只显示name/source，无法取得自动ID时本例不执行。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 先Inspect已注册本地测试profile的真实板，从Profile ID抄录精确local ID；选择含该冲突ID的合法新版目录。 | 真实注册profile ID与fixture精确相等；未注册/无板卡不能从name/source下拉猜自动ID。 | 注册详情Profile ID、local名称与冲突fixture配方。 |
| 2 | Apply检查返回。 | 明确private model IDs冲突，拒绝整体更新。 | 错误原文。 |
| 3 | 刷新核对local来源及原注册参数。 | local和注册保留，现公共版本未变。 | 刷新后详情和版本。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-CAT-009

**文件包装旧expected_version保护**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-CAT-03](COVERAGE_MATRIX.md#f-cat-03)。数据：[TD-CAT-03](TEST_DATA.md#td-cat-03)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 记录现版，选择catalog加旧expected_version包装文件。 | 前端允许JSON对象，但尚未改变目录。 | 现版及包装字段。 |
| 2 | 点击Apply查看返回。 | Catalog changed明确拒绝，不应用内部合法新版。 | 错误原文。 |
| 3 | 刷新扫描核对profile与local。 | 现版本与私有数据保持。 | 前后版本与选项。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-CAT-010

**已下载更新并发版本保护**

修订：1；优先级：P1；套件：Extended；类型：negative, recovery；状态：NOT_RUN。

功能：[F-CAT-01](COVERAGE_MATRIX.md#f-cat-01), [F-CAT-03](COVERAGE_MATRIX.md#f-cat-03)。数据：[TD-CAT-01](TEST_DATA.md#td-cat-01), [TD-CAT-05](TEST_DATA.md#td-cat-05)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 同服务两个真实tab、受控源、专用可恢复目录；无活动测试。
- tab A必须新建或整页reload后开始，以确保内存catalogFile为空；仅Check不会清除先前本地文件，且Apply优先采用catalogFile。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 打开新tab A或整页reload，确认本轮从未选择本地目录文件，然后Check远程新版并保留待Apply。 | A的候选来自downloaded catalog，current_version已记录；不得让旧catalogFile优先遮蔽并发保护路径。 | 新tab/reload起点、未选本地文件与A检查返回版本。 |
| 2 | tab B用真实文件导入另一合法新版，再回A点Apply。 | B真改变版本；A旧expected_version冲突而不覆盖B。 | B返回与A错误。 |
| 3 | A重新Check并刷新，两tab核对。 | 当前目录一致，必须审查最新版本再应用。 | 两tab版本对照。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-CAT-011

**高级回滚控制文件及无快照错误**

修订：1；优先级：P1；套件：Extended；类型：positive, negative, recovery；状态：NOT_RUN。

功能：[F-CAT-04](COVERAGE_MATRIX.md#f-cat-04)。数据：[TD-CAT-04](TEST_DATA.md#td-cat-04), [TD-CAT-01](TEST_DATA.md#td-cat-01)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 专用环境已有真实目录快照；批次允许回滚。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 确认V1/V2快照存在，记录现版，经Apply a catalog data file选择rollback控制文件。 | 没有专用回滚按钮；控制对象和目标版明确。 | 文件名及现版/目标版。 |
| 2 | Apply后刷新核对公共profile和私有注册。 | 恢复指定快照，local/注册保留。 | 真实Apply回执版本（留意自动Check覆盖）与刷新后的profile/注册；回执无法读取不记完整通过。 |
| 3 | 选不存在快照或非布尔flag控制文件Apply。 | 明确错误，不再改变现目录。 | 错误及现版本。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。
- 必须分别核对Apply回执与刷新后的实际目录；回执被自动Check覆盖而不可核实时，不宣称完整通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。
- 这是文件驱动高级路径，不宣称有专门可发现按钮，不对用户目录试验。
- 静态实现风险待浏览器验证：Apply返回先写result，随后自动checkCatalog可能覆盖同区，使APPLIED/UNCHANGED/previous_version瞬时可见。要在真实UI保留可读Apply证据（必要时获准屏幕录制回看）；若无法读取则此断言受限/未通过，不以toast或后续Check JSON冒充Apply返回，不注入拦截。

## UI-CAT-012

**远程失败及网络恢复仍可用离线目录**

修订：1；优先级：P1；套件：Extended；类型：negative, recovery；状态：NOT_RUN。

功能：[F-CAT-01](COVERAGE_MATRIX.md#f-cat-01)。数据：[TD-CAT-05](TEST_DATA.md#td-cat-05)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 受控源和故障版本已准备；网络切换不影响用户任务。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 针对维护者实际配置的SHA/版本错误远程fixture点击Check。 | 真实条件产生CHECK_FAILED与原因，不注入返回。 | 源条件交接及错误。 |
| 2 | 在批次允许的人工断网后Check，再读型号与设备详情。 | 失败但本地公共/local仍可读。 | 断网错误及离线目录。 |
| 3 | 恢复网络对合法源再Check。 | 检查恢复正确，失败期间未自动改目录。 | 恢复后版本与现用目录。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 保留界面/报告证据与本轮测试记录；不删除用户数据。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-ASSET-001

**空资产库与无资产操作保护**

修订：1；优先级：P1；套件：Smoke；类型：positive；状态：NOT_RUN。

功能：[F-ASSET-01](COVERAGE_MATRIX.md#f-asset-01), [F-AVAL-01](COVERAGE_MATRIX.md#f-aval-01)。数据：无独立 fixture。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 专用环境原本无资产，不删除用户资产构造空库。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在专用空资产状态进入Test assets并点击Refresh。 | Available assets为空，Uploaded asset无虚构条目。 | 空库与选择项。 |
| 2 | 键盘遍历验证控件，再进Run tests选择Uploaded test asset。 | 无资产不能提交验证或选不存在资产，不生成验证任务。 | 两页选择与禁用状态。 |
| 3 | 回Test assets刷新，再查看Jobs任务基线。 | 无新增资产、验证或执行报告；禁用保护的功能结果不仅是按钮外观。 | 空库与任务前后对照。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 保留界面/报告证据与本轮测试记录；不删除用户数据。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-ASSET-002

**单文件上传持久化与Run选择回读**

修订：1；优先级：P0；套件：Smoke；类型：positive；状态：NOT_RUN。

功能：[F-ASSET-01](COVERAGE_MATRIX.md#f-asset-01), [F-ASSET-03](COVERAGE_MATRIX.md#f-asset-03)。数据：[TD-ASSET-02](TEST_DATA.md#td-asset-02)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 在Choose files or a test bundle用原生选择器选择cases.json。 | 预览名称/KB与实际文件相符，选择未立即上传。 | 文件名与预览。 |
| 2 | 点击Upload selected files，点击新Available assets条目并展开metadata。 | filename/files/size/kind/id/version符合fixture，NOT_VALIDATED且未伪造执行。 | 完整metadata。 |
| 3 | 刷新重选同ID，再进Run tests的Uploaded asset下拉。 | 同一ID持久且Run可选，上传成功后文件预览清空。 | 刷新ID、Run选项及预览状态。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-ASSET-003

**多选文件自动关联bundle**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-ASSET-01](COVERAGE_MATRIX.md#f-asset-01), [F-ASSET-02](COVERAGE_MATRIX.md#f-asset-02)。数据：[TD-ASSET-02](TEST_DATA.md#td-asset-02)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 原生多选runner.py及cases.json，核对两文件预览。 | 名称大小完整，选择不执行代码。 | 双文件预览。 |
| 2 | Upload后点新记录查看files/manifest。 | 两成员同bundle关联，entry=runner.py且data=cases.json，不拆成无关联资产。 | files/manifest及ID。 |
| 3 | Check without execution后刷新重读。 | data识别2个case，关联持久且compile/offline/hardware未运行。 | 分层与持久metadata。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-ASSET-004

**扩展名矩阵与asm静态契约疑点核实**

修订：1；优先级：P1；套件：Core；类型：positive, negative；状态：NOT_RUN。

功能：[F-ASSET-02](COVERAGE_MATRIX.md#f-asset-02)。数据：[TD-ASSET-04](TEST_DATA.md#td-asset-04)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 逐类型单选fixture，过滤器外用原生All files，不改DOM。 | 记录正常选择器可选择范围，选择成功不等于上传接受。 | 过滤器与文件名。 |
| 2 | 逐项Upload后查看metadata或拒绝错误。 | 允许类型真实入库，.exe拒绝，.S按.s归一；.asm实际结果在此取证。 | 每类型ID/kind或错误。 |
| 3 | Refresh对照列表与页面支持类型文案。 | 若声明与接受不符记录缺陷；本计划只列.asm静态疑点，不提前记实测失败或通过。 | 类型结果矩阵及文案。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-ASSET-005

**同内容去重同名新版本保留旧版**

修订：1；优先级：P0；套件：Core；类型：positive, recovery；状态：NOT_RUN。

功能：[F-ASSET-03](COVERAGE_MATRIX.md#f-asset-03)。数据：[TD-ASSET-03](TEST_DATA.md#td-asset-03)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 上传ui-reg-version.json V1并记录id/version/sha256。 | 明确内容身份，不只记录名称。 | V1 metadata。 |
| 2 | 同名同字节重复上传并Refresh。 | ID/version不变，无重复条目。 | 前后数量与身份。 |
| 3 | 上传同basename改内容V2，分别点V1/V2。 | 新ID和递增version，旧ID仍可回读，旧内容未被覆盖。 | 两版本metadata。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-ASSET-006

**上传字节和basename长度边界**

修订：1；优先级：P1；套件：Extended；类型：negative, boundary；状态：NOT_RUN。

功能：[F-ASSET-04](COVERAGE_MATRIX.md#f-asset-04)。数据：[TD-ASSET-05](TEST_DATA.md#td-asset-05)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 逐个选择0/1/16MiB/16MiB+1及160/161字符basename样本。 | 每次一文件，精确记录字节与OS允许条件。 | 预览及fixture计数。 |
| 2 | Upload查看接受metadata或错误。 | 零字节/超16MiB/超160名称拒绝，合法边界可存；传输层先拒绝需如实记层次。 | 逐样本返回与错误。 |
| 3 | Refresh核对成功记录与旧资产。 | 仅接受样本可选，旧资产可读；txt存储不当作DATA_VALID。 | 记录矩阵。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-ASSET-007

**坏空ZIP及不支持成员拒绝**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-ASSET-02](COVERAGE_MATRIX.md#f-asset-02), [F-ASSET-04](COVERAGE_MATRIX.md#f-asset-04)。数据：[TD-ASSET-06](TEST_DATA.md#td-asset-06)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 逐个原生选择坏ZIP、空ZIP、仅目录、.exe、坏CRC/manifest样本。 | 每个只有一个目标缺陷，文件选择正确。 | 文件名及配方。 |
| 2 | 逐项Upload并记录错误。 | 容器/无支持文件/成员/manifest错误明确，无正常资产结果。 | 错误原文。 |
| 3 | Refresh列表，并选旧合法资产做静态检查。 | 无失败样本可用条目，旧资产未损坏；UI不能证明staging清理。 | 前后列表及合法对照。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-ASSET-008

**ZIP相对路径遍历保护**

修订：1；优先级：P1；套件：Extended；类型：negative；状态：NOT_RUN。

功能：[F-ASSET-04](COVERAGE_MATRIX.md#f-asset-04)。数据：[TD-ASSET-07](TEST_DATA.md#td-asset-07)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 依次选择路径非法单缺陷ZIP，不选真实系统文件。 | 仅fixture容器携带不安全路径。 | 文件与成员配方。 |
| 2 | Upload记录每个具体拒绝。 | ../、绝对、反斜线、盘符、点路径和超长成员拒绝。 | 错误原文。 |
| 3 | Refresh核对资产列表及合法对照。 | 无非法bundle可用；不从toast推断目录外写入/临时清理已获证明。 | 列表及证据范围记录。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-ASSET-009

**ZIP碰撞链接特殊文件和加密保护**

修订：1；优先级：P1；套件：Extended；类型：negative；状态：NOT_RUN。

功能：[F-ASSET-04](COVERAGE_MATRIX.md#f-asset-04)。数据：[TD-ASSET-07](TEST_DATA.md#td-asset-07)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 逐个选择真实具有重复/大小写碰撞/文件目录冲突/symlink/FIFO/加密属性的ZIP。 | 不用仅改扩展名代替真实目标属性。 | fixture属性交接与文件名。 |
| 2 | 逐项Upload并查看错误。 | 对应冲突或特殊成员明确拒绝，不生成可用资产。 | 逐样本错误。 |
| 3 | Refresh检查旧bundle仍可读。 | 可用库未被失败样本污染；不伪造multipart或API补覆盖。 | 列表和合法metadata。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-ASSET-010

**ZIP成员数展开量和压缩比限额**

修订：1；优先级：P1；套件：Extended；类型：boundary, negative；状态：NOT_RUN。

功能：[F-ASSET-04](COVERAGE_MATRIX.md#f-asset-04)。数据：[TD-ASSET-08](TEST_DATA.md#td-asset-08)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择精确记录元信息的限额上下样本，核对其它限制都合法。 | 128/129成员及展开/单成员/比率可独立命中，不被上传限额遮蔽。 | 元信息与计算记录。 |
| 2 | 逐项Upload记录结果与错误层。 | 限内可储存，超限明确拒绝；其它限制先拒绝不记目标分支覆盖。 | metadata或具体错误。 |
| 3 | Refresh核对成功记录数量与旧资产。 | 只接受样本入库，旧资产不受影响。 | 结果矩阵及列表。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-ASSET-011

**无manifest推断和多程序歧义**

修订：1；优先级：P1；套件：Core；类型：positive, negative；状态：NOT_RUN。

功能：[F-ASSET-02](COVERAGE_MATRIX.md#f-asset-02)。数据：[TD-ASSET-02](TEST_DATA.md#td-asset-02)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 分别上传单程序单数据、多程序无manifest、多数据ZIP。 | 唯一程序/数据可推断，多程序需manifest，多数据不得任意选oracle。 | 各上传结果。 |
| 2 | 点接受资产查看manifest并Check without execution。 | entry/data正确；多程序拒绝；多数据若存储则data未任意关联且不能错误READY。 | manifest及data层。 |
| 3 | Refresh回读同ID和关联。 | 推断持久，刷新不切换数据源。 | 持久metadata与验证。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-ASSET-012

**独立程序可存储但无oracle不得执行**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-ASSET-02](COVERAGE_MATRIX.md#f-asset-02), [F-AVAL-01](COVERAGE_MATRIX.md#f-aval-01)。数据：[TD-ASSET-02](TEST_DATA.md#td-asset-02)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 仅上传runner.py并查看manifest。 | kind=python且无虚构data。 | files/manifest。 |
| 2 | Check without execution查看所有层。 | syntax/contract可PASS，data FAIL、NOT_READY，hardware NOT_RUN。 | 完整分层。 |
| 3 | 正常点击Run executable validation，查看错误/任务终态，再刷新。 | 缺数据执行被明确阻止，无完整PASS报告，负面证据持久。 | 执行错误及刷新证据。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-ASSET-013

**键盘文件选择取消和Unicode文本显示**

修订：1；优先级：P1；套件：Extended；类型：positive, accessibility；状态：NOT_RUN。

功能：[F-ASSET-01](COVERAGE_MATRIX.md#f-asset-01), [F-ASSET-03](COVERAGE_MATRIX.md#f-asset-03)。数据：[TD-ASSET-03](TEST_DATA.md#td-asset-03)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | Tab到Choose files or a test bundle，打开原生选择器Cancel，再选择Unicode文件。 | 取消不上传；记录浏览器是否保留旧选择，所选名称可读。 | 焦点和预览变化。 |
| 2 | 用键盘完成Upload，点记录展开metadata。 | 真实入库，名称按文本显示，不产生意外HTML或执行。 | 文件名和ID。 |
| 3 | 刷新并以键盘从Uploaded asset选择同记录并展开证据。 | 同ID与名称持久，键盘可完成流程；OS不允许名称变体如实记受限。 | 键盘操作与持久metadata。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-001

**Python静态分层和未执行范围**

修订：1；优先级：P0；套件：Smoke；类型：positive；状态：NOT_RUN。

功能：[F-AVAL-01](COVERAGE_MATRIX.md#f-aval-01), [F-AVAL-02](COVERAGE_MATRIX.md#f-aval-02)。数据：[TD-ASSET-01](TEST_DATA.md#td-asset-01)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择唯一Python Sum资产，展开manifest确认entry/data与2个case配方。 | 关联精确且新资产NOT_VALIDATED。 | files/manifest/ID。 |
| 2 | Check without execution展开全部验证。 | files/data/syntax/contract相应PASS，dependencies UNVERIFIED；compile/offline/hardware NOT_RUN、hardware_tested=false。 | 每层状态/message和总状态。 |
| 3 | Refresh重选同ID，再核对Jobs/Reports。 | 静态证据持久，无本次伪造执行结果；READY不等于已执行或代码安全。 | 持久验证和任务/报告对照。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-002

**缺独立数据不就绪且执行阻止**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-AVAL-01](COVERAGE_MATRIX.md#f-aval-01)。数据：[TD-ASSET-02](TEST_DATA.md#td-asset-02)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择仅程序或多数据歧义资产，查看manifest缺唯一data。 | 前置是真缺独立oracle。 | manifest/data字段。 |
| 2 | Check without execution。 | data FAIL说明独立expected数据缺失，syntax/contract独立呈现，总状态NOT_READY。 | 各层与原因。 |
| 3 | Refresh重选并正常尝试可执行验证。 | 仍不能无oracle执行，无伪造case PASS。 | 持久层和执行错误。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-003

**JSON和YAML纯数据验证持久化**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-AVAL-01](COVERAGE_MATRIX.md#f-aval-01)。数据：[TD-ASSET-02](TEST_DATA.md#td-asset-02)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 分别上传并选择合法cases.json/cases.yaml。 | kind=data且entry正确。 | 两条metadata。 |
| 2 | 分别Check without execution展开证据。 | DATA_VALID，data PASS且2个唯一case；执行/硬件层不虚构PASS。 | 状态和case数量。 |
| 3 | Refresh重新选择两ID。 | 数据身份和验证持续，两格式的预期含义一致。 | 刷新后ID与验证。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-004

**数据case格式数量及JSON值边界**

修订：1；优先级：P1；套件：Extended；类型：negative, boundary；状态：NOT_RUN。

功能：[F-AVAL-01](COVERAGE_MATRIX.md#f-aval-01)。数据：[TD-AVAL-01](TEST_DATA.md#td-aval-01)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 逐个上传独立命名负样本和合法边界对照。 | 一次一缺陷，100000/100001精确计数；大整数不经JS舍入。 | 样本名及构造计数。 |
| 2 | 逐个Check without execution看data层。 | 空/超量/重复/非法ID/缺expected/非对象input/NaN明确FAIL；合法null/bool/整数接受。 | 逐样本data状态与message。 |
| 3 | Refresh回读，再记录UI无法显示原值的受限项。 | 错误持久；若未实际运行/回读大整数，不能声称已证明执行传递精度。 | 持久结果与后续验证范围。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-005

**Python语法接口与导入依赖分层**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-AVAL-01](COVERAGE_MATRIX.md#f-aval-01), [F-AVAL-02](COVERAGE_MATRIX.md#f-aval-02)。数据：[TD-AVAL-02](TEST_DATA.md#td-aval-02)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 逐个上传语法、缺/重复接口、参数错误和缺依赖bundle。 | manifest/data合法，不遮蔽目标错误。 | 样本ID与配方。 |
| 2 | Check without execution逐层查看。 | 语法错误syntax FAIL；接口错误contract FAIL；缺导入依赖静态UNVERIFIED，不执行import。 | syntax/contract/dependencies。 |
| 3 | Refresh回读，重新验合法接口对照。 | 负面层稳定，合法对照可READY；静态不虚称运行依赖可用。 | 持久负例和合法对照。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-006

**manifest与文件引用错误层**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-AVAL-01](COVERAGE_MATRIX.md#f-aval-01)。数据：[TD-AVAL-03](TEST_DATA.md#td-aval-03)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 上传schema/kind/entry/build/run非法的独立bundle。 | 容器可存储不等于manifest可执行；记录早期拒绝或接受。 | 上传结果和manifest。 |
| 2 | 选择接受资产Check without execution。 | schema/kind/entry/type/build/run问题落files FAIL，后续层无凭空PASS。 | files错误及总状态。 |
| 3 | Refresh回读并选择合法Python对照。 | 错误持续且合法对照不受污染。 | 负例和合法对照状态。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-007

**编译器源码flags依赖静态限制**

修订：1；优先级：P1；套件：Core；类型：negative, boundary；状态：NOT_RUN。

功能：[F-AVAL-03](COVERAGE_MATRIX.md#f-aval-03), [F-AVAL-01](COVERAGE_MATRIX.md#f-aval-01)。数据：[TD-AVAL-07](TEST_DATA.md#td-aval-07)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择缺编译器、sources数量/路径/类型、违规flags资产。 | 只使用已安装工具作对照，不安装依赖。 | manifest与环境说明。 |
| 2 | 逐个Check without execution。 | 非法依赖BLOCKED；合法工具/flags为依赖PASS但syntax/compile未实际编译。 | dependencies和compile层。 |
| 3 | Refresh，再对C语法错误源静态检查。 | 不能静态声称C语法/编译已通过；真编译失败由UI-AVAL-013覆盖。 | 持久阶段与未执行范围。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-008

**target类型能力及架构限制**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-AVAL-01](COVERAGE_MATRIX.md#f-aval-01), [F-AVAL-03](COVERAGE_MATRIX.md#f-aval-03), [F-AVAL-05](COVERAGE_MATRIX.md#f-aval-05)。数据：[TD-AVAL-03](TEST_DATA.md#td-aval-03), [TD-AVAL-10](TEST_DATA.md#td-aval-10)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 依次选择target数组、architecture数字、未知backend、Python compile-only、异架构host、不支持chip。 | 一次一目标缺陷且数据/entry合法。 | manifest target。 |
| 2 | Check without execution查看target层。 | 类型FAIL，能力/架构UNSUPPORTED，均不READY。 | target状态原因。 |
| 3 | Refresh后检查合法host/esp32c6对照。 | 合法能力可选但无硬件执行；不得静默fallback执行异架构binary。 | 对照target/hardware层。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-009

**Python主机显式执行真实PASS**

修订：1；优先级：P0；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-AVAL-02](COVERAGE_MATRIX.md#f-aval-02), [F-AVAL-04](COVERAGE_MATRIX.md#f-aval-04)。数据：[TD-ASSET-01](TEST_DATA.md#td-asset-01)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 执行批次允许上传的可信无害代码运行；Python worker可用，无依赖安装。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择Python Sum并静态检查，核对独立expected=5/0。 | READY只为运行前置，尚无本次输出。 | ID与静态层。 |
| 2 | 点击Run executable validation，等真实worker终态；如返回job，进关联Jobs再回资产证据。 | 2个actual=5/0、expected=5/0且逐casePASS，offline与报告一致。 | 完整report、job/run ID及每case值。 |
| 3 | Refresh重选同ID展开验证。 | 报告可回读、hardware_tested=false；顶层EXECUTED或toast不能替代case证据。 | 持久report与scope。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-010

**独立预期不匹配的真实FAIL**

修订：1；优先级：P1；套件：Core；类型：negative；状态：NOT_RUN。

功能：[F-AVAL-02](COVERAGE_MATRIX.md#f-aval-02), [F-AVAL-04](COVERAGE_MATRIX.md#f-aval-04)。数据：[TD-AVAL-04](TEST_DATA.md#td-aval-04)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 可信FAIL变体及显式运行已纳入执行批次授权。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择actual=a+b+1变体，确认expected仍5/0并静态检查。 | 不修改oracle迎合输出。 | fixture、ID及静态结果。 |
| 2 | Run executable validation等终态展开完整report。 | actual=6/1对expected=5/0为逐caseFAIL，而非PASS或协议ERROR。 | 每case值、状态和总计。 |
| 3 | Refresh重新查看同ID。 | FAIL证据持久，hardware未验证，EXECUTED不掩盖FAIL。 | 持久报告。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-011

**缺失重复未知输出和异常ERROR**

修订：1；优先级：P1；套件：Extended；类型：negative；状态：NOT_RUN。

功能：[F-AVAL-02](COVERAGE_MATRIX.md#f-aval-02), [F-AVAL-04](COVERAGE_MATRIX.md#f-aval-04)。数据：[TD-AVAL-04](TEST_DATA.md#td-aval-04)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 可信runner变体执行已允许，一次只运行一个样本。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 逐个选择空/重复/未知/缺字段/NaN/异常/per-case error变体。 | 原独立case集合及expected保持不变。 | 各资产ID及变体。 |
| 2 | 逐个Run executable validation等终态展开报告。 | 协议或运行错误明确ERROR，指出原因；未覆盖case不被省略成完整PASS。 | 每case/error及总计。 |
| 3 | Refresh回读每条报告核对已观测值。 | 错误和已观测结果持久，不因某阶段绿色判整体成功。 | 持久错误矩阵。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-012

**缺Python依赖仅显式运行暴露**

修订：1；优先级：P1；套件：Core；类型：negative, recovery；状态：NOT_RUN。

功能：[F-AVAL-02](COVERAGE_MATRIX.md#f-aval-02), [F-AVAL-04](COVERAGE_MATRIX.md#f-aval-04)。数据：[TD-AVAL-02](TEST_DATA.md#td-aval-02)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 专用缺失模块名实际不存在；可信代码运行在执行批次范围。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择缺模块bundle并Check without execution。 | syntax/contract可PASS，dependencies UNVERIFIED，无自动安装。 | 静态各层。 |
| 2 | Run executable validation等待终态查看报告。 | 真实import失败ERROR，不把静态PASS等同成功，不自动下载模块。 | 模块错误和完整report。 |
| 3 | Refresh回读，再运行合法无依赖对照。 | 错误持久，不污染合法后续任务。 | 错误与对照终态。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-013

**主机C编译运行FAIL和语法错误**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-AVAL-03](COVERAGE_MATRIX.md#f-aval-03), [F-AVAL-04](COVERAGE_MATRIX.md#f-aval-04)。数据：[TD-AVAL-06](TEST_DATA.md#td-aval-06), [TD-AVAL-07](TEST_DATA.md#td-aval-07)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 已装受支持GCC/Clang；可信编译/执行已允许，本用例不安装或改工具链。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 分别选择C正例、negative数据和C语法错资产做静态检查。 | 依赖反映真实工具；静态不声称完成编译。 | manifest及静态层。 |
| 2 | 逐个Run executable validation等编译/运行终态。 | 正例compile PASS且case真PASS；negative真FAIL；语法错compile失败且无虚构offline PASS。 | 编译输出与逐case结果。 |
| 3 | Refresh回读三个报告。 | 不同失败层和actual保留，所有host hardware_tested=false。 | 持久验证与scope。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-014

**汇编多源关联与真实主机执行**

修订：1；优先级：P1；套件：Extended；类型：positive；状态：NOT_RUN。

功能：[F-AVAL-03](COVERAGE_MATRIX.md#f-aval-03)。数据：[TD-AVAL-06](TEST_DATA.md#td-aval-06)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 工具链支持本机汇编架构，示例与独立oracle已人工核实，允许编译执行。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 上传含manifest/driver.c/add.S/data.json的示例，核对build.sources。 | C和.S关联正确，汇编不误识别为数据。 | files/entry/sources。 |
| 2 | 静态后Run executable validation等终态。 | 真工具链完成编译链接；每case符合独立整数和，否则明确架构/编译错误。 | compile与逐case报告。 |
| 3 | Refresh回读完整证据。 | 结果持久且scope=host，hardware未验证。 | metadata与scope。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-015

**compile-only范围和单单元限制**

修订：1；优先级：P1；套件：Extended；类型：positive, negative；状态：NOT_RUN。

功能：[F-AVAL-03](COVERAGE_MATRIX.md#f-aval-03)。数据：[TD-AVAL-08](TEST_DATA.md#td-aval-08)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 已存在获准交叉编译器，允许编译；不安装工具或执行目标binary。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择单单元compile-only资产Check without execution。 | 真实交叉编译器存在，target/sources符合限制。 | manifest/依赖。 |
| 2 | Run executable validation展开report。 | COMPLETED且verification_scope=compile-only，无架构case PASS、hardware_tested=false，不执行foreign binary。 | compile、scope与case统计。 |
| 3 | 选择双单元变体静态检查，再Refresh回读两者。 | 双单元BLOCKED；单单元结果不被误称硬件或架构PASS。 | 限制错误与持久scope。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-016

**有界超时及部分实际结果保留**

修订：1；优先级：P1；套件：Extended；类型：negative, recovery；状态：NOT_RUN。

功能：[F-AVAL-04](COVERAGE_MATRIX.md#f-aval-04)。数据：[TD-AVAL-09](TEST_DATA.md#td-aval-09)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 有界超时fixture执行在批次许可内，不影响用户任务。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择1秒预算先yield后延迟的可信资产，静态核对run配置。 | 接口和数据合法，超时可重现且不是无限失控程序。 | timeout配置与静态层。 |
| 2 | Run executable validation等待明确终态。 | 按预算终止且ERROR/TIMEOUT清晰，已观测case保留，不伪造全部PASS。 | 时间、终态、partial case和原因。 |
| 3 | Refresh回读，并运行正常短时资产作恢复对照。 | 超时证据持续，后续正常任务可完成；UI不足证明进程树清理时记录受限。 | 持久report与恢复对照。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-017

**验证结果刷新列表与入口同步**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-AVAL-06](COVERAGE_MATRIX.md#f-aval-06)。数据：[TD-ASSET-01](TEST_DATA.md#td-asset-01)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 可信代码运行已允许，同ID不做外部变更。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 对新资产静态验证并记录ID、validated时间与Available assets状态。 | 列表和详情是同一ID最新静态结果。 | ID/状态/时间。 |
| 2 | 完成一次真实可执行验证，再Refresh重选。 | 更新为真实运行证据，不残留误导旧阶段。 | 前后列表和详情。 |
| 3 | 刷新浏览器，通过记录按钮和下拉各进入同ID。 | 两入口回读同一报告，expected/actual/scope一致。 | 两入口完整证据。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-018

**ESP-IDF资产页静态验证不烧录**

修订：1；优先级：P1；套件：Core；类型：positive；状态：NOT_RUN。

功能：[F-AVAL-05](COVERAGE_MATRIX.md#f-aval-05), [F-AVAL-07](COVERAGE_MATRIX.md#f-aval-07)。数据：[TD-AVAL-10](TEST_DATA.md#td-aval-10)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 选择esp-idf-serial资产查看target和验证控件。 | 显示Host execution only且禁用，帮助文字指向Run tests选板。 | target、按钮和帮助。 |
| 2 | Check without execution展开各层。 | 依赖按实际SDK PASS/BLOCKED，contract UNVERIFIED；compile/offline/hardware未运行。 | 完整分层。 |
| 3 | Refresh重选，再进Run tests确认可选但不提交。 | 资产持久可供明确Run，当前无烧录/硬件报告。 | Run选项与未执行范围。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。
- 此例只上传/静态验证，不点Start run，不解除DOM禁用或注入硬件验证请求。

## UI-AVAL-019

**明确选板运行资产获得真实板卡证据**

修订：1；优先级：P0；套件：Extended；类型：positive；状态：NOT_RUN。

功能：[F-AVAL-05](COVERAGE_MATRIX.md#f-aval-05)。数据：[TD-AVAL-10](TEST_DATA.md#td-aval-10), [TD-DEV-02](TEST_DATA.md#td-dev-02)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 真实ESP32-C6、已装SDK、稳定身份均满足；执行批次明确允许指定板固件变更与恢复。
- 与RUN模块真板用例交叉引用，避免无意义重复烧录。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | Run tests选Uploaded test asset、ESP32-C6 fixture和明确物理板，审查计划与固件改变范围。 | 真实稳定身份目标/受支持SDK明确，静态结果仅前置。 | 计划、端口身份与manifest。 |
| 2 | 在批次明确允许烧录后发起真实Run，等build/flash/serial终态。 | 报告关联实际板，case actual对独立expected，含board-serial及编译/烧录/串口证据。 | runID、身份、阶段与每case。 |
| 3 | Reports刷新回读；negative数据按同流程运行并核对。 | 正例真PASS、negative真FAIL，失败/中断保留已观测结果；host/static不能替代真板证据。 | 持久报告与negative对照。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。
- 记录测试后板固件状态，按批次已有恢复方案处理，不自行猜测或下载固件。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。

## UI-AVAL-020

**真实存储内容故障的完整性保护**

修订：1；优先级：P1；套件：Extended；类型：negative, recovery；状态：NOT_RUN。

功能：[F-AVAL-06](COVERAGE_MATRIX.md#f-aval-06)。数据：[TD-AVAL-11](TEST_DATA.md#td-aval-11)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- TD-AVAL-11故障条件由环境维护者在本批次允许的专用状态实际准备，普通UI不能触发。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | UI选已上传测试ID并记录原静态PASS。 | 准确定位专用测试资产，不改用户资产。 | ID、原hash和验证。 |
| 2 | 环境维护者按执行批次范围实际变更该fixture后，回浏览器Check without execution。 | files FAIL说明hash变化/文件缺失，不就绪执行。 | 真实错误和故障交接记录。 |
| 3 | Refresh回读，再用原生选择器上传原文件恢复使用。 | 损坏旧ID保留失败，新上传内容可验证；若原内容同名去重仍指损坏ID须如实记录，不能假称新ID恢复成功。 | 旧ID错误及重上传结果/恢复状态。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。
- 当前仅记录配方，不是现在改资产授权；缺故障环境整例未运行，不伪造API补coverage。

## UI-AVAL-021

**被测函数输入不包含expected字段**

修订：1；优先级：P1；套件：Extended；类型：positive；状态：NOT_RUN。

功能：[F-AVAL-02](COVERAGE_MATRIX.md#f-aval-02)。数据：[TD-AVAL-05](TEST_DATA.md#td-aval-05)。

### 前置条件

- 记录应用版本、OS、浏览器版本与专用测试批次；本用例所需fixture已实际准备。
- 执行批次的授权覆盖所需本地写入/代码执行/硬件副作用；未满足条件不执行对应步骤。
- 可信探针运行在执行批次范围，runner无原文件读取。

### 操作与逐步预期

| 步骤 | 操作 | 预期结果 | 证据 |
| --- | --- | --- | --- |
| 1 | 上传探针并核对fixture expected=true，input本身不带expected。 | oracle按契约预置；runner不读原数据文件。 | manifest与配方。 |
| 2 | 静态后Run executable validation展开两个case。 | actual=true/true且逐casePASS，表明传入data不含expected字段。 | expected/actual与完整report。 |
| 3 | Refresh回读并记录证据范围。 | host结果持久；只证明该输入契约，不推断进程安全沙箱或oracle绝对独立。 | 持久scope及范围说明。 |

### 后置条件

- 按逐步实际结果判定；独立证据不足项记受限/未覆盖，不记通过。

### 清理与数据保留

- 记录唯一前缀、实际ID、版本及前后状态；现UI无删除入口，保留测试数据。
- 后续清理或恢复只按批次已授权的专用测试范围进行，不擅删用户记录或私人状态。

### 限制与条件不足处理

- 实际执行只用真实浏览器点击、键盘与原生文件选择；不直接调用API、不注入fetch、不改DOM、不伪造后端结果。
- 当前仅编写文档，fixture未准备、用例未运行；成功toast不能替代功能证据。
