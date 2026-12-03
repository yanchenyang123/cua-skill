# 出题技能与验证索引

调用 [mac-cua-task-authoring](../mac-cua-task-authoring.md)，按[职业任务出题流程](pipeline.md)推进。一个候选可以因缺素材或缺可靠验证而等待，也可能因工作流重复被淘汰。最终只把同时过关的题计入用户要求的数量。

## 写题前

1. [occupations](../occupations.md)划定职业边界、常用应用、任务语气和 L1–L3。附 [9 份职业参考](../references/)。3D／建筑设计有文件类别清单，职业参考仍缺，应先补齐才能按该职业正式出题。
2. [asset-wanter](../asset-wanter.md)负责素材建设，技能元数据名称为 `asset-library-construction`。先从已核验的素材和真实模板出发，逐项记录授权、来源、可编辑结构与可触发的工作，再补齐业务链。
3. [occupational-case-design](../occupational-case-design.md)把原件变成有时间、版本、角色和独立证据的案例。按[设计清单](../references/occupational-case-design-case-design.md)记录 `case-design.json`，生成 `case-context-report.json`。核心文件须对业务判断有作用。

## 写题和打包

4. [task-writer](../task-writer.md)负责高层题和素材双向发现、分拣和补题。缺资产时记录缺口，无法形成自然交接时重做或过滤。
5. [asset-crossapp-tasks](../asset-crossapp-tasks.md)负责从业务工作流到任务包。先查[应用能力表](../references/asset-crossapp-tasks-apps.md)及[工作流正反例](../references/asset-crossapp-tasks-examples.md)，再写 `workflows.md`、`task.json`、`initial_setup.py`、`evaluation.py` 和素材声明。用Mac CUA 项目中的文件任务规范（`docs/evaluation/file-tasks.md`）核对协议，并保留 `mac-cua tasks validate` 生成的 `package-validation.json`。

## 检查和发布

6. [task-quality-gate](../task-quality-gate.md)检查职业、场景、工作流、措辞、素材格式、同格式的组织方式、素材内容以及复用。输出 `diversity.json` 和逐题复核记录 `reviews.json`。详见[运行说明](../references/task-quality-gate-run.md)。
7. [task-verifier-review](../task-verifier-review.md)核对题面完整性、难度和逐条可观察证据。用[独立探针](../references/task-verifier-review-probes.md)检测漏判和误拒，再结合条款映射生成 `verifier-review.json`。需要的 Mac VM 回放另行记录。
8. 最终 `quality_gate.py --admission` 检查确认过的数量、包结构、批次复核、`--case-context-review` 和 `--verifier-review`。它们需同时通过且版本一致。审查记录和探针标准答案保留在私有证据目录，不放进 Agent 的输入。

这份说明只覆盖出题与发布前的验证。模型配置、集群执行和轨迹采集遵循 Mac CUA 仓库的运行手册。
