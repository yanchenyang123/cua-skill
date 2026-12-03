# 运行探针和条款检查

使用 Python 3.11 以上和 Mac CUA 当前的 guest `task_api.py`。离线运行器只接收受信任的本地评分器，在子进程和临时 HOME 下执行其 Python。临时 HOME 隔离文件路径，不能充当操作系统沙箱。有真实应用状态或不可信执行时，用隔离 Mac VM。不要把本文件里的私有测试样例和标准答案加入任务的 inputs 或 Agent 工作目录。

## 探针清单

`probes.json` 的 `fixture_root` 相对清单目录。 `probes` 数组中，每条包含：

- `task` 和 `id`，题目 ID 和该题内唯一的探针名。
- `kind` 为 `canonical_positive`、`alternate_positive`、`semantic_negative`、`constraint_negative`、`missing_negative`、`integrity_negative` 或 `receipt_negative`。 `expected_score` 对正例为 1，对反例为 0。
- `clause` 写被检验的条款。 `oracle` 写独立预期及依据。
- `outputs` 将题包声明的输出名映射到相对 fixture 路径。省略某一输出可测试缺失。
- `input_overrides` 将题包中声明的 `inputs[].source` 映射到替换的 fixture 路径，用于原件被改的反例。
- `receipt_override` 指定一个现有输出名，生成不匹配的捕获哈希。

每题至少要有原始正确交付、单条业务事实错误、缺少交付、原件被改四种基线。基线数量只是最小值。多项必需结果应分别受测。有合理解法差异时必须有独立正确变体。比如同一个要保留公式的值，用 `PRODUCT(B2,B3)` 与 `B2*B3` 分别确认，除非题面明确并有业务理由限定某一种表达。缺失文件测试不能充当条款内容的负例。

```bash
python "$CUA_SKILL_REPO/scripts/audit_evaluators.py" "$SUITE" \
  --probes "$PRIVATE_EVIDENCE/probes.json" \
  --task-api-dir "$REPO/src/mac_cua/data/guest" \
  --output "$PRIVATE_EVIDENCE/probe-results.json" --strict
```

运行器对 home 相对路径建立初始原件并构造捕获凭据。 `--strict` 在发现误判、执行错误或基线覆盖缺失时退出 2，仍写报告。报告中的未声明同目录路径是复审线索，需人确认该路径是输出还是已有资源。文件探针不跑 setup 或 GUI，不能替代初始状态和 app 内状态测试。

## 条款复核记录

`contract-review.json` 包含 `batch_verdict` 和 `tasks`。用审计报告的 `by_task[id].revision` 绑定每条审核记录。每题的审核项如下：

- `task_verdict` 和 `difficulty_verdict` 的通过值是 `pass`。 `difficulty_rationale` 写判断要求和阶段， `source_oracle` 写独立原件核验依据。
- `runtime_scope` 写本轮证明范围。 `runtime_replay_required` 是布尔值。需隔离环境回放时， `runtime_replay_evidence` 指向观察记录和版本。
- `clauses` 是所有必需项的清单，包含 `id`、`requirement` 和 `rationale`。自动验收用 `mode: "scored"`，填 `positive_probe`、`negative_probe`、布尔值 `alternate_required`，需要等价变体时填 `alternate_probe`。人工验收用 `mode: "manual"`，提供 `manual_verdict` 和可复查的 `manual_evidence`。若没有可观察证据，保留未映射状态并退回。
- 必须检查映射本身。脚本确认版本、条款记录、探针引用和票数，审查者确认探针确实击中被引用的要求，以及是否遗漏了其他要求。

```bash
python "$CUA_SKILL_REPO/scripts/check_contract_review.py" \
  --probe-report "$PRIVATE_EVIDENCE/probe-results.json" \
  --review "$PRIVATE_EVIDENCE/contract-review.json" \
  --output "$PRIVATE_EVIDENCE/verifier-review.json"
```

发布时同时要求探针和条款复核通过。若有 `task-quality-gate`，把 `verifier-review.json` 传入其 `--verifier-review` 参数。修复后，重跑评分器探针和条款检查，并与最新套件绑定。人工报告不替代未运行的探针。
