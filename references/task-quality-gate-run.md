# 批次审计和入库检查

脚本使用 Python 3.11 以上版本。PDF 提取需要 `pdfplumber`，位图结构和颜色特征需要 `Pillow`。邮件、网页、字幕、日历、JSON 和 Python 使用本地解析，不执行脚本。如需语义相似度，提供本地模型目录和 `torch`、`transformers`，或使用预计算向量。TF-IDF 与 embedding 分开呈现；无语义模型时说明缺失并加强逐题近邻审查。PDF 扫描正文、旧版 PPT 和未支持格式需要独立审核。文件结构与终态测试仍走 Mac CUA 的正常入口。

## 生成诊断

下例的格式和上限只用于有相同目标的批次。按真实业务填写资产要求，在候选和最终集之间使用同一批次口径。

```bash
python "$CUA_SKILL_REPO/scripts/audit_task_suite.py" "$SUITE" \
  --model "$LOCAL_EMBEDDING_MODEL" \
  --require-asset-format xlsx --require-asset-format pptx \
  --require-asset-format pdf --require-asset-format svg \
  --max-identical-bundle-tasks 1 --min-profiled-asset-share 0.80 \
  --max-asset-form-similar-share 0.70 --max-asset-content-similar-share 0.55 \
  --output "$REPORT_DIR/diversity.json"
mac-cua tasks validate --task-dir "$SUITE" > "$REPORT_DIR/package-validation.json"
python "$CUA_SKILL_REPO/scripts/quality_gate.py" "$SUITE" \
  --asset-report "$REPORT_DIR/diversity.json" \
  --validation-report "$REPORT_DIR/package-validation.json" \
  --max-workflow-share 0.15 --max-shared-sentence-share 0.25 \
  --target "$TARGET" --output "$REPORT_DIR/diagnostic.json"
```

素材规则不通过时，审计写出报告再以 2 退出，仍可继续诊断。工作流未登记时，诊断按应用和产物格式显示推断家族；需要结合实际委托审查。去路径与数字后的五词片段相似度、共享句段、相同素材包和工作流集中度是不同信号。结果应检查计数、候选和近邻，不只看最高分的一小组。

## 保存复核记录

`reviews.json` 有 `tasks` 和 `batch` 两个对象。使用诊断输出的 `task_revisions[id]` 和 `batch_revision`。记录来源须可定位到文件、页、字段、工作流交接或本批验证日志。不要直接复制题面或用「已检查」占位。

- `tasks[id]` 对每个候选包含 `revision` 和 `status`。候选需要重做、淘汰或补素材时，可用 `note` 写具体原因。状态为 `accept` 时还需要以下字段。
  - `decision` 和 `handoff` 说明专业判断、以及前一环节传给后一环节的事实。
  - `source_evidence` 指向支持该事实的原件。 `evaluator_evidence` 指向独立参考结果、正确和错误交付的测试。
  - `near_neighbor` 写最终清单里另一道相近题的 ID。只有一道题时可以写明无批内近邻。 `distinction` 说明与近邻的业务、动作或终态如何不同。
  - `tone_evidence` 说明表达适合哪个业务情境，以及重复的必要用语为何保留。
  - `flags_resolved` 列出诊断中该题当期标记。解释应反映在上述证据中，列名本身只能标记已复核。
- `batch` 包含 `revision` 和 `status: "pass"`，另用文字记录 `task_diversity`、`workflow_diversity`、`wording_diversity`、`asset_format_diversity`、`asset_form_diversity`、`asset_content_diversity`、`validation_evidence`、`evaluator_evidence`。格式集中、相同素材整包复用或同一工作流大量重复时，须说明整改结果。理由不成立时维持未通过。

## 验证最终清单

先按[案例设计检查](occupational-case-design-case-design.md)和[评分器条款审查](task-verifier-review-probes.md)生成下面要传入的报告。

在剔除或重做候选后，针对最终清单用同一口径重新生成 `diversity.json` 和 `package-validation.json`，并复核批次相似度。旧版本记录不能转用。

```bash
python "$CUA_SKILL_REPO/scripts/quality_gate.py" "$SUITE" \
  --asset-report "$REPORT_DIR/diversity.json" \
  --validation-report "$REPORT_DIR/package-validation.json" \
  --max-workflow-share 0.15 --max-shared-sentence-share 0.25 \
  --target "$TARGET" --reviews "$REPORT_DIR/reviews.json" \
  --case-context-review "$REPORT_DIR/case-context-report.json" \
  --verifier-review "$REPORT_DIR/verifier-review.json" \
  --output "$REPORT_DIR/final-quality-gate.json" --admission
```

`--admission` 要求清单数量和逐题接受数量等于目标，包校验记录与当前文件一致，素材配置门槛通过，并具备本版本的批次审核。相同完整题面的候选不能同时入库。未通过返回 2，并保留诊断；不能以更改清单数字或重用旧审核补足目标数。配置的工作流和文字集中度也参与放行。程序检查证据的填写和版本，业务判断仍由逐题审核负责。
