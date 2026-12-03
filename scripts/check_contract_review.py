#!/usr/bin/env python3
"""Check clause coverage, probe outcomes and task review for a frozen suite."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def detail(value):
    return isinstance(value, str) and bool(value.strip())


def evaluate(report, review):
    tasks = report["by_task"]
    records = review["tasks"]
    if set(records) - set(tasks):
        raise ValueError("Contract review lists tasks outside the probe report")
    lookup = {(row["task"], row["id"]): row for row in report["results"]}
    findings = {}
    for task_id, evidence in tasks.items():
        record = records.get(task_id)
        issues = []
        if record is None:
            findings[task_id] = ["missing_contract_review"]
            continue
        if record.get("revision") != evidence["revision"]:
            issues.append("stale_contract_review")
        if record.get("task_verdict") != "pass":
            issues.append("task_contract_not_approved")
        if record.get("difficulty_verdict") != "pass":
            issues.append("difficulty_label_not_approved")
        if not detail(record.get("difficulty_rationale")):
            issues.append("missing_difficulty_rationale")
        if not detail(record.get("source_oracle")):
            issues.append("missing_independent_source_oracle")
        if not detail(record.get("runtime_scope")):
            issues.append("missing_runtime_scope")
        if record.get("runtime_replay_required") is True and not detail(record.get("runtime_replay_evidence")):
            issues.append("missing_required_runtime_replay")
        if not isinstance(record.get("runtime_replay_required"), bool):
            issues.append("missing_runtime_replay_decision")
        clauses = record.get("clauses", [])
        if not isinstance(clauses, list) or not clauses:
            issues.append("no_mapped_requirements")
            clauses = []
        ids = set()
        for clause in clauses:
            clause_id = clause.get("id")
            if not detail(clause_id) or clause_id in ids:
                issues.append("invalid_or_duplicate_clause_id")
                continue
            ids.add(clause_id)
            if not detail(clause.get("requirement")) or not detail(clause.get("rationale")):
                issues.append(f"{clause_id}:incomplete_oracle_or_requirement")
            mode = clause.get("mode")
            if mode == "manual":
                if clause.get("manual_verdict") != "pass" or not detail(clause.get("manual_evidence")):
                    issues.append(f"{clause_id}:manual_requirement_unverified")
            elif mode == "scored":
                if not isinstance(clause.get("alternate_required"), bool):
                    issues.append(f"{clause_id}:equivalence_decision_missing")
                needed = {"positive_probe":1, "negative_probe":0}
                if clause.get("alternate_required"):
                    needed["alternate_probe"] = 1
                for key, expected in needed.items():
                    linked = lookup.get((task_id, clause.get(key)))
                    if (not linked or linked["expected_score"] != expected or
                            linked["outcome"] != "as_expected" or
                            (key=="alternate_probe" and linked["kind"]!="alternate_positive")):
                        issues.append(f"{clause_id}:{key}_missing_or_failed")
                negative = lookup.get((task_id, clause.get("negative_probe")))
                if negative and negative["kind"] not in {"semantic_negative","constraint_negative","integrity_negative","receipt_negative"}:
                    issues.append(f"{clause_id}:negative_does_not_exercise_requirement")
            else:
                issues.append(f"{clause_id}:requirement_unmapped")
        if issues:
            findings[task_id] = issues
    failures = Counter(row["outcome"] for row in report["results"] if row["outcome"] != "as_expected")
    ready = (report.get("probe_gate")=="pass" and not findings and not failures
             and review.get("batch_verdict")=="pass" and bool(tasks))
    return {"status":"pass" if ready else "fail","suite":report["suite"],
            "task_revisions":{task:data["revision"] for task,data in tasks.items()},
            "task_count":len(tasks),"clause_review_issues":findings,
            "probe_failure_counts":dict(failures),"probe_gate":report["probe_gate"],
            "reviewer_batch_verdict":review.get("batch_verdict")}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--probe-report", type=Path, required=True)
    cli.add_argument("--review", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    args=cli.parse_args()
    if args.output.resolve() in {args.review.resolve(),args.probe_report.resolve()}:
        raise ValueError("Do not overwrite audit evidence")
    result=evaluate(load(args.probe_report),load(args.review))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return 0 if result["status"]=="pass" else 2


if __name__=="__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError) as exc:
        sys.exit(f"contract review failed: {exc}")
