# 盛浩宇 E13 B08 个人预检报告

姓名：盛浩宇；学号：241250008；轨道：B；日期：2026-12-03。

本次完成个人预检与回归。按本人和组长的分工，A 组项目交换、实际 A→B 报告交接以及正式跨组 C1–C8 由组长负责，本次没有执行，也没有用本地结果替代跨组结果。教师隐藏测试尚无本人的验收摘要。因此 E13 正式出口门禁记为“待小组/教师验收”，本报告中的“通过”仅指明确列出的个人预检。

## 输入、来源与适配

代码仓库为 [Delario17/B08-E7-to-the-end](https://github.com/Delario17/B08-E7-to-the-end)，分支 `student/241250008/e13-e14`，开始基线 `be4b296e374aa4dfd13c95c67954a1e5b28c0118`。工作目录 `/root/241250008/E8/B08-E7`，全部数据与实验输出位于本人 `/root/241250008` 树内。

项目从本人 E11 双 C/Make 课程工程演进，原 target 为 `4e3941a7f8c43fa9abed71ca266485489227b821`；本轮自行维护传感器校准逻辑和可执行测试，目标提交把校准参数移至 extra.h，新增 helper.o→extra.h 缺失依赖。它是本人的课程演进项目，不是 A 组提供的项目。保留原历史、新增两个完整 Git 提交、测试和 bundle：

- base：`644dc10a0bce76254d07a002cc7d36da9826c750`。
- target：`831f65814d463cb7263d4097b774a6413cdb7368`。
- 候选 Dockerfile SHA-256：`e3504428a64647cb533e5c83536540079585be4ab3c0dee97d0801d214b77ff4`。
- 教学镜像 ID：`sha256:4b8ea48c5ca9d0e80aab2962aa606b32f0a46b3d39638e7af5cfd639831326bf`。

base 的 2 个行为用例及 target 的 4 个用例实际通过，包括校准差为零、正值、负值截断和 VALUE 变化。默认 MDFixer profile 要求初始输出 1、修改 config.h 后输出 2，本项目遵守该契约。只支持顶层 main.c/helper.c、显式 Make 规则与允许的 GCC flags；不声称覆盖任意 C/C++ 工程。输入和完整项目历史见 `inputs/`。

## 本轮个人预检矩阵

| 用例 | 本轮输入/注入 | 实际观察 | 证据路径（相对 work/241250008-e13e14） | 结论 |
| --- | --- | --- | --- | --- |
| C1 | 对方实际项目和 A 当次报告 | 按分工未执行 | 由组长提供正式记录 | 不计个人通过 |
| C2 | 本人 target 上的固定 MD 报告改为 base；对改后字节重新计算哈希 | FAILED / STALE_REPORT | c2；report-bytes.json | 个人预检通过 |
| C3 | 本人固定 MD 报告末尾追加 LF，仍提交原 SHA | FAILED / ARTIFACT_HASH_MISMATCH | c3；report-bytes.json | 个人预检通过 |
| C4 | 本人真实演进项目，build_timeout=0.01 | 外层 FAILED / DRAFT_FAILED，内层 TIMED_OUT；未启动验证容器，无匹配构建客户端 | c4-timeout；c4-timeout-leftovers.json | 个人预检通过 |
| C5 | 合法候选补丁强制行为测试失败；另一次无效补丁 | 两次 accepted=false、rollback=true、source_unchanged=true；原始完整 SHA 和所有跟踪文件字节哈希相同，Git 工作区干净 | c5 | 个人预检通过 |
| C6 | 隔离 probe.log 写入假 Key，再覆盖普通内容 | 扫描退出码 1→0；保留前后 SHA 和脱敏命中；最终文件为干净内容 | c6 | 个人预检通过 |
| C7 | 不存在的 base SHA，然后原正常请求，输出目录不同 | FAILED / COMMAND_FAILED→SUCCEEDED；job/trace 不同；成功清单 URI、SHA、字节数均核对 | c7-failed；c7-recovered；c7-isolation.json | 个人预检通过 |
| C8 | 真实 HTTP API，相同键和输入提交两次，同键修改 base | 202、202 返回同一 job；第三次 409 IDEMPOTENCY_CONFLICT；任务最终 SUCCEEDED | c8-api；对应 work/api-jobs 下完整任务 | 个人预检通过 |
| H | 教师隐藏项目/异常日志 | 未收到教师摘要，未运行私有测试 | 待教师 | 待验收 |

固定 MD 是本次在本人 target 上用检测器新生成的本地输入，明确不是 A 组交付。C2/C3 实际通过完整 B 流水线触发拒绝；C5 在独立 clone/sandbox 注入，未改动原始输入项目。

| 场景 | 状态 | job_id | trace_id | 已核对产物数 |
| --- | --- | --- | --- | --- |
| c2 | FAILED | `job-0f048eefbdeb42d4b8fd0885996c9fbe` | `trace-f961fe1c1c4c47018fdea56c4e082358` | 52 |
| c3 | FAILED | `job-9192a0d17e634820bc9524a852afea3c` | `trace-927dcaaf395c40449185e654814648ee` | 52 |
| c4-timeout | FAILED | `job-dc9c980245a849d29c325e3983be1578` | `trace-2fa2e7c30166402a8ce16e9875fb5603` | 41 |
| c7-failed | FAILED | `job-339c5791ee3c4125b7a420087af03b3d` | `trace-bf9448f664c04f998309e2a92c7c8afb` | 2 |
| c7-recovered | SUCCEEDED | `job-5701e27e747b46b58af7b91de5685c5f` | `trace-7f7c73b491534df0a2235c0f0a3ab933` | 170 |

## 测试、扫描与缺陷

`python3 run_e11e12.py test` 为 19/19 通过。E13 交接/扫描测试为 9/9 通过，其中个人新增 6 项：重新计算外层哈希后仍拒绝错误 trace、错误 data.commit、其他 job 的嵌套产物、正确 hash 但错误字节数、目录越界，以及缺失日志返回扫描不完整 2。

工作区、完整 Git 历史、本人镜像由 `scripts/secret_scan.py . --history --image course-e11e12:241250008` 检查；本轮运行日志另由 `scan_runtime_logs.py work/241250008-e13e14` 检查，退出码均为 0。假 Key 只用于隔离日志，最终已覆盖，命中记录仅保留脱敏形式。

本轮未观察到服务运行判定类阻断缺陷。远端 CI 初次虽为绿色，但下载复验实际发现清单中的 7 份 .gitignore 被上传步骤默认忽略，只能核对 155/162 项。已建立 [Issue #23](https://github.com/Delario17/B08-E7-to-the-end/issues/23)，在本 PR 显式包含隐藏文件并排除 Git 元数据库；修复后的完整性复验以最终 CI 归档和提交索引为准。初始缺失清单保存在 evidence/initial-ci-artifact-gap.json，完整初始 CI 证据也保留，便于同一固定样例前后对照。首次 HTTP 辅助脚本使用自动删除容器并又尝试删除，导致辅助清理命令冲突；保存首轮记录，改为显式停止、检查和删除后用新键重跑，通过，最终没有个人 API 容器残留。此脚本修正没有修改服务的判定逻辑。

## 门禁判定与交付

个人预检通过；正式跨组矩阵、隐藏测试摘要、PR 审查合并仍由组长/教师完成。CI 以本 PR 最终提交的远端检查为准，运行链接和提交号写入 PR 与服务器提交索引。不能据本报告宣布 E13 正式门禁通过，也不能据此发布共享 v0.9-rc。

精简原始证据在本目录 `evidence/`；完整请求、stdout/stderr、退出码、trace、图、补丁和验证 sandbox 在服务器 `work/241250008-e13e14/`，本次 API 完整数据在 `work/api-jobs/` 对应 job。复现脚本为 `scripts/students/241250008/e13_e14_lab.py`。详见 E14 报告及候选发布说明。
