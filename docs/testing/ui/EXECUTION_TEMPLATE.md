# UI 回归执行记录模板

此文件是空白模板，不是已执行批次。仅在用户要求开始测试后复制到 `runs/<version>/<YYYYMMDD_HHMMSS>/`；时间使用 America/Chicago 并记录 UTC offset。不得预填 PASS。

## 批次身份

| 字段 | 值 |
| --- | --- |
| Run ID / started / finished | 未执行 |
| Plan ID / plan version | UI-REG-PLAN-001 / 1.1 |
| Product version / source revision | 待记录 |
| Browser / version / OS / tab URL | 待记录 |
| Chrome profile / empty baseline / account and import state | 待核实；使用全新独立 profile，依据见 [环境标准](BROWSER_TEST_ENVIRONMENT.md) |
| Browser control connection / required components | 待记录；核实专用窗口实际可控且 URL 可确认 |
| Download directory / ask-before-saving setting / native dialogs | 待记录；只在测试 profile 设置，区分上传“打开”和下载“另存为” |
| UI/service identity evidence and limitations | 待记录；不得通过直接 API 补验 |
| Viewport / zoom / theme / timezone | 待记录 |
| Case baseline / revisions / selected suites | 待冻结 |
| Feature flags / dependency / hardware prerequisites | 待记录 |
| Allowed data/environment changes / deferred actions | 待记录；Upstream 暂缓决定仍需遵守 |
| Fixtures / hashes / preparation evidence | 待准备 |
| Original data and preferences baseline | 待记录 |
| Archive state | PAUSED |

浏览器环境变化另建执行批次；旧环境结果保留，不自动继承 PASS。开始执行前按 [Chrome 测试环境标准](BROWSER_TEST_ENVIRONMENT.md) 完成环境前置核对；原生对话框未完成时不判上传/下载成功。

## 逐例逐参数记录

| Case ID@revision | Parameter instance | Attempt | Preconditions | Step results | Expected / actual | App outcome | Verdict | Evidence | Defect / blocking reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 待选择 | 待冻结 | 1 | 未核实 | 未执行 | 未执行 | 未执行 | NOT_RUN | 无 | 无 |

每步记录 action、expected、actual、evidence 和时间。无参数用例填写 default。用例的聚合判定：任一已知预期违反为 FAIL；否则未完成且有阻塞为 BLOCKED；全部实例全部步骤满足才 PASS。尚未开始为 NOT_RUN。

## 缺陷记录

| Defect ID | Case / step / parameter | Severity | Minimal reproduction | Expected | Actual | Version / source | Evidence | Fix version | Retest attempt / verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 无记录 | — | — | — | — | — | — | — | — | — |

静态疑点与真实复现缺陷分开标记；不得把首次失败改写为修复后的通过。

## Coverage

| Scope | Registered features | Fully exercised | Partial | Registered cases | PASS | FAIL | BLOCKED | NOT_RUN | Justified N/A | Execution coverage | Pass rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 当前启用 UI | 待冻结 | 0 | 0 | 待冻结 | 0 | 0 | 0 | 待冻结 | 0 | 0% | — |
| 含条件/隐藏能力总清单 | 待冻结 | 0 | 0 | 待冻结 | 0 | 0 | 0 | 待冻结 | 0 | 0% | — |

另报参数实例分母及完成数。N/A 附版本适用依据；不能用它排除缺设备、缺授权和暂缓操作。列出每项未覆盖的功能、原因、补测条件和影响。

## 收尾与结论

- 新建的测试任务/报告/资产/型号与保留清单：待记录。
- 恢复的主题/侧栏/连接/测试环境及恢复证据：待记录。
- 无 UI 清理入口的数据：列出保留 ID 与后续处理，不调用隐藏端点或擅删文件。
- 未解决缺陷、BLOCKED、NOT_RUN 和发布豁免：待记录。
- 结论：NOT_EXECUTED。只有完成真实测试后才改为本批次实际结论。
