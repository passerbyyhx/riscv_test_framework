# UI 回归测试数据目录

全部为 NOT_PREPARED 配方；本轮未创建或上传 fixture。执行前按配方准备，冻结参数/内容哈希和独立预期。
受控文件准备不等于调用应用；文件输入仍须经真实 UI。历史/人工导入数据不能替代真实执行证据。

## TD-RUN-01

当前浏览器目录与空选择基线

- 状态：NOT_PREPARED

### 准备配方

执行阶段在Run tests记录catalog snapshot、每组index/id/name/case_count；将第一和第二个实际组记G1/G2，组数记N，各组Cases记K_i。先Clear并取消所有目标；不改变公共目录。输入测试使用实际G1/G2的数字和一个明确不在目录的正整数U。

### 独立预期

选中组集合S的数量为|S|，CATALOG CASES=sum(K_i)；重复号只出现一次；U不应接受。保存手写目录清单与UI截图作为独立核对表。

使用用例：[UI-RUN-001](CASES_RUN_REPORTS.md#ui-run-001), [UI-RUN-002](CASES_RUN_REPORTS.md#ui-run-002), [UI-RUN-003](CASES_RUN_REPORTS.md#ui-run-003), [UI-RUN-004](CASES_RUN_REPORTS.md#ui-run-004), [UI-RUN-008](CASES_RUN_REPORTS.md#ui-run-008), [UI-RUN-009](CASES_RUN_REPORTS.md#ui-run-009), [UI-RUN-010](CASES_RUN_REPORTS.md#ui-run-010), [UI-RUN-011](CASES_RUN_REPORTS.md#ui-run-011), [UI-RUN-012](CASES_RUN_REPORTS.md#ui-run-012), [UI-RUN-013](CASES_RUN_REPORTS.md#ui-run-013), [UI-RUN-016](CASES_RUN_REPORTS.md#ui-run-016), [UI-RUN-020](CASES_RUN_REPORTS.md#ui-run-020)。

## TD-RUN-02

单块专用可烧录板及Native独立预期

- 状态：NOT_PREPARED

### 准备配方

执行前由用户指定一块允许覆盖固件的测试板A，记录物理标签、端口、已确认model profile和稳定identity；经页面确认Native依赖READY。选G1，使用经独立审阅的该组输入/expected清单和case_count K1；没有独立清单时只可验证任务闭环，不可声称计算正确。

### 独立预期

配置精确对应A和G1；实际case集合与独立清单一致，每case expected/actual逐项核对；未运行、超时或断联不得算PASS；不预设未知硬件必PASS。

使用用例：[UI-RUN-007](CASES_RUN_REPORTS.md#ui-run-007), [UI-RUN-020](CASES_RUN_REPORTS.md#ui-run-020), [UI-RUN-023](CASES_RUN_REPORTS.md#ui-run-023), [UI-ACT-008](CASES_RUN_REPORTS.md#ui-act-008), [UI-ACT-012](CASES_RUN_REPORTS.md#ui-act-012)。

## TD-RUN-03

两块可独立运行的专用测试板

- 状态：NOT_PREPARED

### 准备配方

在TD-RUN-02基础上增加不同物理identity/端口的测试板B，确认两块均获准烧录、profile匹配且无其它任务占用；记录A/B照片标签与端口映射；两板采用同一G1和Samples=1。

### 独立预期

每板独立K1条计划case及状态、目标、计时证据；串行阶段先后、并行独立子目标与实际重叠事件时间可核对；不得把总计数当作每板样本。

使用用例：[UI-RUN-006](CASES_RUN_REPORTS.md#ui-run-006), [UI-RUN-021](CASES_RUN_REPORTS.md#ui-run-021), [UI-RUN-022](CASES_RUN_REPORTS.md#ui-run-022), [UI-RUN-024](CASES_RUN_REPORTS.md#ui-run-024)。

## TD-RUN-04

可信host PASS资产

- 状态：NOT_PREPARED

### 准备配方

后续制作UI_FIXTURE_SUM_PASS.zip：根manifest.json={"schema_version":"1.0","name":"UI_FIXTURE_SUM_PASS","kind":"python","entry":"runner.py","data":"cases.json","target":{"backend":"host"},"run":{"timeout_s":30}}；cases.json含[{"id":"sum-positive","input":{"a":2,"b":3},"expected":5},{"id":"sum-negative","input":{"a":-7,"b":2},"expected":-5}]并包在cases字段。runner.py为def run_tests(data, context):后循环data['cases']，yield {'id':c['id'],'actual':c['input']['a']+c['input']['b']}。经Test assets页面真实上传并记录资产ID，不执行本配方于当前文档编写阶段。

### 独立预期

人工整数加法独立预期：sum-positive=5、sum-negative=-5；2条PASS；host scope且非硬件。资产ID和哈希取自页面证据，不手填假ID。

使用用例：[UI-RUN-005](CASES_RUN_REPORTS.md#ui-run-005), [UI-RUN-017](CASES_RUN_REPORTS.md#ui-run-017)。

## TD-RUN-05

可信host确定FAIL资产

- 状态：NOT_PREPARED

### 准备配方

复制TD-RUN-04为UI_FIXTURE_SUM_FAIL.zip并更改manifest.name；runner完全相同，仅第二条expected改为999，保留独立人工真值-5；通过Test assets上传并记录ID。

### 独立预期

sum-positive PASS且actual=5；sum-negative FAIL且expected=999、actual=-5；负样本故意错误预期，应完整保留，不能被吞成ERROR或PASS。

使用用例：[UI-RUN-018](CASES_RUN_REPORTS.md#ui-run-018)。

## TD-RUN-06

可信host确定ERROR资产

- 状态：NOT_PREPARED

### 准备配方

复制TD-RUN-04为UI_FIXTURE_SUM_ERROR.zip并更改name；runner第一条照常yield actual，第二条yield {'id':'sum-negative','error':'UI_FIXTURE_EXPECTED_ERROR'}；通过Test assets上传并记录ID。

### 独立预期

第一条PASS=5；第二条ERROR并保留UI_FIXTURE_EXPECTED_ERROR；不算断言FAIL、不创造actual。

使用用例：[UI-RUN-019](CASES_RUN_REPORTS.md#ui-run-019)。

## TD-RUN-07

有取消窗口的可信host长任务

- 状态：NOT_PREPARED

### 准备配方

后续制作UI_FIXTURE_LONG.zip，manifest同TD-RUN-04但name=UI_FIXTURE_LONG、timeout_s=120。cases为long-01..long-06，各input={a:i,b:1}、expected=i+1；runner import time，首case立即yield同加法actual，其后每case先time.sleep(15)再yield。通过UI上传。该sleep在受信任未来fixture内部，不是当前会话等待或执行。

### 独立预期

独立预期actual顺序2,3,4,5,6,7。取消前确已记录的case/event必须保留；取消后的未知case不能PASS；若UI未呈现任何中间观察，只能核对已有持久事件，不可声称验证了中途值恢复。

使用用例：[UI-RUN-025](CASES_RUN_REPORTS.md#ui-run-025), [UI-ACT-008](CASES_RUN_REPORTS.md#ui-act-008), [UI-ACT-009](CASES_RUN_REPORTS.md#ui-act-009), [UI-ACT-010](CASES_RUN_REPORTS.md#ui-act-010), [UI-ACT-011](CASES_RUN_REPORTS.md#ui-act-011)。

## TD-RUN-08

声明compile-only的最小可信C资产

- 状态：NOT_PREPARED

### 准备配方

后续制作UI_FIXTURE_COMPILE_ONLY.zip：manifest schema_version=1.0,name=UI_FIXTURE_COMPILE_ONLY,kind=c,entry=fixture.c,data=cases.json,target.backend=compile-only,build.compiler为操作者已安装且允许的GCC/Clang兼容编译器，build.sources=['fixture.c']；fixture.c仅int ui_fixture_answer(void){return 5;}；dataset为一例compile-only-01,input={},expected=5。通过UI上传；不得为此安装编译器。

### 独立预期

仅生成对象的完成状态与compile-only scope，不产生架构PASS或硬件验证；缺实际编译器时BLOCKED，不猜测路径。

使用用例：预留数据，暂无引用。

## TD-RUN-09

已审阅的ESP-IDF serial硬件资产

- 状态：NOT_PREPARED

### 准备配方

执行前选用项目已公开、经资产流程审阅的esp-idf-serial示例，核实manifest target.chip=esp32c6、独立dataset及ABI；记录具体资产版本/ID和手算每例expected，并经Test assets真实上传；仅配合被授权烧录的兼容测试板。没有确定示例及独立expected时BLOCKED。

### 独立预期

报告必须有该资产和板identity、真实build/flash/serial证据；独立expected与actual逐例一致；host/compile-only结果不替代此数据。

使用用例：[UI-RUN-005](CASES_RUN_REPORTS.md#ui-run-005), [UI-RUN-015](CASES_RUN_REPORTS.md#ui-run-015), [UI-RUN-024](CASES_RUN_REPORTS.md#ui-run-024)。

## TD-ACT-01

Activity完整可见集合与字段清单

- 状态：NOT_PREPARED

### 准备配方

执行阶段清除Activity筛选但不隐藏任何原记录，记录当前全部可见job ID为B；逐项记录status/kind/profile/groups及创建时选择的证据。至少通过UI新建：G1离线任务D1、G2离线任务D2、core Check readiness任务M1、TD-RUN-05任务F1；保留实际终态，不要求maintenance READY；加入TD-RUN-07活动任务L1。其它已有行一并列入B，否则无法完整核对集合时BLOCKED。

### 独立预期

按独立表B计算每个筛选谓词及组合交集；状态与type来自任务详情，不从过滤结果反推。记录IDs而非只比数量；轮询导致状态变化时重新取得稳定快照。

使用用例：[UI-ACT-001](CASES_RUN_REPORTS.md#ui-act-001), [UI-ACT-002](CASES_RUN_REPORTS.md#ui-act-002), [UI-ACT-003](CASES_RUN_REPORTS.md#ui-act-003), [UI-ACT-004](CASES_RUN_REPORTS.md#ui-act-004), [UI-ACT-005](CASES_RUN_REPORTS.md#ui-act-005), [UI-ACT-006](CASES_RUN_REPORTS.md#ui-act-006), [UI-ACT-007](CASES_RUN_REPORTS.md#ui-act-007)。

## TD-ACT-02

仅可隐藏的专用测试任务快照

- 状态：NOT_PREPARED

### 准备配方

使用本轮新建、明确标记到执行记录的3个已结束离线job；保存ID、报告ID、日志截图、时间范围。选择一个可唯一限定其中任务的真实过滤条件；若不能唯一限定，用完整job ID搜索每次只隐藏一个。另保留一个真实活动任务以核对不能隐藏；不得将用户历史加入批准快照。

### 独立预期

确认只隐藏对话框批准快照与确认时仍已结束的交集；报告、日志保留；其它ID不隐藏；无UI恢复按钮，测试隐藏记录保留而不私下改localStorage恢复。

使用用例：[UI-ACT-013](CASES_RUN_REPORTS.md#ui-act-013), [UI-ACT-014](CASES_RUN_REPORTS.md#ui-act-014), [UI-ACT-015](CASES_RUN_REPORTS.md#ui-act-015), [UI-ACT-016](CASES_RUN_REPORTS.md#ui-act-016)。

## TD-REP-01

205条可核对的非硬件canonical报告UI_FIXTURE_REPORT_205

- 状态：NOT_PREPARED

### 准备配方

后续仅用标准库csv/json/hashlib生成fixture，禁止调用应用/API。report.schema_version='1.0',run_id='ui-fixture-report-205-v1',name='UI_FIXTURE_REPORT_205',provider='ui_fixture',verification_scope='ui_fixture_only',hardware_verified=false,status='FAIL',started_at='2026-01-02T03:04:05Z',finished_at='2026-01-02T03:05:05Z'，configuration.boards含snapshot.model=UI_BOARD_A/UI_BOARD_B，configuration.groups=['UI_ADD','UI_SLL']。cases i=1..205，case_id='UI-CASE-'+四位i，target_id奇数A偶数B，instruction前100个ADD其余SLL，group对应UI_ADD/UI_SLL；i<=200为PASS，201/202/203/204/205依次FAIL/ERROR/TIMEOUT/NOT_RUN/SKIP；普通expected=actual=2*i，201 expected=402/actual=403，202/203实际值缺失并有fixture错误，204/205没有实际执行值。第200例expected/actual均为精确整数9223372036854775807。PASS例measurement奇数用mean_cycles=10,sample_sd_cycles=2,sample_count=3,sum=30,sum_sq=308,min_cycles=8,max_cycles=12；偶数用mean_ns=100,sample_sd_ns=10,sample_count=3,sum=300,sum_sq=30200。counts明确scheduled=205,PASS=200,FAIL=1,ERROR=1,TIMEOUT=1,NOT_RUN=1,SKIP=1。CSV列严格按web_console/report_io.py:20：format,version,record_type,index,case_id,target_id,status,sample_count,mean_cycles,payload_sha256,payload_json；首行run/index0 payload={report:不含cases的元数据,cases_present:true,case_count:205}，后续case/index0..204各payload为原case；format='riscv-test-report',version='1'，payload用ensure_ascii=false,allow_nan=false,separators=(',',':')，sha256为该payload UTF-8字节；展示单元格按_safe_cell规则转义；csv.writer lineterminator='\n'，整体UTF-8 BOM。通过Import CSV上传，保存原CSV为独立oracle；当前轮不生成文件。 配方中的\n仅为LF记法，实际CSV记录终止字节必须是0A，不是反斜杠和字母n。target_id的A/B分别精确为UI_BOARD_A/UI_BOARD_B；第1例额外notes='<b>UI_FIXTURE_TEXT</b>'用于文本渲染核对。

### 独立预期

完整ID集合UI-CASE-0001..0205；A=103/B=102；ADD=100/SLL=105；PASS=200/FAIL=1/ERROR=1/TIMEOUT=1/NOT_RUN=1/SKIP=1；A∩SLL∩非PASS为201/203/205，B∩SLL∩PASS为102..200偶数50条。表格摘要205/200/1/2。任意fixture均明确非实机证据。

使用用例：[UI-REP-001](CASES_RUN_REPORTS.md#ui-rep-001), [UI-REP-002](CASES_RUN_REPORTS.md#ui-rep-002), [UI-REP-003](CASES_RUN_REPORTS.md#ui-rep-003), [UI-REP-004](CASES_RUN_REPORTS.md#ui-rep-004), [UI-REP-006](CASES_RUN_REPORTS.md#ui-rep-006), [UI-REP-007](CASES_RUN_REPORTS.md#ui-rep-007), [UI-REP-008](CASES_RUN_REPORTS.md#ui-rep-008), [UI-REP-009](CASES_RUN_REPORTS.md#ui-rep-009), [UI-REP-010](CASES_RUN_REPORTS.md#ui-rep-010), [UI-REP-011](CASES_RUN_REPORTS.md#ui-rep-011), [UI-REP-012](CASES_RUN_REPORTS.md#ui-rep-012), [UI-REP-013](CASES_RUN_REPORTS.md#ui-rep-013), [UI-REP-014](CASES_RUN_REPORTS.md#ui-rep-014), [UI-REP-015](CASES_RUN_REPORTS.md#ui-rep-015), [UI-REP-016](CASES_RUN_REPORTS.md#ui-rep-016), [UI-IO-001](CASES_RUN_REPORTS.md#ui-io-001), [UI-IO-002](CASES_RUN_REPORTS.md#ui-io-002), [UI-IO-003](CASES_RUN_REPORTS.md#ui-io-003), [UI-IO-004](CASES_RUN_REPORTS.md#ui-io-004), [UI-IO-005](CASES_RUN_REPORTS.md#ui-io-005), [UI-IO-008](CASES_RUN_REPORTS.md#ui-io-008), [UI-IO-011](CASES_RUN_REPORTS.md#ui-io-011), [UI-IO-015](CASES_RUN_REPORTS.md#ui-io-015), [UI-IO-016](CASES_RUN_REPORTS.md#ui-io-016)。

## TD-REP-02

报告命名、状态及缺失字段矩阵

- 状态：NOT_PREPARED

### 准备配方

后续按TD-REP-01同一规范生成4份小canonical CSV并分别UI导入：NAME_SUBSET配置UI_BOARD_A及当前目录G1/G2、相同catalog_id和固定start；NAME_ALL配置当前全部groups及相同catalog_id；NAME_OTHER_CATALOG配置同一全部groups但catalog_id='ui-fixture-different-catalog'；NAME_MISSING只保留name='UI_FIXTURE_MISSING'、run_id和cases=[]，去除started_at/board/groups，另保留created_at='2026-01-03T00:00:00Z'以检测错误时间回填。所有run_id均ui-fixture-name-*，非硬件标记保留；复制日期与浏览器本地时区供手算。

### 独立预期

显示名使用英文/下划线与真实start的浏览器本地时间；只有完整集合且catalog_id匹配才能All_N_Groups；不同catalog用组数/短列表；缺失start的library Started=Not recorded，不能取created_at。

使用用例：[UI-REP-001](CASES_RUN_REPORTS.md#ui-rep-001), [UI-REP-002](CASES_RUN_REPORTS.md#ui-rep-002), [UI-REP-003](CASES_RUN_REPORTS.md#ui-rep-003), [UI-REP-007](CASES_RUN_REPORTS.md#ui-rep-007)。

## TD-REP-03

超过200份报告的分页集合

- 状态：NOT_PREPARED

### 准备配方

优先用获准浏览的现有完整报告库记录已知ID集合；不足201份时，后续按TD-REP-01格式生成201个空cases的非硬件小报告，ID=ui-fixture-library-0001..0201，固定递增started_at、name含对应序号，经Import CSV逐一真实上传（页面为单文件输入，不能批量API插入）。记录排序后完整201 ID、第一次加载边界及末尾专有搜索词。此配方会保留201份测试记录，执行前确认使用专用测试数据环境；本轮不生成/导入。

### 独立预期

最初仅已加载200份，旧记录加载后新增真实ID且无重复、总集合覆盖全部；初始未加载ID搜索不匹配且范围提示准确，Load older reports后可匹配。

使用用例：[UI-REP-005](CASES_RUN_REPORTS.md#ui-rep-005)。

## TD-IO-01

真实UI下载的完整canonical CSV及往返基线

- 状态：NOT_PREPARED

### 准备配方

执行UI-IO-002时从TD-REP-01报告真实下载CSV，保留下载文件原始字节、报告ID、逐case oracle、配置、单位、大整数与原始证据；只通过浏览器Import CSV回传。若与原fixture序列化字节不同，以规范化canonical内容相等判断，不要求字节序/Source包装相等。

### 独立预期

cases顺序/集合、typed expected/actual、measurement、配置和原ID均无损；同内容再导入不新增不同证据；不以toast替代内容比对。

使用用例：[UI-REP-002](CASES_RUN_REPORTS.md#ui-rep-002), [UI-IO-006](CASES_RUN_REPORTS.md#ui-io-006), [UI-IO-007](CASES_RUN_REPORTS.md#ui-io-007), [UI-IO-014](CASES_RUN_REPORTS.md#ui-io-014)。

## TD-IO-02

同ID合法不同body与checksum损坏的独立文件

- 状态：NOT_PREPARED

### 准备配方

后续从TD-REP-01已留存CSV制作两份：CONFLICT.csv将case201.actual由403改404，保持run_id，合法json重新序列化该payload并重新计算正确sha256，保持205 case和原顺序；CHECKSUM_BAD.csv只将同一payload的403改405但保留旧sha256。使用标准库csv读取/写入避免损坏引号；记录两个变更清单，不调用应用；文件经Import CSV真实上传。

### 独立预期

CONFLICT是校验合法但身份冲突，应拒绝覆盖；CHECKSUM_BAD应校验拒绝而非身份冲突；原report201.actual必须一直403。

使用用例：[UI-IO-008](CASES_RUN_REPORTS.md#ui-io-008), [UI-IO-011](CASES_RUN_REPORTS.md#ui-io-011), [UI-IO-014](CASES_RUN_REPORTS.md#ui-io-014)。

## TD-IO-03

可复现legacy部分恢复CSV

- 状态：NOT_PREPARED

### 准备配方

后续生成UTF-8文本，header=case_id,target_id,instruction,status,expected,actual,sample_count,mean_cycles,sample_sd_cycles；两行分别['legacy-pass','UI_LEGACY','ADD','PASS','5','5','3','10','2']与['legacy-fail','UI_LEGACY','ADD','FAIL','7','8','','','']，用标准库csv.writer产生；另用case_id='=UI_FORMULA'、expected='"=1+1"'、actual='"=1+1"'的合法JSON字符串行生成独立LEGACY_FORMULA.csv，保留原字符不去撇号。经Import CSV上传。

### 独立预期

IMPORTED_PARTIAL；两例PASS=1/FAIL=1；legacy-pass measurement=10 cycles,sd2,n3；第二例统计缺失；配置/开始时间缺失且有partial说明。Formula文件字符串逐字保留，不能偷偷计算或改写。

使用用例：[UI-REP-016](CASES_RUN_REPORTS.md#ui-rep-016), [UI-IO-009](CASES_RUN_REPORTS.md#ui-io-009)。

## TD-IO-04

格式损坏CSV变体

- 状态：NOT_PREPARED

### 准备配方

后续制作独立小文件并记录字节：EMPTY.csv为0字节；HEADER_DUP.csv='case_id,status,status\na,PASS,PASS\n'；WIDTH.csv='case_id,status\na,PASS,EXTRA\n'；NON_UTF8.csv为字节FF FE 00 61；NUL.csv='case_id,status\na,PASS\u0000\n'；MALFORMED.csv='case_id,status\n"unterminated,PASS\n'。另从TD-REP-01制作VERSION_BAD.csv仅version改99且其它不变；ORDER_BAD.csv交换两个case的index而不改payload；COUNT_BAD.csv把run payload.case_count由205改204并重算该sha256。各次只能UI上传一个。 上述文本样本所有\n表示实际LF字节0A，\u0000表示实际NUL字节00；除NON_UTF8外用UTF-8编码，不写入反斜杠转义字面量。NON_UTF8必须是四个原始字节FF FE 00 61，NUL.csv必须在PASS后插入一个00字节。

### 独立预期

每文件具体无效原因可辨，拒绝后原报告库及已打开报告不被覆盖；VERSION/ORDER/COUNT不应误报为checksum问题；不把无法选择的文件后缀绕过DOM强制上传。

使用用例：[UI-IO-010](CASES_RUN_REPORTS.md#ui-io-010)。

## TD-IO-05

64MiB精确边界合法CSV与超限CSV

- 状态：NOT_PREPARED

### 准备配方

后续按versioned规范生成cases=[]的非硬件报告run_id='ui-fixture-size-exact-v1'，metadata包含ASCII padding字符串；用标准库精确调节padding使含BOM最终CSV字节数恰为67108864，且canonical report JSON<=67108864，输出生成器断言大小与sha256。另将该文件末尾追加1字节LF得67108865字节OVERSIZE.csv，payload不变。当前轮不生成；执行需专用浏览器资源和保存足够空间。

### 独立预期

恰64MiB合法文件在输入限制内；+1字节必须因大小拒绝；注意实际实现错误文案写smaller than 64MiB，判据按<=代码边界。大文件UI响应可较慢，应记录耗时而不预设通过。

使用用例：[UI-IO-012](CASES_RUN_REPORTS.md#ui-io-012), [UI-IO-013](CASES_RUN_REPORTS.md#ui-io-013)。

## TD-IO-06

新版canonical公式外观与精确typed值

- 状态：NOT_PREPARED

### 准备配方

后续按TD-REP-01规范生成ui-fixture-formula-v1：3例PASS，case_id依次'=UI_CASE','+UI_CASE','@UI_CASE'，expected/actual分别字符串'=1+1'、字符串'-7'、整数9223372036854775807；target_id='-UI_TARGET'，保留typed payload；按_safe_cell展示栏规则前缀撇号。经UI导入后再UI导出；不得打开为可执行电子表格公式。

### 独立预期

展示栏公式前缀有单引号防公式解释，payload中原字符串与integer不改；UI导回后Detail与原值类型/字符一致；不执行公式。

使用用例：[UI-IO-017](CASES_RUN_REPORTS.md#ui-io-017)。

## TD-REP-04

0/1/100/101条分页精确边界报告

- 状态：NOT_PREPARED

### 准备配方

后续依TD-REP-01规范生成4份非硬件canonical CSV，run_id分别ui-fixture-page-000/001/100/101，cases取TD-REP-01前0/1/100/101条，case_count/counts同步按实际集合重算；其它fixture标记保留。通过Import CSV逐份真实导入；原文件分别保留，当前不生成。

### 独立预期

case数0/1/100时仅Page 1 of 1且Prev/Next均禁用；101时Page1含0001..0100、Page2仅0101，来回无丢失/重复；0条显示无匹配观察而非PASS。

使用用例：[UI-REP-012](CASES_RUN_REPORTS.md#ui-rep-012)。

## TD-DEV-01

无设备基线

- 状态：NOT_PREPARED

### 准备配方

在未来执行前由人工断开专用测试板，记录OS/驱动条件；不得影响用户在用设备。

### 独立预期

Scan应空且不可注册；发现失败不能当正常空态。

使用用例：[UI-DEV-001](CASES_DEVICES_ASSETS.md#ui-dev-001)。

## TD-DEV-02

两块可区分真实设备

- 状态：NOT_PREPARED

### 准备配方

准备获准测试的A/B板，人工贴标签并记录实际COM端口；至少一块native USB提供稳定chip身份，另一块可为USB桥。只使用UI可见身份。

### 独立预期

物理标签和安全接拔确定端口对应；USB候选不等于已注册。

使用用例：[UI-DEV-002](CASES_DEVICES_ASSETS.md#ui-dev-002), [UI-DEV-007](CASES_DEVICES_ASSETS.md#ui-dev-007), [UI-DEV-008](CASES_DEVICES_ASSETS.md#ui-dev-008), [UI-DEV-009](CASES_DEVICES_ASSETS.md#ui-dev-009), [UI-DEV-010](CASES_DEVICES_ASSETS.md#ui-dev-010), [UI-DEV-011](CASES_DEVICES_ASSETS.md#ui-dev-011), [UI-CAT-003](CASES_DEVICES_ASSETS.md#ui-cat-003), [UI-CAT-008](CASES_DEVICES_ASSETS.md#ui-cat-008), [UI-AVAL-019](CASES_DEVICES_ASSETS.md#ui-aval-019)。

## TD-DEV-03

本地型号及参数

- 状态：NOT_PREPARED

### 准备配方

name=UIREG-DEV-<批次>-C6，manufacturer=UI Regression，chip=ESP32-C6，revision=R1，Specifications={"ram_kib":512,"clock_mhz":160,"tags":["regression"]}，match={}。匹配变体仅用测试板UI显示的真实vid/pid/manufacturer/product。

### 独立预期

local选项可选择；注册后Parameters应含预设ram/clock/tags及hardware_revision=R1；规则UNVERIFIED。

使用用例：[UI-DEV-003](CASES_DEVICES_ASSETS.md#ui-dev-003), [UI-DEV-007](CASES_DEVICES_ASSETS.md#ui-dev-007), [UI-DEV-008](CASES_DEVICES_ASSETS.md#ui-dev-008), [UI-DEV-009](CASES_DEVICES_ASSETS.md#ui-dev-009), [UI-CAT-003](CASES_DEVICES_ASSETS.md#ui-cat-003), [UI-CAT-008](CASES_DEVICES_ASSETS.md#ui-cat-008)。

## TD-DEV-04

型号名称JSON匹配边界

- 状态：NOT_PREPARED

### 准备配方

每个变体独立唯一名称：空名/3空格/256或257 ASCII字符；specs和match分别{bad、[]、null、1、"x"；match未知serial_number/mac键；vid=-1/65535/65536/true/"0x303a"/"bad"；product=""。

### 独立预期

非对象/格式/不允许字段拒绝；65535合法，65536/负数/布尔非法，十六进制字符串可归一。

使用用例：[UI-DEV-004](CASES_DEVICES_ASSETS.md#ui-dev-004), [UI-DEV-005](CASES_DEVICES_ASSETS.md#ui-dev-005), [UI-DEV-006](CASES_DEVICES_ASSETS.md#ui-dev-006)。

## TD-DEV-05

规格深度大小边界

- 状态：NOT_PREPARED

### 准备配方

未来准备对象根参数：深度样本为{"k1":{"k2":...{"k8":1}}}（parameters根depth=0，k8叶值depth=8）及多一层k9叶值depth=9；数组样本必须为{"items":[0,...]}，分别1000/1001元素，不能顶层数组；字符串样本{"value":"x重复4096/4097次"}。精确编码大小样本先设specs={"chunks":["x重复4096次"]共15项,"tail":"x重复N次"}；计算最终对象final={...specs,"hardware_revision":"R1"}的UTF-8 JSON字节，序列化参数ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False；分别调N使最终编码为65536和65537字节。UI会把Hardware revision写入parameters，因此必须把R1计入；每字符串不超过4096且数组不超1000，确保只命中总字节限制。不在本轮生成文件。

### 独立预期

parameters对象根depth=0，递归值depth>8拒绝；8层叶值合法、9层叶值非法。字段数组1000合法、1001非法；字符串4096合法、4097非法；最终包含hardware_revision的参数编码<=65536合法、65537非法。

使用用例：[UI-DEV-006](CASES_DEVICES_ASSETS.md#ui-dev-006)。

## TD-CAT-01

合法公共目录V1/V2

- 状态：NOT_PREPARED

### 准备配方

准备UTF-8文件：V1={"schema_version":1,"version":"<高于专用环境当前版的X.Y.Z>","profiles":[{"id":"uireg-public-c6","name":"UIREG Public C6","chip":"ESP32-C6","match":{},"validation":{"status":"UNVERIFIED","scope":[]}}]}；V2递增patch、名称改UIREG Public C6 V2并加id=uireg-public-second。标签变体validation.status为SOFTWARE_TESTED或HARDWARE_TESTED，scope=["fixture-label-only"]，evidence="synthetic label fixture, not actual hardware proof"；匹配字段使用获准板的真实共享USB字段。记录起始版和恢复快照。

### 独立预期

数字major.minor.patch比较；public/local同时可用；合成标签只验证展示，不能获得真实硬件资格。

使用用例：[UI-DEV-010](CASES_DEVICES_ASSETS.md#ui-dev-010), [UI-CAT-002](CASES_DEVICES_ASSETS.md#ui-cat-002), [UI-CAT-003](CASES_DEVICES_ASSETS.md#ui-cat-003), [UI-CAT-004](CASES_DEVICES_ASSETS.md#ui-cat-004), [UI-CAT-010](CASES_DEVICES_ASSETS.md#ui-cat-010), [UI-CAT-011](CASES_DEVICES_ASSETS.md#ui-cat-011)。

## TD-CAT-02

目录模式负面矩阵

- 状态：NOT_PREPARED

### 准备配方

从TD-CAT-01单字段派生：截断JSON、[]、null、schema_version="1"/2、version="1.2"/"01.2.3"、profiles=[]、重复ID、额外root或profile字段、HARDWARE_TESTED缺evidence/scope、sources=["http://example.invalid/a"]。

### 独立预期

非对象前端拒绝，其余明确模式错误；当前目录不变。

使用用例：[UI-CAT-005](CASES_DEVICES_ASSETS.md#ui-cat-005), [UI-CAT-006](CASES_DEVICES_ASSETS.md#ui-cat-006)。

## TD-CAT-03

版本私有ID及expected_version冲突

- 状态：NOT_PREPARED

### 准备配方

准备完全相同目录、同版不同profile名、低一patch版；私有ID冲突必须先把TD-DEV-03本地型号注册给TD-DEV-02真实测试板，再Inspect从Profile ID读取真实local ID，填入公共profile.id。无真实注册详情时此变体前置不满足，不能猜自动ID。另准备新catalog包装expected_version="0.0.0"（若现版相同则另选明确旧版）。

### 独立预期

同内容UNCHANGED；同版冲突/降级/私有ID冲突/旧expected_version拒绝且不覆盖。

使用用例：[UI-CAT-004](CASES_DEVICES_ASSETS.md#ui-cat-004), [UI-CAT-007](CASES_DEVICES_ASSETS.md#ui-cat-007), [UI-CAT-008](CASES_DEVICES_ASSETS.md#ui-cat-008), [UI-CAT-009](CASES_DEVICES_ASSETS.md#ui-cat-009)。

## TD-CAT-04

显式回滚控制文件

- 状态：NOT_PREPARED

### 准备配方

已有V1/V2快照时准备{"rollback":true,"expected_version":"<当前版>","version":"<存在的先前版>"}；负例version为不存在的0.0.0及rollback="true"。这是控制对象，非普通catalog。

### 独立预期

合法请求回到指定快照；无快照/flag非布尔明确错误。

使用用例：[UI-CAT-011](CASES_DEVICES_ASSETS.md#ui-cat-011)。

## TD-CAT-05

受控远程更新与故障源

- 状态：NOT_PREPARED

### 准备配方

未来由环境维护者在专用状态配置获准GitHub HTTPS源；提供TD-CAT-01目录或version/catalog_url/sha256 manifest。准备正确SHA、错误SHA、版本不符、同版内容冲突；无源基线、人工断网各单独记录。浏览器无源编辑器，不在本轮写配置。

### 独立预期

真实源版本与字节SHA确定UPDATE_AVAILABLE/UP_TO_DATE/CHECK_FAILED；检查不自动应用，不伪造响应。

使用用例：[UI-CAT-001](CASES_DEVICES_ASSETS.md#ui-cat-001), [UI-CAT-002](CASES_DEVICES_ASSETS.md#ui-cat-002), [UI-CAT-010](CASES_DEVICES_ASSETS.md#ui-cat-010), [UI-CAT-012](CASES_DEVICES_ASSETS.md#ui-cat-012)。

## TD-ASSET-01

最小独立Python bundle

- 状态：NOT_PREPARED

### 准备配方

未来生成ui-reg-python.zip：manifest.json={"schema_version":"1.0","name":"UIREG Python Sum","kind":"python","entry":"runner.py","data":"cases.json","target":{"backend":"host"},"run":{"timeout_s":30}}；runner.py定义普通def run_tests(data, context)，return列表[{"id":c["id"],"actual":c["input"]["a"]+c["input"]["b"]} for c in data["cases"]]；cases.json={"cases":[{"id":"add-01","input":{"a":2,"b":3},"expected":5},{"id":"add-02","input":{"a":-1,"b":1},"expected":0}]}。3文件放ZIP根。

### 独立预期

人工整数加法独立预期5/0；2个实际case逐项PASS；host hardware_tested=false。

使用用例：[UI-AVAL-001](CASES_DEVICES_ASSETS.md#ui-aval-001), [UI-AVAL-009](CASES_DEVICES_ASSETS.md#ui-aval-009), [UI-AVAL-017](CASES_DEVICES_ASSETS.md#ui-aval-017)。

## TD-ASSET-02

单文件及无manifest推断

- 状态：NOT_PREPARED

### 准备配方

从TD-ASSET-01分离runner.py/cases.json，并生成语义相同cases.yaml。无manifest ZIP包含runner.py+cases.json；多程序ZIP加other.py；多数据ZIP加cases.yaml。通过真实多选再测试runner.py+cases.json自动关联。

### 独立预期

单程序无data可存储但不就绪；唯一data可推断；多程序需manifest，多data不得任意选oracle。

使用用例：[UI-ASSET-002](CASES_DEVICES_ASSETS.md#ui-asset-002), [UI-ASSET-003](CASES_DEVICES_ASSETS.md#ui-asset-003), [UI-ASSET-011](CASES_DEVICES_ASSETS.md#ui-asset-011), [UI-ASSET-012](CASES_DEVICES_ASSETS.md#ui-asset-012), [UI-AVAL-002](CASES_DEVICES_ASSETS.md#ui-aval-002), [UI-AVAL-003](CASES_DEVICES_ASSETS.md#ui-aval-003)。

## TD-ASSET-03

版本与Unicode名称

- 状态：NOT_PREPARED

### 准备配方

ui-reg-version.json V1为TD-ASSET-02数据；同名同字节重传；V2只把第二case input改a=2,b=-2，expected仍0。另备中文 文件.json及OS允许的特殊符号名称；Windows不允许的名称不伪造HTTP。

### 独立预期

V1重复ID/version不变，V2新ID/version且旧版仍可回读；名称按文本显示。

使用用例：[UI-ASSET-005](CASES_DEVICES_ASSETS.md#ui-asset-005), [UI-ASSET-013](CASES_DEVICES_ASSETS.md#ui-asset-013)。

## TD-ASSET-04

扩展名矩阵

- 状态：NOT_PREPARED

### 准备配方

准备.py/.c/.h/.s/.S/.asm/.json/.yaml/.yml/.txt/.md/.ld/.exe：C=int f(void){return 0;}，汇编仅无害注释，数据复用两cases；只检查存储，代码不执行。过滤器外样本用原生All files。

### 独立预期

以后记录真实接受/拒绝；.S归一.s；.asm选择器与后端集合静态不一致，只是待实测疑点。

使用用例：[UI-ASSET-004](CASES_DEVICES_ASSETS.md#ui-asset-004)。

## TD-ASSET-05

字节和basename边界

- 状态：NOT_PREPARED

### 准备配方

未来准备0/1/16MiB/16MiB+1字节.txt，填无害文本；160和161字符ASCII简单basename（含扩展名且OS允许），唯一ui-reg前缀。

### 独立预期

1字节至16MiB含边界、最多160字符；存储txt不代表DATA_VALID。

使用用例：[UI-ASSET-006](CASES_DEVICES_ASSETS.md#ui-asset-006)。

## TD-ASSET-06

容器及成员错误

- 状态：NOT_PREPARED

### 准备配方

分别生成非ZIP字节bad.zip、空ZIP、仅目录ZIP、含readme.exe ZIP、坏成员CRC ZIP、manifest.json=[]及截断JSON ZIP；每个只一个缺陷。

### 独立预期

明确上传失败且无可用新资产；坏容器不记作存储成功。

使用用例：[UI-ASSET-007](CASES_DEVICES_ASSETS.md#ui-asset-007)。

## TD-ASSET-07

ZIP路径冲突特殊成员

- 状态：NOT_PREPARED

### 准备配方

用ZIP工具分别制造../escape.py、/absolute.py、反斜线a/b变体、C:/x.py、a/./b.py、>240字符名、重复same.py、A.py+a.py、a.py与a.py/child.py、Unix symlink/FIFO模式、加密ZIP；每个附无害runner.py且仅一个目标缺陷。

### 独立预期

全部目标样本拒绝；纯UI不能独立证明无目录外写入或staging清理。

使用用例：[UI-ASSET-008](CASES_DEVICES_ASSETS.md#ui-asset-008), [UI-ASSET-009](CASES_DEVICES_ASSETS.md#ui-asset-009)。

## TD-ASSET-08

ZIP资源边界

- 状态：NOT_PREPARED

### 准备配方

生成128/129个1字节.txt成员；展开32MiB/32MiB+1及单成员16MiB/16MiB+1；总上传<=16MiB且目标外限制合法。展开样本用多段可压缩但实际比率<250内容；250:1上下样本按真实ZIP元信息计算比率，记录精确压缩/展开字节，防止其它限额抢先触发。

### 独立预期

目标边界独立命中才算覆盖；128、32MiB、250:1以内合法，超限拒绝。

使用用例：[UI-ASSET-010](CASES_DEVICES_ASSETS.md#ui-asset-010)。

## TD-AVAL-01

case数据契约矩阵

- 状态：NOT_PREPARED

### 准备配方

独立派生cases=[]、100000/100001条、重复ID、空/空白/201字符/换行ID、非对象case、缺expected、input=[]、JSON NaN/Infinity、坏YAML；合法expected=null/true/9007199254740993。大整数直接保存文本，不经JS数值序列化。

### 独立预期

非法data FAIL；合法JSON类型及精确整数保持；缺input实现允许，不误判必填。

使用用例：[UI-AVAL-004](CASES_DEVICES_ASSETS.md#ui-aval-004)。

## TD-AVAL-02

Python语法接口依赖矩阵

- 状态：NOT_PREPARED

### 准备配方

派生runner.py：def broken(:；无run_tests；两个顶层同名run_tests；1参/3参/*args/**kwargs；正确两参但顶层import ui_reg_missing_module_987654321。其余manifest/data合法。

### 独立预期

syntax与contract失败区分；缺import静态UNVERIFIED，仅显式运行才ERROR，无自动安装。

使用用例：[UI-AVAL-005](CASES_DEVICES_ASSETS.md#ui-aval-005), [UI-AVAL-012](CASES_DEVICES_ASSETS.md#ui-aval-012)。

## TD-AVAL-03

manifest和target矩阵

- 状态：NOT_PREPARED

### 准备配方

从Python bundle派生schema_version="2.0"、kind未知/c与.py不符、entry缺文件/../x.py、build=[]、run=[]、target=[]、target.architecture=1、未知backend、Python compile-only、host architecture="ui-reg-nonexistent-arch"。

### 独立预期

上传存储与静态可执行分离；files或target对应FAIL/UNSUPPORTED，不伪造READY。

使用用例：[UI-AVAL-006](CASES_DEVICES_ASSETS.md#ui-aval-006), [UI-AVAL-008](CASES_DEVICES_ASSETS.md#ui-aval-008)。

## TD-AVAL-04

真实FAIL及协议ERROR

- 状态：NOT_PREPARED

### 准备配方

独立ZIP变体runner输出actual=a+b+1；return []；重复同ID；额外unknown-01；缺actual/error；actual=float("nan")；raise RuntimeError("UIREG expected failure")；单case {"id":...,"error":"UIREG per-case error"}。原expected保持5/0。

### 独立预期

加1实际6/1为FAIL，其余协议/运行错误ERROR，保留已观测结果；不改oracle迎合输出。

使用用例：[UI-AVAL-010](CASES_DEVICES_ASSETS.md#ui-aval-010), [UI-AVAL-011](CASES_DEVICES_ASSETS.md#ui-aval-011)。

## TD-AVAL-05

expected输入隔离探针

- 状态：NOT_PREPARED

### 准备配方

Python两参runner返回[{"id":c["id"],"actual":("expected" not in c)} for c in data["cases"]]；两case expected均true，input不含expected；runner不打开原数据文件。

### 独立预期

实际true/true证明此输入契约不带expected；不宣称代码安全沙箱或oracle绝对独立。

使用用例：[UI-AVAL-021](CASES_DEVICES_ASSETS.md#ui-aval-021)。

## TD-AVAL-06

已有C汇编示例

- 状态：NOT_PREPARED

### 准备配方

未来人工审读并打包examples/web_assets/host_c_sum/的manifest.json/test_sum.c/data.json；negative使用data_negative.json。汇编打包host_assembly_sum/的manifest.json/driver.c/add.S/data.json。人工独立确认整数和，编译器仅选已装获准GCC/Clang。

### 独立预期

正例actual逐case等于独立整数和，negative真实FAIL；编译PASS不能代替offline结果。

使用用例：[UI-AVAL-013](CASES_DEVICES_ASSETS.md#ui-aval-013), [UI-AVAL-014](CASES_DEVICES_ASSETS.md#ui-aval-014)。

## TD-AVAL-07

构建限制和C语法错

- 状态：NOT_PREPARED

### 准备配方

派生C manifest：compiler="ui-reg-compiler-does-not-exist"，sources空/33项/缺文件/.json，flags含-o输出覆盖、@args、-fplugin=x；合法对照-O0/-Wall；语法错源单独变体。

### 独立预期

错误依赖/源码/flags静态BLOCKED；C语法仅真正编译失败，静态不虚报已编译。

使用用例：[UI-AVAL-007](CASES_DEVICES_ASSETS.md#ui-aval-007), [UI-AVAL-013](CASES_DEVICES_ASSETS.md#ui-aval-013)。

## TD-AVAL-08

compile-only

- 状态：NOT_PREPARED

### 准备配方

单add.c内容int add(int a,int b){return a+b;}；manifest kind=c,entry=add.c,data=cases.json,target.backend=compile-only,build.sources=["add.c"]，compiler为已装获准交叉编译器。双单元变体另加other.c及sources项。

### 独立预期

单单元COMPLETED/compile-only，零架构PASS、无hardware；双单元静态BLOCKED。

使用用例：[UI-AVAL-015](CASES_DEVICES_ASSETS.md#ui-aval-015)。

## TD-AVAL-09

有界超时及部分输出

- 状态：NOT_PREPARED

### 准备配方

Python bundle run.timeout_s=1，runner先yield第一个case真实整数和，再time.sleep(10)后yield其它；代码无网络/文件写。另备timeout_s=0和超当前上限变体。

### 独立预期

真实超时ERROR/TIMEOUT且已观测case保留；部分结果不是完整PASS；非法预算明确拒绝。

使用用例：[UI-AVAL-016](CASES_DEVICES_ASSETS.md#ui-aval-016)。

## TD-AVAL-10

ESP32-C6示例及不支持目标

- 状态：NOT_PREPARED

### 准备配方

未来审读并打包examples/web_assets/esp32c6_sum/的manifest.json/test_sum.c/add.S/data.json；negative用data_negative.json；派生chip="unsupported-chip"、Python kind+esp-idf-serial变体。人工确认独立加法oracle。

### 独立预期

资产页静态不flash；只有明确选真实板Run产生board-serial证据；negative expected不迎合实测。

使用用例：[UI-AVAL-008](CASES_DEVICES_ASSETS.md#ui-aval-008), [UI-AVAL-018](CASES_DEVICES_ASSETS.md#ui-aval-018), [UI-AVAL-019](CASES_DEVICES_ASSETS.md#ui-aval-019)。

## TD-AVAL-11

完整性故障交接条件

- 状态：NOT_PREPARED

### 准备配方

先UI上传Python fixture记录真实ID；未来仅在该批次允许的专用状态，由环境维护者改此测试runner.py一字节或删除该文件，保留恢复副本。本轮不制造故障、不改私人资产。

### 独立预期

files FAIL说明hash改变或文件缺失；普通UI不能编辑存储资产，不注入响应补覆盖。

使用用例：[UI-AVAL-020](CASES_DEVICES_ASSETS.md#ui-aval-020)。

## TD-SHELL-01

当前真实浏览器入口和可见页面基线

- 状态：NOT_PREPARED

### 准备配方

未来执行开始时只从用户已打开的项目控制台读取URL、可见版本、当前页、主题、折叠状态、缩放与视口；不打开私人配置或凭据。

### 独立预期

截图与测试运行记录；当前没有采集或准备。

使用用例：[UI-SHELL-001](CASES_SHELL_DEPENDENCIES.md#ui-shell-001), [UI-SHELL-002](CASES_SHELL_DEPENDENCIES.md#ui-shell-002), [UI-SHELL-003](CASES_SHELL_DEPENDENCIES.md#ui-shell-003), [UI-SHELL-004](CASES_SHELL_DEPENDENCIES.md#ui-shell-004), [UI-SHELL-005](CASES_SHELL_DEPENDENCIES.md#ui-shell-005), [UI-SHELL-006](CASES_SHELL_DEPENDENCIES.md#ui-shell-006), [UI-SHELL-007](CASES_SHELL_DEPENDENCIES.md#ui-shell-007), [UI-SHELL-008](CASES_SHELL_DEPENDENCIES.md#ui-shell-008), [UI-SHELL-012](CASES_SHELL_DEPENDENCIES.md#ui-shell-012), [UI-SHELL-013](CASES_SHELL_DEPENDENCIES.md#ui-shell-013), [UI-SHELL-017](CASES_SHELL_DEPENDENCIES.md#ui-shell-017), [UI-REC-001](CASES_SHELL_DEPENDENCIES.md#ui-rec-001)。

## TD-SHELL-02

导航和布局视口集合

- 状态：NOT_PREPARED

### 准备配方

未来通过正常浏览器窗口调整或浏览器自带响应式UI取得预登记viewport参数：1920、1280、701、700、390、370、369px；记录实际viewport。无法取得的参数实例记BLOCKED，不从冻结分母移除，不用近似窗口外尺寸冒充。

### 独立预期

实际页面可见性、横向滚动、卡片列数和控件可达性；禁止JS尺寸注入。

使用用例：[UI-SHELL-005](CASES_SHELL_DEPENDENCIES.md#ui-shell-005), [UI-SHELL-007](CASES_SHELL_DEPENDENCIES.md#ui-shell-007), [UI-SHELL-011](CASES_SHELL_DEPENDENCIES.md#ui-shell-011), [UI-SHELL-014](CASES_SHELL_DEPENDENCIES.md#ui-shell-014), [UI-SHELL-015](CASES_SHELL_DEPENDENCIES.md#ui-shell-015), [UI-SHELL-017](CASES_SHELL_DEPENDENCIES.md#ui-shell-017)。

## TD-SHELL-03

七个真实help触发器清单

- 状态：NOT_PREPARED

### 准备配方

未来从Run tests和Dependencies找到七个真实问号触发器；不创建三个不存在的Action help主机。

### 独立预期

各字段标签及app.js HELP定义对应的实际文本。

使用用例：[UI-SHELL-009](CASES_SHELL_DEPENDENCIES.md#ui-shell-009), [UI-SHELL-010](CASES_SHELL_DEPENDENCIES.md#ui-shell-010), [UI-SHELL-011](CASES_SHELL_DEPENDENCIES.md#ui-shell-011)。

## TD-SHELL-04

只读列表刷新基线

- 状态：NOT_PREPARED

### 准备配方

未来从真实UI记录已显示Activity/job ID、Reports条目和Devices显示状态；不为刷新测试创建硬件或任务。

### 独立预期

刷新前后同一真实记录及未出现新run/maintenance任务。

使用用例：[UI-SHELL-016](CASES_SHELL_DEPENDENCIES.md#ui-shell-016)。

## TD-DEP-01

四单项自然存在的真实环境

- 状态：NOT_PREPARED

### 准备配方

使用现有Core/Native/Upstream/Console状态；未来只通过各profile的Check readiness形成证据，不预设READY、不安装或修复。

### 独立预期

新维护job ID、实际readiness、检查项和Activity详情。

使用用例：[UI-DEP-001](CASES_SHELL_DEPENDENCIES.md#ui-dep-001), [UI-DEP-002](CASES_SHELL_DEPENDENCIES.md#ui-dep-002), [UI-DEP-003](CASES_SHELL_DEPENDENCIES.md#ui-dep-003), [UI-DEP-004](CASES_SHELL_DEPENDENCIES.md#ui-dep-004), [UI-DEP-005](CASES_SHELL_DEPENDENCIES.md#ui-dep-005), [UI-DEP-006](CASES_SHELL_DEPENDENCIES.md#ui-dep-006), [UI-DEP-008](CASES_SHELL_DEPENDENCIES.md#ui-dep-008), [UI-DEP-014](CASES_SHELL_DEPENDENCIES.md#ui-dep-014), [UI-REC-002](CASES_SHELL_DEPENDENCIES.md#ui-rec-002)。

## TD-DEP-02

支持All capability的真实服务

- 状态：NOT_PREPARED

### 准备配方

未来在当前服务正常UI确认All dependencies可见且可选；若无该能力直接BLOCKED，不修改feature或DOM。

### 独立预期

一个父job和四profile真实结果。

使用用例：[UI-DEP-007](CASES_SHELL_DEPENDENCIES.md#ui-dep-007), [UI-DEP-008](CASES_SHELL_DEPENDENCIES.md#ui-dep-008), [UI-DEP-014](CASES_SHELL_DEPENDENCIES.md#ui-dep-014), [UI-DEP-017](CASES_SHELL_DEPENDENCIES.md#ui-dep-017), [UI-DEP-019](CASES_SHELL_DEPENDENCIES.md#ui-dep-019)。

## TD-DEP-03

可打开清理确认但不删除的独占Core/Native环境

- 状态：NOT_PREPARED

### 准备配方

未来先真实检查；仅当profile为Core或Native、框架idle、完整证据loaded、owned=true、can_clear=true且有精确clear target时可用。前置不成立则BLOCKED，不通过安装/改所有权制造条件。

### 独立预期

清理前后同一路径、所有权、readiness，以及Activity无clear任务；仅UI可观察保全，不是文件逐字节证明。

使用用例：[UI-DEP-010](CASES_SHELL_DEPENDENCIES.md#ui-dep-010), [UI-DEP-011](CASES_SHELL_DEPENDENCIES.md#ui-dep-011), [UI-DEP-012](CASES_SHELL_DEPENDENCIES.md#ui-dep-012), [UI-DEP-013](CASES_SHELL_DEPENDENCIES.md#ui-dep-013)。

## TD-DEP-04

真实活动窗口和框架忙碌条件

- 状态：NOT_PREPARED

### 准备配方

未来仅用允许的真实Check readiness或已授权Offline console self-test形成活动任务；可使用第二真实UI页面发起独立允许任务。若任务太快则记录未形成，不加延时/不伪造后台。

### 独立预期

Activity中实际ACTIVE任务、对应依赖按钮状态和最终任务数量。

使用用例：[UI-DEP-012](CASES_SHELL_DEPENDENCIES.md#ui-dep-012), [UI-DEP-013](CASES_SHELL_DEPENDENCIES.md#ui-dep-013), [UI-DEP-019](CASES_SHELL_DEPENDENCIES.md#ui-dep-019)。

## TD-DEP-05

自然采用的外部或无独占所有权环境

- 状态：NOT_PREPARED

### 准备配方

未来仅在现有readiness自然报告external/unowned时使用；不读取配置内容、不篡改receipt或环境路径来构造。

### 独立预期

readiness ownership、can_install、can_clear和实际UI拒绝状态。

使用用例：[UI-DEP-009](CASES_SHELL_DEPENDENCIES.md#ui-dep-009)。

## TD-DEP-06

另行授权的缺失受管安装条件

- 状态：NOT_PREPARED

### 准备配方

当前不准备。未来需要用户另行允许Core/Native实际安装、存在真实eligible missing依赖且无外部环境风险；不先破坏正常环境制造缺失。

### 独立预期

安装job、diagnostics、后检真实readiness、Activity和保留失败信息。

使用用例：[UI-DEP-015](CASES_SHELL_DEPENDENCIES.md#ui-dep-015), [UI-DEP-016](CASES_SHELL_DEPENDENCIES.md#ui-dep-016), [UI-DEP-022](CASES_SHELL_DEPENDENCIES.md#ui-dep-022)。

## TD-DEP-07

All安装条件及Upstream禁止构建约束

- 状态：NOT_PREPARED

### 准备配方

当前不准备且受阻。All install可能pull/build Upstream，不能从UI排除；在用户约束不变时不形成执行条件。

### 独立预期

明确BLOCKED记录和未执行安装；不能以按钮可见作为安装验收。

使用用例：[UI-DEP-017](CASES_SHELL_DEPENDENCIES.md#ui-dep-017)。

## TD-DEP-08

另行授权的可删除独占环境及恢复计划

- 状态：NOT_PREPARED

### 准备配方

当前不准备。未来单独允许真实Core/Native删除且确认精确目标、保留范围和恢复途径后才可用；不得用现有用户环境临时造前置。

### 独立预期

UI实际removed/preserved证据、后检、Activity和经批准的恢复结果。

使用用例：[UI-DEP-018](CASES_SHELL_DEPENDENCIES.md#ui-dep-018)。

## TD-DEP-09

已有真实不支持All的旧服务

- 状态：NOT_PREPARED

### 准备配方

当前不准备。仅用户已提供正常运行的真实旧服务时复用其浏览器入口；不安装或启动另一服务、不改health/session。

### 独立预期

All选项实际隐藏；四单项正常可用。

使用用例：[UI-DEP-020](CASES_SHELL_DEPENDENCIES.md#ui-dep-020)。

## TD-REC-01

真实断线与可恢复的浏览器连接条件

- 状态：NOT_PREPARED

### 准备配方

当前不准备。未来另行允许后，可通过浏览器正常UI的Network Offline切换真实失败并恢复Online，或利用实际自然断线；不得请求替身、改响应、注入fetch或停止服务来替代本前置。

### 独立预期

连接指示、真实请求失败呈现、保留证据、恢复后的同job结果。

使用用例：[UI-REC-002](CASES_SHELL_DEPENDENCIES.md#ui-rec-002), [UI-REC-003](CASES_SHELL_DEPENDENCIES.md#ui-rec-003)。

## TD-REC-02

可在后台完成的真实允许任务

- 状态：NOT_PREPARED

### 准备配方

未来使用已获准的readiness检查或既有允许任务，记录job ID后切到已有其他浏览器页再回来；不启动硬件执行。

### 独立预期

同job在前台恢复后显示实际终态且无重复提交。

使用用例：[UI-REC-004](CASES_SHELL_DEPENDENCIES.md#ui-rec-004)。

## TD-LIFE-01

另行授权的服务维护和正常恢复入口

- 状态：NOT_PREPARED

### 准备配方

当前不准备。未来需用户另行授权Stop，业务已空闲并由用户确认既有正式launcher恢复途径；本轮不启动/停止服务。

### 独立预期

服务停止后的真实不可连接和正常恢复后的session版本、页面数据。

使用用例：[UI-LIFE-001](CASES_SHELL_DEPENDENCIES.md#ui-life-001), [UI-LIFE-002](CASES_SHELL_DEPENDENCIES.md#ui-life-002)。

## TD-LIFE-02

允许跨console停机的真实独立worker

- 状态：NOT_PREPARED

### 准备配方

当前不准备。未来仅另行允许的真实独立worker且足够长可观察时，记录job ID；正式恢复服务由用户按既有入口完成，不通过脚本代建结果。

### 独立预期

同worker跨console停止仍继续、恢复后最终事件和结果连续。

使用用例：[UI-LIFE-002](CASES_SHELL_DEPENDENCIES.md#ui-life-002)。

## TD-DB-01

默认database关闭的正常服务

- 状态：NOT_PREPARED

### 准备配方

未来从当前正常UI检查默认门控；不读取连接/凭据、不开启feature，不创建数据库。

### 独立预期

导航和Source选项隐藏、#database回Run、刷新后仍隐藏。

使用用例：[UI-DB-001](CASES_SHELL_DEPENDENCIES.md#ui-db-001), [UI-DB-002](CASES_SHELL_DEPENDENCIES.md#ui-db-002), [UI-DB-003](CASES_SHELL_DEPENDENCIES.md#ui-db-003)。

## TD-DEP-10

当前禁止构建约束下可证实的预置Upstream镜像安装路径

- 状态：NOT_PREPARED

### 准备配方

当前不准备。未来只有执行批次覆盖Upstream安装且暂缓已解除、Linux engine真实可用、现有环境使用受信的digest-pinned预置镜像，并能从已有获准运行说明/正常UI证据确认只pull不build时可用；不读取私人配置、不改配置制造条件。无此证据则BLOCKED。

### 独立预期

真实install job、pull而非build的实际阶段/日志、工具版本后检和Activity一致；镜像不存在或网络故障如实失败。

使用用例：[UI-DEP-021](CASES_SHELL_DEPENDENCIES.md#ui-dep-021)。

## TD-DEP-11

获准受管安装中自然发生的真实故障

- 状态：NOT_PREPARED

### 准备配方

当前不准备。未来在批次授权覆盖的Core或Native独占受管目标及已确认恢复范围内，只有真实下载、网络或工具错误自然存在或自然发生时使用；不改系统权限、不破坏环境、不篡改下载源、不伪造HTTP/工具退出码。不能形成时BLOCKED。

### 独立预期

真实失败job、错误原因和日志、失败后的实际readiness；即使后检READY也保留安装失败事实。

使用用例：[UI-DEP-022](CASES_SHELL_DEPENDENCIES.md#ui-dep-022)。

## TD-DEP-12

获准All实际安装的可观察中途取消窗口

- 状态：NOT_PREPARED

### 准备配方

当前不准备。未来批次覆盖All安装且安装暂缓明确解除，并满足Upstream不构建限制或相关限制已明确解除；需真实eligible missing受管项和足够长的真实安装窗口。只使用正常UI，不注入延时或造假任务。

### 独立预期

真实All父install job取消请求、实际安全边界终态、已尝试profile实际后检、未处理NOT_RUN及保留日志；可能留下部分安装副作用。

使用用例：[UI-DEP-023](CASES_SHELL_DEPENDENCIES.md#ui-dep-023)。
