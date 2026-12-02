# UI 浏览器功能回归基线

文档基线：2026-11-12，America/Chicago。计划 ID：`UI-REG-PLAN-001`，文档版本：`1.1`。

适用源码版本：`0.2.2`。

```text
9dc96a5bc434227925e012e2d9a88e22191cef9348caa333a4dc27f9263edbba
```

这是可复用的测试设计，不是测试完成报告。设计库用例保持 `NOT_RUN`，数据配方保持 `NOT_PREPARED`；真实执行结果和 fixture 准备情况单独记录在 `runs/`。目前测试按用户要求暂停。后续执行使用全新独立 Chrome profile 的专用窗口；本次文档修订没有创建窗口或恢复测试。对话归档继续暂停。

## 阅读顺序

1. [Test Plan](TEST_PLAN.md)：范围、环境、执行顺序、验收与覆盖率规则。
2. [用例标准](TEST_CASE_STANDARD.md)：固定编号、原子用例、参数化、结果与变更规则。
3. [完整用例：运行、Activity、Reports](CASES_RUN_REPORTS.md)。
4. [完整用例：设备、目录、资产](CASES_DEVICES_ASSETS.md)。
5. [完整用例：全局界面、依赖、恢复、生命周期](CASES_SHELL_DEPENDENCIES.md)。
6. [测试数据目录](TEST_DATA.md)：具体准备配方和独立预期。
7. [Coverage matrix](COVERAGE_MATRIX.md)：功能—用例—类型映射及当前设计计数。
8. [执行记录模板](EXECUTION_TEMPLATE.md)：后续每版本独立保存结果与证据。
9. [Chrome 测试环境标准](BROWSER_TEST_ENVIRONMENT.md)：全新独立配置、下载目录/弹窗设置及原生文件对话框处理。

## 维护方式

`cases_*.json` 是用例、功能和测试数据的结构化源；`CASE_SCHEMA.json` 定义格式。上述三个 `CASES_*.md`、`TEST_DATA.md`、`COVERAGE_MATRIX.md` 由 `build_docs.py` 生成，避免编号和矩阵手工维护时漂移。计划、标准与执行模板单独维护。

以后修改用例时保留 ID、增加该用例 `revision`，同步变更记录。使用已存在的 Python 解释器运行文档工具：

```text
python -B docs/testing/ui/build_docs.py --write
python -B docs/testing/ui/build_docs.py --check
```

这里的命令只生成或校验本目录文档，不导入应用、不请求任何服务、不执行用例、不生成测试 fixture。不得把文档校验成功写成 UI 测试通过。无需安装依赖。

每次获准执行后按 `runs/<产品版本>/<芝加哥时间戳>/` 保存；更换浏览器环境另建批次，旧记录保留。源码指纹不涵盖此测试文档目录，文档变化以独立文档版本和用例 revision 追踪。
