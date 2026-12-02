# 盛浩宇 E12 B08 个人接口联调报告

姓名为盛浩宇，学号为 241250008，小组为 B08，轨道为 B，日期为 2026-12-02。

## 仓库与环境

仓库现名为 [Delario17/B08-E7-to-the-end](https://github.com/Delario17/B08-E7-to-the-end)，个人分支为 `student/241250008/e12`。开始基线为 `6613053a586b31e990b31dff06698ca32044a128`，个人测试源码提交为 `c432520f6fdc10ed90513e20a42b86e8eceffa43`。

服务器工作目录为 `/root/241250008/E8/B08-E7`，沿用个人 `course-e11e12:241250008` 镜像。任务 API 绑定宿主 127.0.0.1:12408，电脑通过 SSH 转发为 127.0.0.1:22408。实际 API 客户端为本人的电脑，编排器在 B08 上串行调用各组件适配器。

## 控制样例与真实历史项目

控制样例沿用本人 E11 的双 C/Make 样例和 C0/C1，将请求切换为 mode=e12，移除 fixed_report，修复输入使用本轮增量检测输出。请求为 `data/241250008-e12-sample.json`，结果为 `work/e12-sample-241250008-01/`。

真实项目来源为 [https://github.com/Delario17/DevOps-Course-Assignment.git](https://github.com/Delario17/DevOps-Course-Assignment.git) 的 `E3/cases/mdfixer-target/fixture`，是 B08 E3 历史课程工程，原课程材料派生自 A08。基线完整 SHA 为 `c9c8aead2c1cede2b6d0e66f4c74604b8d64ca0b`，个人隔离克隆上新增 E12 目标提交为 `860bd489e34b3de6fe96786c59d8b6e9448d745d`。目标将版本输出迁到 include/version.h 并加入 DRAFT 输入，保留 include/config.h 的历史 MD，新增 include/version.h 的 MD。

使用本组既有 B08 E3 profile，声明图目标为 build/main.o、源文件为 src/main.c，包含头文件目录，初始输出 10，修改 config.h 后输出 11。来源、提交、故障和候选适配分别记录在 `data/241250008-e12-real/dataset.json` 和 student-provenance.json。候选使用已保存模式并调整 APT 镜像源，候选 SHA-256 为 `319d4f9e58ae2fe19683d7276e841c077f4f524eedf581ca7e1abef191165108`。

实际执行 `python3 labs/e11e12/prepare_b08_e3.py --source /root/241250008/B08-remote-repo --out data/241250008-e12-real`，然后执行 `python3 run_e11e12.py run --request 对应请求 --out 对应新目录`。真实结果保存在 `work/e12-real-241250008-01/`，命令日志与退出码为 `work/e12-preparation/` 下的文件。

## 五阶段及产物校验

| 场景 | 结果 | job_id | trace_id |
|---|---|---|---|
| 控制样例 | SUCCEEDED，退出 0 | job-f0240db57f39497aa33217ecdc9a0f65 | trace-af6a5323b01044c39aea25485e766da4 |
| 真实 E3 工程 | SUCCEEDED，退出 0 | job-e27d769c8ba54d43b3ae50ecc3837318 | trace-ef1a99da800843d58513c78c85ae7cfc |
| SSH 转发 HTTP 任务 | SUCCEEDED | job-832561af95de46058c35ef934e6f658b | trace-8228dbc3a1114fd5bf9cd271b31a6b3b |

每次运行均按 draft、full-check、incremental-check、repair、recheck 完成。阶段共享本次 job_id/trace_id，full-check 绑定 base_commit，其余阶段绑定 target_commit。DRAFT 第一轮实际复现 MISSING_MAKE，第二轮构建成功，运行镜像与构建 image_id 相同。

repair.data.input_report 与本轮 incremental-check 封装产物完全对应，已核对 URI、SHA-256 和字节数。两组候选均 accepted=True，五项 validation checks 全部通过，最终真实动态重检无 MISSING。真实工程保存 program-output.json，确认输出 10→11。各场景 verification.json 保存程序化核对结果，封装报告、原图、trace、补丁、验证 sandbox 和日志全部保留。

## 实际 HTTP 与 SSH 转发验证

通过 `ssh -N -L 127.0.0.1:22408:127.0.0.1:12408 root@服务器`，在电脑执行个人 api_client.py。

- health 返回 200，首次 POST 返回 202，轮询最终为 SUCCEEDED。
- 相同键、相同输入返回同一 job_id，同一键改变 target 返回 409 IDEMPOTENCY_CONFLICT。
- 下载五份阶段封装报告及 candidate.patch，响应 X-Content-SHA256、清单哈希与实际字节一致。
- 路径越界请求返回 404，实际修复消费本轮增量产物。
- 仅重启本人 API 容器后，已完成任务可查询，同一请求仍绑定原 job_id，产物字节一致。

请求哈希为 `f4353df014c0b904ad494dd17b1270f11c9e1b059e26cdce067c8cea5a117599`。HTTP 请求、状态、响应和下载文件保存在 `work/e12-api-client/`；实际任务证据为 `work/api-jobs/job-832561af95de46058c35ef934e6f658b/evidence/`。服务端日志保存为 work/e12-preparation/api-server.log。未完成状态的 SERVER_RESTARTED 行为由已有契约测试覆盖，实际重启验证针对本次已完成任务。

## 新增测试与 AI 使用

新增 `labs/e11e12/test_student_241250008_e12.py` 两项契约测试。第一项用受控 worker 异常核对 FAILED/WORKER_FAILED 落盘，重建 Store 后重复幂等键仍返回该失败任务。第二项先建立真实产物哈希，再追加换行，确认 JSON 语义相同但字节变化时拒绝 ARTIFACT_HASH_MISMATCH。

契约测试从 17 项增至 19 项，全部通过，实际命令为 `python3 run_e11e12.py test`。日志分别为 work/e12-preparation/baseline-tests.log 和 student-tests.log。编排器与 E3 适配沿用小组实现，个人贡献为两项测试、独立项目提交、真实五阶段与 SSH 客户端验证、证据核对和报告。代码、操作和文档由 Codex 按用户授权完成，独立预期来自手册与接口行为，候选沿用已保存模式。

## 提交与交接

个人 PR 为 [本次 E12 贡献](https://github.com/Delario17/B08-E7-to-the-end/pull/20)，供组长审阅合并。最终 CI 运行元数据和下载 artifact 位于 work/ci-e12/latest/。提交包的 submission-index.json 记录最终 SHA、请求、真实运行链接和归档位置。服务器与电脑各保存完整证据，数据目录保留 Git 历史以复核样例和真实工程提交。
