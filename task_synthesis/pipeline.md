# 职业任务出题流程

统一调用入口是 [mac-cua-task-authoring](../mac-cua-task-authoring.md)。也可查[技能与验证索引](README-authoring.md)。这里适用于从职业原件发现可执行、可评分的 Mac CUA 任务。历史的应用视角图和轨迹回流流程单独保存。

写题和打包之间使用[工作流交接记录](../references/occupational-case-design-workflow-handoff.md)确认业务判断及其下游影响。用最终版本反查，按条款验收真实终态。设计难度和[实测难度](../references/mac-cua-task-authoring-difficulty-calibration.md)分别记录。

1. **选职业和原件。** [occupations](../occupations.md)限定职业职责与应用，并按委托关系和工作触发点规划本批题面口吻。[asset-wanter](../asset-wanter.md)从已核验素材库、用户本地 source-pool 和职业文件目录寻找原件或真实模板。目录中的下载链接只是线索。
2. **先组案例，再写题。** [occupational-case-design](../occupational-case-design.md)梳理触发条件、版本关系、事实来源和交付对象。普通题至少三份不同核心输入，L3 至少四份。拿掉每份材料都应影响证据、判断或已有成果。补充原件后回到案例。
3. **发现候选并分拣。** [task-writer](../task-writer.md)从场景和素材双向发现题目。暂缺核心素材就记录为 `needs-assets`。高层题写工作委托和结果要求，难度标注看真实决策和自主规划。
4. **打包并做基础验证。** [asset-crossapp-tasks](../asset-crossapp-tasks.md)先明确跨应用事实交接，再准备流程记录、题面、输入、初始化和评分。用 Mac CUA 项目中的文件任务规范（`docs/evaluation/file-tasks.md`）声明路径、应用和捕获产物。基础校验用 `mac-cua tasks validate`。
5. **分别复核候选。** 案例检查读[真实素材设计清单](../references/occupational-case-design-case-design.md)。[task-quality-gate](../task-quality-gate.md)检查题面、工作流和素材的批次分布。[task-verifier-review](../task-verifier-review.md)逐项核对题面、难度、验收证据以及独立的正确变体和错误交付。必要时在隔离 Mac VM 观察应用终态。
6. **补足并发布。** 按缺口补题，与已通过题重新比较。最终题包版本需同时通过案例、批次多样性与独立评分器审查。用[最终入库命令](../references/task-quality-gate-run.md#验证最终清单)检查达到用户要求的通过数量再发布。已通过题的题面、原件、初始化或评分器变化后重跑。
