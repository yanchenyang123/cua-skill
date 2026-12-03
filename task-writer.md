---
name: task-writer
description: >-
  Turn occupation high-level tasks into concrete Mac-CUA work: repair the
  paths to this repo, then split each high-level item into filtered,
  instantiated, or blocked on assets. Use when concretizing
  task_synthesis/occupation-highlevel-tasks, binding task_synthesis/assets or
  assets/, or deciding a workflow row is gradeable.
---

# Task Writer：从职业工作场景到可执行的 Mac-CUA 任务

## 核心目标

按批次口吻计划，从案例的委托关系和触发点组织题面。可从异常、待决问题、已有进度或待改对象切入，相应调整信息顺序。保持交付物、必须遵守的约束与可验收结果清楚，留给执行者判断的事实仍放在素材里。

将职业级 High-level Tasks 和现有素材转化为多样、真实、可执行、可自动评分的 Mac-CUA 任务。

不要把工作理解为：针对每条 High-level Task 找到最少量文件，然后拼成一道题。

正确目标是：

1. 理解这个职业有哪些真实工作场景。
2. 构建足够丰富的职业级素材库。
3. 从素材库中发现多个不同的业务任务。
4. 将有充分依据的任务实例化为可执行、可评分的 suite。

素材库建设和任务实例化是两个不同的阶段。不能因为某一道题暂时缺少素材，就停止对整个职业的素材建设。

---

# Phase 1：职业级素材盘点与扩充

## 1.1 不要以单条任务作为素材搜集边界

首先阅读职业 reference，理解该职业的：

- 日常职责和真实工作范围
- 常见业务流程
- 使用的应用及其边界
- 经常接收的输入材料
- 需要交付的文件和结果
- 与其他人员、部门或外部对象的工作交接

然后从职业整体出发，建立工作场景地图。

例如，会计不应该只围绕一张 Financial Sample.xlsx 搜集素材，而应该考虑：

- 月度费用核算
- 供应商对账
- 发票与付款核对
- 员工报销审核
- 应收账款跟进
- 预算执行分析
- 月度经营报告
- 年度财务归档

这些是不同的业务场景，不是同一道任务的不同步骤。

## 1.2 建立素材需求地图

对每个工作场景，分析真实工作中通常会出现的素材。

素材类型不限于表格，还可以包括：

- 原始业务数据
- 合同、发票、报价单、PDF
- 邮件及邮件附件
- 会议记录和工作笔记
- 项目文件及设计素材
- 日历事件和待办事项
- 图片、音频、视频
- 代码仓库及测试文件
- 应用中的既有状态

不要只寻找当前 High-level Task 明确提到的文件。

应该主动思考：真实从业者接手这类工作时，电脑上还可能存在什么材料？这些材料能否支撑其他有价值的工作？

## 1.3 素材来源

对每种有价值的素材，选择以下一种方式：

- **Reuse**：复用当前素材库中的文件。
- **Acquire**：从公开、合法、可信的来源获取真实材料。
- **Generate**：生成符合真实业务逻辑的合成材料。
- **Adapt**：基于已有素材派生出新材料。
- **Skip**：素材补充成本过高、价值有限或没有必要。

优先复用现有素材，但不得把当前素材目录视为唯一允许的来源。

公开资料需要记录来源、获取时间和授权信息。合成材料必须标记为 Synthetic，不得伪装成真实企业记录。派生材料必须记录原始来源和转换方式。

禁止使用未经授权的私人资料、真实个人敏感信息、账号凭证、密码和 API Token。

## 1.4 素材必须有业务真实性

不要为了增加文件数量而生成一堆互不相关的文件。

生成素材时，优先设计统一的业务背景和数据模型，再生成对应文件。

例如，为一个模拟公司建立统一的业务实体：

- 员工
- 部门
- 供应商
- 客户
- 项目
- 订单
- 发票
- 付款记录
- 预算
- 会议和邮件

这些实体在不同文件中应保持一致。

同一供应商不能在不同文件中随意改变名称；发票金额、付款金额和未付款余额必须能相互核对；邮件中提到的项目应当能在相关项目文件中找到。

可以使用多个独立业务场景，也可以在合理的情况下让它们共享同一个公司、项目或业务实体。

不要为了制造关联而强行把所有素材连接成一个庞大的故事。

## 1.5 素材扩充的停止条件

不要追求文件数量最大化。

判断是否继续补充，主要看：

- 是否能支持新的工作场景？
- 是否能支持不同的任务目标？
- 是否能形成真实的跨应用信息交接？
- 是否能提供任务所需的原始事实？
- 是否能独立验证最终结果？

如果某份素材只能让现有任务多出一个无意义的操作步骤，不需要生成。

如果一个工作场景有价值，但所需原件暂时无法获取或生成，应记录缺口，而不是伪造一份看起来像真实材料的文件。

## 1.6 素材库记录

素材原件放在素材目录中，索引放在：

`task_synthesis/asset-library/`

索引至少记录：

- 文件路径
- 来源类型：existing / public / synthetic / derived
- 所属职业和业务场景
- 文件本身包含的业务事实
- 涉及的应用
- 可以支持的工作流程
- 来源及授权信息
- 与其他素材的关联

不要将素材库索引当作素材原件，也不要将已经生成的任务副本回写为原始素材。

建议新增：

`task_synthesis/asset-library/coverage.yaml`

记录各职业、各业务场景的素材覆盖情况，区分已有素材、已补充素材和仍然缺失的素材。

---

# Phase 2：任务发现

## 2.1 同时采用两种任务发现方式

### Top-down：从 High-level Task 出发

读取：

`task_synthesis/occupation-highlevel-tasks/`

根据职业和工作边界，逐条分析 High-level Task：

- 是否符合真实工作职责？
- 是否存在合理的跨应用流程？
- 需要哪些原始文件和应用状态？
- 当前素材是否已经支持？
- 缺失素材是否值得补充？

先验证至少一条评分证据可以从目标应用终态或产物读取，再投入完整出题。任务有价值且素材能够补齐时，可以进入实例化。

### Bottom-up：从素材库出发

不能只处理已有的 High-level Tasks。

主动检查素材库中不同文件之间的业务关系，寻找尚未被 High-level Tasks 覆盖的工作场景。

重点寻找：

- 一个文件中的事实需要被另一个应用使用的场景
- 多份文件需要核对、汇总或交叉验证的场景
- 邮件、表格、项目资料之间存在自然交接的场景
- 现有记录中存在待处理事项、未完成状态或不一致信息的场景
- 某个工作成果需要在另一个应用中形成正式交付物的场景

如果发现新的真实工作场景，可以生成新的 High-level Task。

新任务必须符合职业职责和应用范围，不能为了消耗现有素材而凭空创造工作。

## 2.2 一个素材库应当支持多个不同任务

同一批素材可以支持多道题。

例如，包含合同、发票、供应商邮件、付款记录和费用明细的素材库，可以支持：

- 供应商账款核对
- 未付款发票整理
- 合同金额与实际付款差异检查
- 月度费用分析
- 供应商确认邮件草稿

这些任务可以共享输入文件，但必须具有不同且合理的业务目标。

不能因为它们使用相同的 App 或相同的某个文件，就认为它们是重复任务。

## 2.3 任务重复判断

判断任务是否重复，应比较：

1. 业务目标是否相同？
2. 需要处理的原始事实是否相同？
3. 跨应用的信息交接是否相同？
4. 最终交付物和终态是否相同？
5. 评分所检查的业务结果是否相同？

如果仅仅替换文件名、字段名、金额或文件夹路径，而工作逻辑没有实质变化，应当去重。

如果应用组合相同，但业务目标、信息交接或最终交付物不同，不应自动过滤。

---

# Phase 3：任务分拣与实例化

一条候选任务只能进入以下一个结果：

- `filtered.yaml`
- `instantiated.yaml`
- `needs-assets.yaml`

## 3.1 Filtered

以下情况可以过滤：

- 不符合职业职责或应用范围。
- 涉及能力表之外的应用，且无法通过允许的应用完成。
- 任务要求执行无法验证的操作。
- 要求发送邮件等不允许的外部动作。
- 只有单个应用，且本任务集明确要求跨应用工作流。
- 与已有任务在业务目标和验收结果上实质重复。
- 任务本身没有真实工作价值。

不要仅仅因为素材暂时缺失就过滤。

## 3.2 Needs-assets

工作场景真实成立，但缺少必要原件时，进入 `needs-assets.yaml`。

每条记录必须写清楚：

- 缺少什么文件或应用状态？
- 该文件应该是什么类型？
- 文件中必须已经存在什么业务事实？
- 哪个应用需要读取它？
- 为什么当前素材库无法支撑？
- 能否通过公开资料、合成数据或派生素材补齐？
- 补充成本和预期任务价值如何？

优先补充那些能够支持多个任务或新的业务场景的素材。

不要只为一条低价值任务生成大量一次性文件。先用一组关联素材试产几道业务目标不同的题，验证后再扩大批量。

补充素材后，必须重新进行任务发现和实例化检查。

## 3.3 Instantiated

以[工作流交接记录](references/occupational-case-design-workflow-handoff.md)核对题面和素材。读最终题面，标出执行者仍须自行完成的判断。若题面已指定所有处理对象或路径，或下游只剩抄录和导出，退回案例设计，或按剩余工作重新评级。沿用既定的口吻计划。

只有在原始素材、业务事实和应用环境足以支撑任务时，才进入 `instantiated.yaml`。

每条记录至少包含：

- task id
- 职业和业务场景
- 任务目标
- 客户机路径
- 使用的素材
- 涉及的应用
- 跨应用信息交接
- 预期终态
- 验收依据
- 负向约束
- 题面中不能提前泄露的事实

然后根据现有 suite 样例和 `asset-crossapp-tasks` Skill 编写任务包。

不要一次性批量生成大量未经检查的任务。

---

# Phase 4：任务质量检查

先通过[真实素材案例检查](occupational-case-design.md)，再做[批次多样性](task-quality-gate.md)和[题目与评分器审查](task-verifier-review.md)。普通题至少三份参与判断的不同核心原件，L3 至少四份。

每批候选必须经过[出题后验证](task-quality-gate.md)。分别审查题面、实际工作流和素材。记录筛选、重做和待补素材的候选，持续补题直到达到所需的通过数量。

## 4.1 业务真实性

任务应该像真实从业者接到的一项工作，而不是应用功能演示。

检查：

- 是否存在清晰的业务目的？
- 所需输入是否来自真实素材？
- 是否存在自然的信息交接？
- 最终产物是否对下一步工作有价值？
- 是否符合职业的职责边界？

## 4.2 跨应用必要性

跨应用必须是业务上的必要，而不是人为增加 App 数量。

前一个应用中的信息或产物应成为后一个应用的输入或依据。

不能只是分别打开两个应用，执行两个没有关系的操作。

## 4.3 素材充分性

任务所依赖的事实必须存在于真实文件、应用状态或可访问的公开材料中。

不能依赖题面没有提供、素材也没有包含的信息。

不能用一份字段说明表代替真实业务原件。

## 4.4 自动评分

保留原有 `asset-crossapp-tasks` Skill 中的验收规范。

评分应当：

- 基于真实文件或应用终态
- 能从未修改的原始素材重算
- 检查关键业务结果
- 检查必要的负向约束
- 尽可能采用独立于 Agent 执行路径的验证方式
- 使用标准库
- 返回 `{"status":"graded","score":0|1,"details":...}`

`initial_setup.py` 不得预先完成任务。验证正确产物通过，并用只改变关键事实的近似产物检验误判。L3 允许不同方案，只固定必要的事实、约束和交付结构。

原始素材必须保持不变。

不要为了让任务可评分而人为制造无法代表真实业务的字段。

## 4.5 覆盖度检查

完成一批任务后，必须检查整个职业的任务分布，而不只是逐题检查。

检查：

- 是否覆盖了多个不同的真实业务场景？
- 是否过度集中在某一类文件或某一种工作？
- 是否反复使用同一种 App 组合和信息交接？
- 是否有足够的不同业务目标？
- 是否存在素材丰富但尚未被利用的工作场景？
- 是否有价值较高但仍缺少原件的场景？

如果任务明显集中在少数素材和少数场景，应优先扩充素材库并重新发现任务，而不是继续生成同质化题目。

不要设置机械的文件数量指标。素材丰富度和任务多样性应当从业务场景覆盖、信息交接和任务目标的差异来衡量。

---


# 输出目录

保留原有任务目录：

`task_synthesis/task-concretization/`

其中：

- `filtered.yaml`
- `instantiated.yaml`
- `needs-assets.yaml`

新增素材库覆盖报告：

`task_synthesis/asset-library/coverage.yaml`

建议增加职业级工作场景和任务覆盖报告：

`task_synthesis/task-concretization/coverage.yaml`

最终只有通过审核的任务才进入：

`task_synthesis/outputs/<suite>/`

`suite.json` 只收录通过质量检查的 `tasks/<id>/task.json`。

---

# 最终执行原则

1. 先理解职业，再检查素材，不要一开始就围绕某一道题寻找一两个文件。
2. 主动发现和补充有价值的素材，不能只等待任务明确提出素材需求。
3. 允许一个素材库支持多个不同的工作场景和任务。
4. 同时从 High-level Tasks 和素材库中发现任务。
5. 不为了增加文件数量或任务数量制造虚假的业务关联。
6. 不为了方便评分把真实工作简化成读取字段表、复制答案或填写固定模板。
7. 不因应用组合相同就过度去重。
8. 任何任务都必须有真实输入、明确交付物和可独立验证的业务结果。
9. 原始素材只读，所有派生素材和任务副本必须有清楚的来源记录。
10. 素材库建设、任务发现和任务实例化需要循环迭代，而不是一次性单向执行。

### Natural Task Instruction Writing

Write task instructions as natural workplace requests, not as templated state-transition descriptions.

- Do not use **"When you are done"**, **"When finished"**, **"After completing the task"**, or similar phrases to introduce expected outcomes.
- State the requested deliverables and final conditions directly.
- Prefer a natural opening that establishes the business context, followed by the actual work request.
- Vary sentence structure according to the task. Do not force every instruction into the same opening, transition, or closing pattern.
- Avoid narrating the task as a sequence of internal state changes. Describe what the user needs accomplished and what the resulting deliverables should contain.
- Keep constraints such as preserving source files, retaining unclassified records, and reconciling totals explicit, but integrate them naturally into the instruction.

**Bad:**

"The sales detail workbook is at `~/Desktop/Products/Financial Sample.xlsx`. When you are done, `~/Desktop/Products/product-summary.xlsx` has one formula-driven total of that sales amount for each product value that appears..."

**Better:**

"Using the sales data in `~/Desktop/Products/Financial Sample.xlsx`, create `~/Desktop/Products/product-summary.xlsx` with a formula-driven sales total for each distinct product value. List rows with a blank product as unclassified rather than dropping them. Preserve the original workbook and do not regroup products beyond the values in its product field."

**Bad:**

"The detail workbook is at `~/Desktop/Margin/Financial Sample.xlsx`... When you are done, ..."

**Better:**

"Use the revenue, cost, and profit data in `~/Desktop/Margin/Financial Sample.xlsx` to build a formula-driven profit bridge comparing the earlier and later periods, at a level of detail shared by all three measures. Present the bridge components in `~/Desktop/Margin/Margin.pptx` and document any unexplained portion of the profit change in `~/Desktop/Margin/margin-note.txt`. Preserve the original workbook. Do not assign unexplained amounts to components that do not reconcile to the profit change, and do not present the bridge as a decision analysis."