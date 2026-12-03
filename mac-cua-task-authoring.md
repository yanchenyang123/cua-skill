---
name: mac-cua-task-authoring
description: End-to-end Mac CUA occupational task authoring. Inspect real workplace files and templates, design multi-file cases, package tasks, review task and asset diversity, independently test graders, and refill until the requested count passes. Use to create, revise, expand, audit, or publish a Mac CUA benchmark suite.
---

# Mac CUA 职业任务出题

这是出题的统一入口。按用户指定的范围执行。要求出 N 道题时，N 指最终同时通过案例、批次质量和评分器审查的题数。下面七个支撑技能按阶段打开，无需用户逐个调用。只要求审计或改题时，从对应阶段开始。

## 1. 先确定职业范围和真实材料

- 读 [occupations](occupations.md) 和本批涉及职业的具体参考。核对目标镜像可用的应用、职业职责和真实交付。职业边界材料缺失时，补齐证据后再正式出题。

- 在批次范围中记录口吻覆盖计划。按职业、委托人和接收者的关系、工作触发点，选择几种真实说法，说明各适合哪些场景和预期覆盖。配额按批次规模和实际工作调整。写题和发布复核都对照[口吻设计指南](references/mac-cua-task-authoring-prompt-voice.md)。
- 读 [asset-wanter](asset-wanter.md)。优先使用已核验的仓库原件和用户可读的本地原件池，用《职业文件与模板目录》查缺。打开原生文件并记录出处、版式、许可和可读事实。真实原件不可直接用于题包时，保留结构，脱敏或合成补齐，登记改造。审批许可未知的文件用于结构参考。

## 2. 先组案例，再发现题目

- 用户要求有模型区分度或高难时，按[难度设计与实跑校准](references/mac-cua-task-authoring-difficulty-calibration.md)先做代表题。检查真正改变结果的条件、阶段间依赖和现有成果约束，实跑有区分度后再扩批。

- 用 [occupational-case-design](occupational-case-design.md) 建立多文件案例。找出业务触发、经手人、接收者、权威版本、已有工作状态和跨文件关联键。普通题至少三份、L3 至少四份不同的核心原件。逐份移除或替换材料，确认它确实影响判断、交接或必须保留的成果。重复导出或同一内容的拷贝只算一次。
- 用 [task-writer](task-writer.md) 从职业场景和已有原件双向发现候选。为缺少不可替代证据的场景登记待补素材。先试做不同工作方式的代表题并检查可评分性，再扩批。让候选在业务决策、实际动作、交接与终态上有区别。L3 单独复核开放程度、自主规划和跨阶段取舍。

## 3. 生成可运行的题包

先审[工作流交接记录](references/occupational-case-design-workflow-handoff.md)，再确定题面和交付。打包后反查业务判断、已有状态保护和下游依赖是否仍可执行、可验收。先做深一题时，以完成并复核样题为目标。要求实测难度时，按难度校准指南保留最终版本的完整实跑证据。

- 用 [asset-crossapp-tasks](asset-crossapp-tasks.md) 把已成立的工作流打包。题面写自然的工作委托、交付和约束。需要从原件发现的事实留在原件。验证应用能力，保留可复现的起始状态和未改动的原件。
- 先写清每项结果从哪里检验，再写任务声明、输入、初始化和评分器。用 Mac CUA 平台校验确认题包结构。结构通过只是发布所需的一项证据。

## 4. 三道质量门并行审查

1. **案例真实性。** 用案例设计记录核对真实锚点、材料角色、跨文件证据、原生结构和逐文件必要性，输出 `case-context-report.json`。
2. **任务与素材多样性。** 用 [task-quality-gate](task-quality-gate.md) 比较业务目标、完整题面、措辞骨架、工作流、素材家族、格式、文件内结构和内容。相似分数用于找近邻，复审必须说明是否需要合并或重做。
3. **任务与评分器质量。** 用 [task-verifier-review](task-verifier-review.md) 复核真实难度和题面每项要求的证据。运行独立正例、等价正确变体和针对条款的近似错误，记录漏判与误拒。涉及实际应用内状态或原生应用行为时，在隔离 Mac VM 中确认。输出 `verifier-review.json`。

详见[执行与交付清单](references/mac-cua-task-authoring-runner.md)。三类结果各自记录。通过其中一组检查不能替代另外两组。

## 5. 修题、补题、发布

按具体原因重写题面、换工作流、补真实证据或修评分器。题面、输入、初始化或评分器改变后，从对应阶段重新验证。补题时与已通过题比较，直到得到所需数量或遇到具体阻塞。遇到阻塞时报告实际通过数、待补项和依据。所有门槛保持本批口径。

高难批次发布前，按难度校准记录核对拟交付任务的最终版本。代表题用于扩批决策，最终计入高难目标的每道题都要有目标模型实跑证据。结构和离线评分门通过后仍须单独确认这一项。

最终清单只包含拟发布的题目。以最终版本重跑平台校验、三道质量门和 `quality_gate.py --admission`。所有报告须对应同一版本，放行成功再交付。审查探针、标准答案和私有工作记录保留在独立证据目录。
