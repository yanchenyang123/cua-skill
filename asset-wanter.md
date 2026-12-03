---
name: asset-library-construction
description: Build a diverse, reusable asset library for one occupation by discovering, collecting, verifying, and indexing real files, blank templates, and on-demand resource acquisition specifications.
---

# Asset Library Construction

## 1. 目标

根据一个职业的真实工作内容，构建丰富、多样、可复用的职业素材库。

素材库不仅包含已经下载到本地的文件，也包含可以在任务执行时由 Agent 自行搜索和获取的资源线索。

素材库应覆盖该职业常见的工作场景、业务对象、输入材料、参考资料和交付物，支持后续从素材库中发现任务，以及将 High-level Task 实例化为可执行、可验证的 CUA 任务。

**核心原则：构建职业级素材库，而不是为某一道任务临时寻找几个文件。**

不要将素材库局限于 XLSX、DOCX、PPTX 等 Office 文档。应根据职业的真实工作需要，主动发现不同应用、文件格式、内容形态和业务场景中的素材。

## 2. 职责边界

本 Skill 负责：

- 分析职业的实际工作内容和素材需求。
- 建立职业工作场景与素材类型的覆盖地图。
- 搜索和收集真实文件、空白模板、填写样例、参考资料和专业项目素材。
- 为暂时不需要下载的资源建立可执行的获取描述。
- 验证已收集文件的真实性、可用性和质量。
- 对素材去重、分类、归档并维护索引。
- 识别素材库中的覆盖缺口，并提出下一轮搜集方向。

本 Skill 不负责：

- 直接生成 High-level Tasks。
- 为某一道具体任务编写任务题面。
- 为具体任务准备完整初始状态和自动验收脚本。
- 将整个素材库缩小成某一道任务所需的少量文件。

与其他 Skill 的关系：

- `occupations`：分析职业职责并发现真实工作场景。
- `asset-library-construction`：建立职业级素材库。
- [`task-writer`](task-writer.md)：从职业场景与素材库双向发现并分拣任务。
- [`asset-crossapp-tasks`](asset-crossapp-tasks.md)：打包与验收具体任务。

## 3. 输入与职业分析

输入应是一个明确的职业，以及对应的职业 reference。

首先读取该职业的 reference，了解：

- 主要工作职责。
- 常见业务场景。
- 工作中处理的信息和业务对象。
- 常用应用及专业工具。
- 常见输入材料和最终交付物。
- 工作过程中涉及的跨应用信息流转。

不要仅根据职业名称直接搜索文件。先理解这个职业实际处理什么工作，再决定需要什么素材。

### 3.1 建立工作场景地图

将职业工作拆分为若干具有代表性的工作场景。

例如，会计职业可以涉及：

- 日常费用报销与票据整理。
- 银行流水与账目核对。
- 应收账款和应付账款管理。
- 发票登记与采购对账。
- 月度财务汇总。
- 成本与利润分析。
- 财务报告和异常说明。
- 与业务部门、供应商之间的财务沟通。

每个场景都应识别其典型的：

- 业务对象。
- 输入材料。
- 中间工作文件。
- 参考资料。
- 输出文件。
- 涉及的应用和文件格式。

场景地图用于指导素材搜集，不需要在此阶段将每个场景转化为任务。

## 4. 素材类型

根据职业实际需要，从以下类别中选择素材。不要强制每个职业覆盖所有类别。

### 4.1 表格与结构化数据

可能包括：

- XLSX、XLS、CSV、TSV、ODS。
- Numbers 工作簿。
- SQLite 数据库及 SQL dump。
- JSON、XML、YAML。
- 数据字典、字段说明、数据导出文件。

### 4.2 文本、文档与报告

可能包括：

- DOCX、DOC、ODT、RTF。
- TXT、Markdown。
- PDF。
- 合同、报告、说明书、会议纪要、调查记录。
- 业务规范、制度文件和操作手册。

### 4.3 演示与视觉材料

可能包括：

- PPTX、PPT、ODP。
- PDF 演示文稿。
- PNG、JPG、SVG。
- 图表、海报、Logo、品牌规范。
- Photoshop、Illustrator、Figma 等可编辑设计源文件。

### 4.4 音频与视频

可能包括：

- MP3、WAV、M4A、OGG。
- MP4、MOV、WebM。
- SRT、VTT 字幕。
- 原始录音、采访素材、成片、剪辑工程。
- 音效、配乐和其他媒体素材。

### 4.5 3D、CAD 与专业工程文件

可能包括：

- BLEND、OBJ、FBX、STL、GLTF、GLB。
- DXF、DWG。
- CAD 图纸、3D 模型、材质、纹理和工程项目。
- 软件官方示例工程和 starter projects。

### 4.6 软件开发素材

可能包括：

- ZIP、Git repository。
- 源代码、测试文件、配置文件。
- README、API schema、日志。
- 数据库、依赖配置和示例项目。
- 有明确缺陷描述的练习项目和测试工程。

### 4.7 邮件、沟通与日程素材

可能包括：

- EML、MSG、MBOX。
- 邮件附件。
- 公开或合成的聊天记录。
- 会议纪要、会议材料。
- ICS 日历文件、CSV 日程数据。
- 项目计划、排班表、甘特图。

### 4.8 网页、研究与外部资料

可能包括：

- HTML 文件、网页存档。
- 公开报告、论文、研究数据。
- 政府开放数据。
- 在线知识库、产品文档。
- 可在任务执行时访问的网页资源。

### 4.9 职业特定材料

根据职业进一步发现，例如：

- 会计：银行流水、发票、采购订单、报销单、对账单。
- 行政助理：会议邀请、差旅单据、通讯录样例、活动方案。
- 剪辑师：视频素材、音频素材、字幕、剪辑工程。
- 平面设计师：品牌规范、Logo、海报源文件、图片素材。
- 3D 设计师：模型、贴图、场景文件、CAD 图纸。
- 程序员：代码仓库、测试套件、日志、配置和 API 文档。
- 调研人员：问卷、访谈记录、原始数据、研究报告。

不要因为某种文件格式容易搜索，就让它在素材库中占据不合理的比例。

## 5. 素材获取方式

素材库中的资源可以通过两种方式获得。

### 5.1 已收集资源（collected）

资源已经被实际获取到本地，并完成基本验证。

包括：

- 真实公开文件。
- 已填写的样例文件。
- 空白模板。
- 官方示例项目。
- 公开数据集。
- 已经合法获取的媒体和专业工程文件。

每个资源必须有实际文件路径，并记录来源和验证结果。

### 5.2 延迟获取资源（discoverable）

资源暂时不需要下载，但已经有足够明确的信息，能够让 Agent 在任务执行时自行定位和获取。

这类资源尤其适用于：

- 文件较大，不适合提前下载。
- 需要根据具体任务选择数据范围或版本。
- 需要访问在线应用或资源平台。
- 资源会定期更新。
- 任务本身就要求 Agent 搜索、筛选和获取外部材料。
- 某些资源只有在具体业务目标明确后才能确定最合适的版本。

每条延迟获取资源必须提供至少一种有效获取线索：

**A. 任务目标**

描述需要找到什么，以及资源应满足什么条件。

例如：

> Find a publicly available retail sales dataset suitable for analyzing regional revenue, product performance, and monthly trends. The dataset should contain transaction dates, product categories, regions, and sales amounts.

**B. 指定网址或入口**

提供资源所在的网站、数据门户、官方文档或资源平台。

例如：

> Search the U.S. Census Bureau's public data portal for regional demographic datasets.

**C. 指定资源名称**

提供可以直接搜索的资源名称、项目名称或数据集名称。

例如：

> Blender official demo files — Classroom scene.

**D. 搜索关键词与筛选条件**

提供搜索关键词、目标来源、文件格式和内容要求。

例如：

> Search for public bank statement sample files in CSV or PDF format. Prefer official financial software sample data or educational practice datasets. Avoid files containing real personal account information.

可以组合使用以上信息。不要只写模糊的“搜索一些 Excel 文件”或“找一个设计素材”。

### 5.3 延迟获取描述的要求

每个 `discoverable` 条目都应说明：

- 要获取的资源是什么。
- 为什么这种资源对该职业有价值。
- 从哪里获取，或如何搜索。
- 预期的文件格式或内容结构。
- 需要满足的筛选条件。
- 需要注意的授权、隐私和访问限制。
- 获取后需要进行哪些验证。

延迟获取条目不是已经收集到的素材，不得伪装成本地文件。

当 Agent 在后续任务中获取该资源时，应：

1. 根据任务目标重新确认资源是否合适。
2. 使用指定网址、资源名称或搜索线索定位资源。
3. 检查来源和使用许可。
4. 实际下载或以任务允许的方式访问资源。
5. 验证内容和文件格式。
6. 如果适合长期复用，将其加入职业素材库并更新索引。
7. 如果仅适用于当前任务，则保留在任务工作目录，不必强行纳入长期素材库。

## 6. 多样性规划

素材库的多样性不是文件扩展名的多样性，而是职业工作内容的多样性。

开始搜集前，建立覆盖矩阵：

| 维度 | 需要考虑的内容 |
|---|---|
| 工作场景 | 是否覆盖不同类型的日常工作 |
| 业务对象 | 是否涉及不同业务实体和数据对象 |
| 素材类型 | 原始数据、模板、样例、参考资料、项目文件等 |
| 文件格式 | 是否符合实际应用中的格式分布 |
| 内容结构 | 单页、多页、多 Sheet、多轨道、多层级工程等 |
| 复杂度 | 简单、常规、复杂的真实工作材料 |
| 数据模态 | 表格、文本、图像、音视频、代码、3D 等 |
| 来源 | 不同机构、平台、软件厂商和公开数据源 |
| 获取方式 | 本地已收集、在线可访问、延迟获取 |
| 业务关联 | 是否存在自然的上下游文件关系 |

为每个工作场景标记：

- `covered`：已有足够合适的素材。
- `partial`：有素材，但类型、内容或复杂度不足。
- `missing`：缺少能够支撑该场景的素材。

优先按同一业务事件补成可互相核对的原件组合。用业务编号、主体和时间关联订单、收货记录、发票、付款等材料。线索池保留待核验入口，覆盖度以已经能支撑的工作场景计量。

### 6.1 防止重复搜集

以下情况不能视为有效的素材多样性：

- 同一个模板仅修改文件名。
- 同一份工作簿仅修改数字。
- 同一个示例项目仅替换图片或 Logo。
- 同一种结构的文件从不同网站重复下载。
- 为满足数量目标而收集大量相似模板。

相同模板的不同版本，除非用途或结构存在实质差异，否则应归为同一个素材家族。

### 6.2 建立自然的业务关联

按[真实素材案例设计](occupational-case-design.md)找出材料缺口。先记录真实锚点、结构和使用边界，再补齐有独立作用的材料。

如果真实工作中存在上下游关系，可以收集相关素材。

例如，会计工作中可能同时存在：

- 供应商发票。
- 采购订单。
- 收货记录。
- 银行付款记录。
- 费用登记表。
- 对账结果。

这些文件之间可以存在真实的业务关系，但不要求每个素材都与其他素材组成完整任务。

素材库应同时包含：

- 可以独立使用的素材。
- 可以组合使用的素材。
- 具有上下游关系的素材集合。

## 7. 搜索与收集策略

### 7.1 从工作场景出发搜索

每次搜索前，明确：

- 对应的职业工作场景。
- 当前缺少哪类素材。
- 希望获取什么内容。
- 预期的文件类型和复杂度。
- 该素材是否能够被多个工作场景复用。

不要只使用 `Excel template`、`Word template` 这类宽泛关键词。

### 7.2 优先搜索可信来源

优先考虑：

1. 政府和公共机构开放数据平台。
2. 软件厂商的官方 sample files、demo projects 和 starter files。
3. 大学、研究机构和教育资源平台。
4. 可信组织发布的公开数据和业务样例。
5. 开源项目和公共数据集。
6. 具有明确授权信息的专业资源平台。

### 7.3 搜索关键词

结合职业、业务场景和素材类型，尝试不同搜索方向：

- `sample file`
- `example project`
- `blank template`
- `filled example`
- `starter project`
- `open dataset`
- `public records`
- `practice files`
- `demo assets`
- `source files`
- `official sample data`
- `downloadable project`
- `example documents`

对于专业软件，优先搜索官方示例工程和可编辑源文件，而不只是导出的 PDF 或截图。

### 7.4 分批搜集

按照覆盖矩阵分批进行：

1. 优先补充完全缺失的重要工作场景。
2. 再补充素材类型和文件结构上的明显缺口。
3. 最后补充复杂度、来源和业务关联上的不足。

每一批搜集后更新覆盖矩阵，避免重复搜索已经覆盖充分的类别。

不要为了追求素材数量而无差别下载文件。

## 8. 文件下载与验证

对于 `collected` 资源，必须实际下载并检查，不能只记录文件名或网页链接。

至少检查：

### 8.1 文件有效性

- 文件真实存在。
- 文件大小合理，不是 0 字节。
- 不是 HTML 错误页面或下载失败提示。
- 扩展名与实际文件格式一致。
- 文件能够被目标应用或适当解析工具识别。

### 8.2 内容有效性

- 文件中包含实际内容，而不是只有空壳。
- 内容与声明的职业场景相关。
- 结构和复杂度符合预期。
- 能够支持合理的编辑、分析、整理或交付工作。
- 具有可供后续验证的字段、对象、状态或内容。

### 8.3 安全与隐私

- 检查是否包含个人身份信息、账号、真实联系方式和敏感商业信息。
- 不要将真实个人数据直接放入素材库。
- 对宏、脚本、可执行文件和压缩包保持谨慎。
- 不执行来源不可信的代码。
- 对无法确认安全性的文件标记风险，不直接用于任务环境。

### 8.4 授权与来源

- 记录原始来源网址。
- 记录发布机构或作者。
- 记录许可证和使用条款。
- 无法确认许可时标记为 `unknown`。
- 不绕过登录、付费墙或访问控制。
- 不得声称未确认授权的资源可以自由使用。

### 8.5 结构检查

根据文件类型检查适当的内部结构：

- 工作簿：Sheet 数量、行列规模、字段和公式。
- 文档：页数、章节、表格和实际内容。
- PDF：页数、可提取文本和扫描页面情况。
- 演示文稿：幻灯片数量、图片、文本和版式。
- 音视频：时长、编码、轨道和分辨率。
- 设计文件：图层、组件、对象和资源引用。
- 3D 工程：对象、材质、场景和外部依赖。
- 代码项目：目录结构、依赖、测试和运行说明。
- 邮件与日历：消息数量、字段、附件和时间信息。

不能只根据文件名或下载页面判断素材质量。

## 9. 去重与素材质量

对素材进行两级去重：

1. 文件级去重：使用 SHA-256 等方式检查完全重复文件。
2. 内容级去重：比较文件内容、字段结构、项目结构和业务用途，发现不同文件名下的近似副本。

对于不同来源的同类素材，判断它们是否具有实质差异。

素材质量至少考虑：

- 真实性：来源可信，内容与描述一致。
- 可用性：文件可打开、可读取或可访问。
- 相关性：对应真实职业工作。
- 多样性：不是已有素材的简单复制。
- 可编辑性：明确区分源文件、导出文件和截图。
- 可复用性：适合后续任务使用。
- 可验证性：具有可以检查的内容或状态。

不要因为文件数量不足而降低质量标准。

## 10. 素材库组织

先检查仓库现有目录结构，优先沿用既有约定，不要擅自重命名或搬动历史素材。

如果项目采用以下结构：

- `task_synthesis/assets/`：存放实际素材原件。
- `task_synthesis/asset-library/`：存放职业素材索引、覆盖矩阵和获取描述。
- `task_synthesis/outputs/`：存放具体任务实例化产生的工作副本。

必须遵守：

- 素材原件保持只读。
- 任务实例化时复制素材，不直接修改原件。
- `outputs/` 中的任务副本不能自动回写为素材库原件。
- 同一份原件可以被多个职业场景引用，不需要重复拷贝。
- 延迟获取资源可以先只登记在索引中，不需要创建虚假的本地文件。

建议按职业和内容域组织实际文件，索引负责建立跨场景引用。

## 11. 素材索引格式

每个资源使用独立条目。

建议字段：

```yaml
asset_id: accounting_bank_statement_001

occupation: accountant
scenario:
  - bank_reconciliation
  - expense_review

asset_type: real_existing
acquisition_status: collected

file:
  path: task_synthesis/assets/accounting/bank_statement.csv
  format: CSV
  application:
    - Microsoft Excel
    - Numbers

description: >
  Sample bank transaction records for reconciliation practice.

source:
  url: https://example.org/sample-data
  organization: Example Organization
  license: unknown
  download_date: 2026-11-27

content_summary: >
  Transaction records containing dates, descriptions,
  debit amounts, credit amounts, and balances.

structure:
  rows: 120
  columns: 6
  fields:
    - date
    - description
    - debit
    - credit
    - balance
    - reference

editability: editable
privacy_review: passed
verification_status: verified

sha256: "<actual_sha256>"

related_assets: []
reuse_notes: >
  Can support bank reconciliation, transaction classification,
  and expense review tasks.
```

对于延迟获取资源，使用以下结构：

```yaml
asset_id: video_editing_interview_001

occupation: video_editor
scenario:
  - interview_editing
  - subtitle_creation

asset_type: real_existing
acquisition_status: discoverable

acquisition:
  method: search
  objective: >
    Find a publicly accessible interview video suitable
    for editing and subtitle creation.
  urls:
    - https://example.org/media-library
  resource_names: []
  search_queries:
    - public interview video sample footage
    - downloadable interview editing practice footage
  expected_formats:
    - MP4
    - MOV
  selection_criteria:
    - Contains spoken dialogue.
    - Has sufficient duration for editing.
    - Has clear audio.
    - Has a legitimate download or usage license.
  constraints:
    - Do not use copyrighted material without permission.
    - Do not download files containing private personal information.

verification_requirements:
  - Confirm source and license.
  - Confirm video can be accessed or downloaded.
  - Check duration, resolution, and audio.
  - Confirm suitability for editing.

reuse_notes: >
  Acquire during task execution when an interview-editing task
  requires source footage.
```

注意：

- `asset_type` 表示资源的内容类型。
- `acquisition_status` 表示资源的获取状态。
- `collected` 必须有真实本地路径和验证结果。
- `discoverable` 必须有可执行的获取描述。
- `discoverable` 不得填写虚构的本地路径、SHA-256 或验证结果。
- `source_url` 和获取入口应尽可能具体；如果只有搜索线索，应明确记录搜索方式。

### 11.1 素材类型枚举

`asset_type` 使用以下分类：

- `real_existing`：真实现成文件。
- `blank_template`：空白模板。
- `filled_example`：已填写的样例。
- `reference_material`：规范、指南、手册和参考资料。
- `synthetic_fixture`：自行生成或改造的合成素材。

合成素材必须明确标记，记录生成依据和生成方式，不能伪装成真实来源。

## 12. 覆盖率审核与停止条件

不要使用“搜集了多少个文件”作为唯一完成标准。

完成一轮素材搜集后，检查：

1. 主要职业工作场景是否都有对应素材。
2. 是否过度集中在少数 Office 格式。
3. 是否包含不同类型的真实输入材料和交付物。
4. 是否包含必要的空白模板、填写样例和参考资料。
5. 是否存在有价值的延迟获取资源。
6. 是否有足够的内容结构和复杂度差异。
7. 是否存在大量重复或近似素材。
8. 是否存在明显缺失的专业文件类型。
9. 已收集资源是否通过验证。
10. 延迟获取资源是否提供了足够明确的获取线索。

以下情况可以结束当前一轮搜集：

- 重要工作场景已有足够的素材支撑。
- 剩余缺口已有明确的延迟获取描述。
- 新增搜索结果大多与已有素材重复。
- 新素材的业务价值不足以抵消搜集和维护成本。

不要为了满足某个固定文件数量而填充低质量素材。

最终应保留未覆盖的场景和下一轮建议，而不是掩盖缺口。

## 13. 最终输出

每次完成一个职业的素材库建设后，输出：

### A. 职业工作场景覆盖矩阵

列出工作场景、素材需求、现有覆盖情况和缺失内容。

### B. 已收集素材清单

列出实际下载、检查并归档的资源，包含路径、文件类型、来源和验证状态。

### C. 延迟获取资源清单

列出尚未下载但可以在任务执行时获取的资源，提供任务目标、网址、名称或搜索关键词，以及获取条件。

### D. 多样性分析

说明素材库是否存在以下问题：

- 过度集中于某种文件格式。
- 过度集中于某一种工作场景。
- 缺少专业应用的源文件。
- 缺少原始业务输入材料。
- 缺少已填写样例或空白模板。
- 缺少可以关联使用的上下游材料。

### E. 缺口与下一步建议

列出尚未覆盖的重要场景、需要补充的素材类型，以及适合延迟获取的资源。

### F. 索引与文件检查结果

确认：

- 所有 `collected` 条目均有实际文件。
- 所有 `discoverable` 条目均有明确获取描述。
- 没有虚构的文件路径、下载记录和验证结果。
- 原始素材与任务工作副本没有混淆。
- 索引与实际目录结构一致。

## 14. 执行检查清单

- [ ] 已读取对应职业 reference。
- [ ] 已梳理职业工作场景，而不是直接围绕单一任务搜索。
- [ ] 已建立场景与素材类型覆盖矩阵。
- [ ] 已考虑多种文件格式、内容形态和专业应用。
- [ ] 已区分真实文件、空白模板、填写样例、参考资料和合成素材。
- [ ] 已同时考虑预先收集与任务执行时延迟获取两种方式。
- [ ] 已为延迟获取资源提供任务目标、网址、资源名称或搜索线索。
- [ ] 已实际检查所有已收集文件。
- [ ] 已进行文件级和内容级去重。
- [ ] 已记录来源、许可、隐私和验证状态。
- [ ] 已更新职业级素材索引。
- [ ] 已检查素材库的场景覆盖和内容多样性。
- [ ] 已记录尚未覆盖的缺口。
- [ ] 未将某一道任务的临时素材需求误当成整个职业的素材库建设目标。

**最终目标：建立一个既包含可直接使用的本地素材，也包含可在任务执行时自主发现和获取的资源线索的职业级素材库。**