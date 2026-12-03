# 案例设计清单

## 先诊断，再决定去留

旧流程的问题发生在批次指标和逐题证据之间。可以造出若干扩展名、不同哈希和不同措辞，仍然让每道题只读一个结论，再改一个字段。案例证据审查要在写题之前做第一遍，在最终包上做第二遍。

审查时看四件事：

- **有无真实锚点。** 记录具体原件或空白模板的本地位置、结构和可用边界。链接目录用于定位，未打开内容时不能填写已验收。合成素材应保留适用的职业结构并登记改造。只提供网页标题或把相同值换一个文件扩展名不算真实锚点。
- **材料在工作里做什么。** 常见角色包括触发邮件、权威政策、已有工程、原始记录、独立核对记录、版本变更、审批、下游发布规范。不要为形式上的多文件重复制作同一个事实。
- **如何证明不是照填。** 检查数据和对象关系、上下游事实来源、合理冲突、部分完成的工作状态和不受影响的区域。写出可以区分合理结果和似是而非结果的反例。
- **是否能批量复用。** 创建的是案例家族，家族可以共享组织、时间窗和一些材料。一个场景里多道题必须有不同决策和下游结果。保持各案例取材的差异，并标出整套输入的复用。

## 清单格式

在题包以外维护 `case-design.json`。根对象有 `origins` 和 `tasks` 两张映射。报告生成的 `task_revisions` 可用来绑定当前题面、原件、初始化和评分器。

- `origins[origin_id]` 记录 `kind`（`real_file`、`real_template` 或 `authentic_example`），`locator`，`observed_structure`，`provenance`，`rights`，`inspection_note`，`inspection_status: "opened"` 和 `use_permission`（`reference_only` 或 `packaging_permitted`）。真实性和使用许可由审查者核实。
- `tasks[task_id]` 记录 `revision`、`trigger`、`owner`、`receiver`、`starting_state`、`business_risk`、`linking_keys`、`normal_background`、`perturbation_rationale`、`independent_oracle`、`family`、`contrast_with_neighbor` 和 `native_edit_or_read_evidence`。L3 增加 `agent_planning_choice`。事实清楚且审完后写 `review_status: "approved"`。
- `files` 按题包 `inputs[].source` 填写。每项有 `role`、`mode`、`native_structure`、`relationship_to_case`、`inspection_evidence`。模式为 `actual`、`sanitized`、`structure_derived` 或 `supplement`。前三种提供 `origin`，脱敏或结构派生再写 `transformation`。补充项填写 `gap_filled`。角色为 `trigger`、`policy`、`working_state`、`primary_record`、`independent_record`、`revision`、`approval`、`downstream_requirement` 或 `reference`。
- `facts[fact_id]` 写 `file`、`locator`、`evidence` 和 `counterfactual`。定位具体页、区域、对象或时间码。`decisions[]` 写 `action`、事实 ID 列表 `facts`、`handoff_or_deliverable`、`negative_case`。

用 Python 3.11 以上运行。首次可省略设计文件，取得版本和现有题包的结构诊断。最终入库必须提供设计文件。

```bash
python "$CUA_SKILL_REPO/scripts/check_case_context.py" "$SUITE" \
  --design "$PRIVATE_EVIDENCE/case-design.json" \
  --output "$PRIVATE_EVIDENCE/case-context-report.json" --strict
```

默认普通题至少 3 份核心输入，L3 至少 4 份。需要更高下限时加 `--min-standard` 和 `--min-l3`。该门槛统计的是被决策实际引用的不同内容。审批描述不能代替核对事实。确保最终发布只包含同一版本的通过题。回归时保留有效案例和对应测试证据。
