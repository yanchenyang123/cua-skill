# 执行与交付清单

## 确定本批口径

- 保存用户要求和目标数量，以及职业、场景、应用、难度和交付范围。记录格式和工作流覆盖、允许复用的边界。批次门槛要随实际范围设定。
- 分开保存候选套件、最终套件和私有证据。每个候选保留来源与处理决定。需要补素材、重做时保留缺口和下一轮选择依据。
- 素材准备阶段从[仓库与本地素材说明](occupational-case-design-local-source-examples.md)查找原件。目录和历史批次只作为取材或诊断参考。

## 生成最终证据

- 按[案例清单](occupational-case-design-case-design.md)填写 `case-design.json`，用 `check_case_context.py --strict` 生成案例报告。
- 用 Mac CUA 文件任务规范准备题包。运行 `mac-cua tasks validate --task-dir "$SUITE"`，保留 `package-validation.json`。
- 按[独立探针说明](task-verifier-review-probes.md)运行 `audit_evaluators.py`，结合条款复核记录用 `check_contract_review.py` 生成评分器报告。若需要应用回放，把观察证据和适用范围记入条款复核。
- 按[批次审计和放行命令](task-quality-gate-run.md)生成多样性报告和逐题复核记录。最终用同一批次口径运行 `quality_gate.py --admission`，并提供同版本案例和评分器报告。基础结构校验、文件探针和实际应用回放的验证范围分别记录。

交付时提供通过的套件、验证结论和适用范围。若未达目标，说明保留了多少题、具体卡在哪些材料或验证证据。原件与验收测试答案分别存放。
