# 盛浩宇 E14 B08 个人四服务集成报告

姓名：盛浩宇；学号：241250008；日期：2026-12-03。状态：个人集成彩排通过，候选待发布。

本次使用已合并基线 `be4b296e374aa4dfd13c95c67954a1e5b28c0118` 中的小组四服务代码，个人补充测试、独立项目、实验驱动和证据。正式候选须在 E13 门禁通过且 PR 审查合并后由组长选择；当前运行是个人预发布验证，不等同于已发布版本。按分工，本次不执行 A 组交互，也不创建或移动共享 v0.9-rc 标签。

## 输入与镜像

固定样例使用本人 E11 原控制项目的既有 base/target；真实演进项目使用 E13 的传感器校准工程：base `644dc10a0bce76254d07a002cc7d36da9826c750`，target `831f65814d463cb7263d4097b774a6413cdb7368`。两类请求分别为 `inputs/sample.json`、`inputs/own.json`，未混报结果。源码实际路径均在 `data/241250008-e13e14/`，完整历史包含于 project.bundle。

四角色使用 `course-e11e12:241250008`，实际 image ID 为 `sha256:4b8ea48c5ca9d0e80aab2962aa606b32f0a46b3d39638e7af5cfd639831326bf`。DRAFT 候选使用 digest 固定的 Python 基础镜像并安装 build-essential，第一轮保留原故障复现 MISSING_MAKE，第二轮构建并验证运行输出 1。候选字节 SHA 为 `e3504428a64647cb533e5c83536540079585be4ab3c0dee97d0801d214b77ff4`；各次实际构建产物 image ID 记录在 `evidence/summary.json`，不使用 latest 作为版本依据。

## 单容器与四服务运行

单容器入口先跑固定样例，个人演进工程的单容器五阶段结果对应 E13 的 c7-recovered。四服务通过 `labs/e13e14/compose.yaml` 启动，项目名 `e14-241250008`，仅监听服务器 127.0.0.1 的 20481、20482、20483、20484 四个个人端口。四容器启动后均 healthy；仅 DRAFT 挂载 Docker socket。

| 场景 | 状态 | job_id | trace_id | 已核对产物数 |
| --- | --- | --- | --- | --- |
| e14-single-sample | SUCCEEDED | `job-645f5624710442d58eed2970768dd93b` | `trace-23f604bcb66f4ad885a770a4faeb060b` | 156 |
| c7-recovered | SUCCEEDED | `job-5701e27e747b46b58af7b91de5685c5f` | `trace-7f7c73b491534df0a2235c0f0a3ab933` | 170 |
| e14-compose-sample | SUCCEEDED | `job-06d9eece390d47859c01e82d4cc9bff1` | `trace-5a313ad371ac4a0d8c5eb40c04da3676` | 162 |
| e14-compose-own | SUCCEEDED | `job-fa3610ad56574d62a0f30170d178d011` | `trace-145f886216754712b4cc44fade1960a9` | 176 |
| e14-compose-timeout | FAILED | `job-10f362d43ba8487c9746b1011779ce37` | `trace-2b80fe288f4047f1a801c23a3044fc63` | 42 |
| e14-compose-recovered | SUCCEEDED | `job-02326a405dd84ab588e8f0ffab479e59` | `trace-1bc5c6755b0646e09bae66e44d5722c1` | 176 |

所有成功任务按 draft→full-check→incremental-check→repair→recheck 完成，阶段共享同一 job_id/trace_id。full-check 绑定 base，其余绑定 target。检查每个 stage 哈希、每个清单文件的路径归属、SHA-256 与字节数，固定样例四服务 162 项、个人演进工程四服务 176 项逐项一致；repair 消费本轮 EChecker 报告的实际字节 SHA，补丁 accepted=true，header_change 等验证全通过，最终 BuildChecker 无 MISSING。

四服务日志实际保存了本轮角色、job_id、trace_id、状态和 elapsed_ms。每个成功任务有 6 条角色处理记录（BuildChecker 3 次，其余各 1 次），四个角色全部出现且关联同一 trace；超时任务有 DRAFT FAILED / TIMEOUT 记录。核验明细见 service-log-verification.json，完整服务日志为 compose-services.log。

远端证据打包曾遗漏 7 份 .gitignore，已建 Issue #23，在同一 PR 修正 E13/E14 工作流隐藏文件配置并重跑同一固定样例。此项影响离线证据完整性，未修改五阶段运行判定；修复前缺失清单已保留，修复后的全量字节核验及 CI 链接记录在提交索引。

## 受控故障与资源回收

复制个人工程请求，将 build_timeout 设为 0.01，在新的输出目录实际调用四服务编排器。DRAFT 内层为 TIMED_OUT，HTTP 为 422 / TIMEOUT，外层为 FAILED，没有成功阶段。按任务目录检查时，无匹配 docker build 客户端、无本任务运行容器，未启动验证容器。

恢复 600 秒时限后，在另一个全新目录执行成功，job_id/trace_id 与失败任务不同。未复用失败状态或产物。最后只对 `e14-241250008` 执行 down；保存 down 日志，之后该项目容器查询为空。没有停止共享 Docker 服务或清理他人的资源。

## 候选判定与复现

本人的运行、故障恢复和扫描通过。正式跨组验收与教师隐藏测试由组长/教师补充，PR 尚需审查合并，因此发布结论为“候选待发布”。`候选发布说明.md` 按手册记录当前版本、已知限制、发布前清单和回退办法。

在全新、属于本人的服务器 checkout 中，保留同一教学 image ID，配置数字学号为本地 git user.name 后，可从 PR 中的 bundle 恢复原始输入，分步运行：

```bash
python3 scripts/students/241250008/e13_e14_lab.py restore
python3 scripts/students/241250008/e13_e14_lab.py local
python3 scripts/students/241250008/e13_e14_lab.py api
python3 scripts/students/241250008/e13_e14_lab.py single
python3 scripts/students/241250008/e13_e14_lab.py compose
python3 scripts/students/241250008/e13_e14_lab.py scan
```

已有 data/work 证据时不要覆盖或直接重复执行：驱动要求新的输入/输出目录，需使用另一个本人隔离 checkout。`prepare` 用于从本人 E11 原始目录生成新实验输入；本次精确 SHA 的复现使用 restore。Docker/Compose、镜像以及候选基础镜像的下载权限是前提；网络失败须保留日志后按新任务重跑，不能计作缺失 make 已复现。完整证据归档另保存在 `/root/241250008/E13_E14/`，提交索引固定最终 PR SHA 和 CI 链接。
