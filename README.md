# Mac CUA 职业任务出题技能

这套技能用于从真实职业文件和模板中设计可执行、可评分的 Mac CUA 任务，覆盖素材准备、案例设计、跨应用打包和发布前复核。

首次使用从 [主技能](mac-cua-task-authoring.md) 开始，按 [出题流程](task_synthesis/pipeline.md) 选择配套技能。[技能与验证索引](task_synthesis/README-authoring.md) 说明各阶段需要的检查和产物。

## 技能文件

- [mac-cua-task-authoring.md](mac-cua-task-authoring.md) 用于编排完整的职业任务出题流程。
- [occupations.md](occupations.md) 用于确定职业职责、常用应用、题面口吻和难度。
- [asset-wanter.md](asset-wanter.md) 用于发现、核验和登记职业素材及模板。
- [occupational-case-design.md](occupational-case-design.md) 用于把多份原件组织成有独立证据和交接关系的案例。
- [task-writer.md](task-writer.md) 用于发现、筛选和撰写候选任务。
- [asset-crossapp-tasks.md](asset-crossapp-tasks.md) 用于打包跨应用任务并明确可验收的产物。
- [task-quality-gate.md](task-quality-gate.md) 用于审查批次多样性和最终入库条件。
- [task-verifier-review.md](task-verifier-review.md) 用于独立复核评分覆盖、误判与实测难度。

## 使用方式

1. 在 GitHub 直接打开所需的 Markdown 文件，或克隆仓库后，在会话中引用该文件，让助手按文档执行。从主技能开始时，同时提供目标职业、题量、可用素材和运行环境。
2. 跟随技能内的链接查看 [参考资料](references/)。如果需要执行 [校验脚本](scripts/)，将 `CUA_SKILL_REPO` 设为本仓库的绝对路径。在仓库根目录可运行 `export CUA_SKILL_REPO="$PWD"`。
3. 平台校验和题包实跑需要另行准备 Mac CUA 项目及相应运行环境。

这些平铺文件可作为会话中的技能文档直接引用。依赖 `技能名/SKILL.md` 自动发现的客户端，需要按客户端要求另行安装，并保留配套资源的可访问路径。
