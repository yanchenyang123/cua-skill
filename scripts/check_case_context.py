#!/usr/bin/env python3
"""Check source provenance and evidence dependencies before admitting Mac CUA cases."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ORIGIN_MODES = {"real_file", "real_template", "authentic_example"}
FILE_ROLES = {"trigger", "policy", "working_state", "primary_record", "independent_record",
              "revision", "approval", "downstream_requirement", "reference"}
DISPOSITIONS = {"actual", "sanitized", "structure_derived", "supplement"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def string(value):
    return isinstance(value, str) and bool(value.strip())


def required(record, fields):
    return [field for field in fields if not string(record.get(field))]


def inside(root, name):
    if not isinstance(name, str) or Path(name).is_absolute():
        raise ValueError(f"Expected a suite-relative path: {name!r}")
    path = (root / name).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f"File missing or outside suite: {name}")
    return path


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_manifest(root):
    tasks = {}
    for source in read(root/"suite.json")["tasks"]:
        task_path = inside(root, source)
        doc = read(task_path)
        task_id = doc["id"]
        if not string(task_id) or task_id in tasks:
            raise ValueError("Suite contains an invalid or repeated task id")
        files = {}
        for item in doc.get("inputs", []):
            name = item["source"]
            if name in files:
                raise ValueError(f"{task_id}: repeated input {name}")
            files[name] = checksum(inside(root, name))
        material={str(task_path.relative_to(root)):checksum(task_path), **files}
        for name in ("initial_setup.py","evaluation.py"):
            path = task_path.parent/name
            if path.is_file():
                path = inside(root, str(path.relative_to(root)))
                material[str(path.relative_to(root))]=checksum(path)
        revision=hashlib.sha256(json.dumps(sorted(material.items()),separators=(",",":")).encode()).hexdigest()
        tasks[task_id] = {"files":files,"level":(doc.get("metadata") or {}).get("difficulty", "unlabelled"),
                          "revision":revision}
    if not tasks:
        raise ValueError("Empty suite")
    return tasks


def check_origins(origins):
    issues = {}
    for key, origin in origins.items():
        problems = required(origin, ("locator","observed_structure","provenance","rights","inspection_note"))
        if origin.get("kind") not in ORIGIN_MODES:
            problems.append("kind")
        if origin.get("use_permission") not in {"reference_only", "packaging_permitted"}:
            problems.append("use_permission")
        if origin.get("inspection_status") != "opened":
            problems.append("inspection_status")
        if problems:
            issues[key] = problems
    return issues


def check_case(task, case, origins, valid_origins, minimum, complex_minimum):
    issues = []
    if case is None:
        return ["missing_case_design"], 0
    if case.get("revision") != task["revision"]:
        issues.append("case_design_revision_mismatch")
    issues.extend("context:"+field for field in required(case, (
        "trigger","owner","receiver","starting_state","business_risk",
        "linking_keys","normal_background","perturbation_rationale","independent_oracle",
        "family","contrast_with_neighbor","native_edit_or_read_evidence",
    )))
    if task["level"] == "L3" and not string(case.get("agent_planning_choice")):
        issues.append("missing_l3_planning_choice")

    files = case.get("files", {})
    if not isinstance(files, dict):
        raise ValueError("Case files must be an object keyed by inputs[].source")
    if set(files) != set(task["files"]):
        issues.append("case_file_inventory_differs_from_task")
    directly_grounded_core = set()
    core = set()
    for path, entry in files.items():
        if path not in task["files"]:
            continue
        prefix = f"file:{path}:"
        issues.extend(prefix+field for field in required(entry, ("native_structure","relationship_to_case","inspection_evidence")))
        if entry.get("role") not in FILE_ROLES:
            issues.append(prefix+"invalid_role")
        if entry.get("role") != "reference":
            core.add(path)
        mode=entry.get("mode")
        origin_id=entry.get("origin")
        if mode not in DISPOSITIONS:
            issues.append(prefix+"invalid_mode")
        if mode in {"actual","sanitized","structure_derived"}:
            if origin_id not in valid_origins:
                issues.append(prefix+"missing_inspected_authentic_origin")
            elif mode=="actual" and origins[origin_id]["use_permission"]!="packaging_permitted":
                issues.append(prefix+"origin_reference_only")
            elif path in core:
                directly_grounded_core.add(path)
        if mode in {"sanitized","structure_derived"} and not string(entry.get("transformation")):
            issues.append(prefix+"missing_transformation")
        if mode == "supplement" and not string(entry.get("gap_filled")):
            issues.append(prefix+"missing_gap_filled")
    if not directly_grounded_core:
        issues.append("no_core_file_grounded_in_inspected_real_origin")

    facts = case.get("facts", {})
    if not isinstance(facts, dict):
        raise ValueError("Case facts must be an object")
    valid_facts = {}
    for key, fact in facts.items():
        if fact.get("file") not in core:
            issues.append(f"fact:{key}:no_core_input")
        elif required(fact,("locator","evidence","counterfactual")):
            issues.append(f"fact:{key}:incomplete_evidence")
        else:
            valid_facts[key]=fact["file"]

    decisions=case.get("decisions", [])
    if not isinstance(decisions,list) or not decisions:
        issues.append("no_workflow_decisions")
        decisions=[]
    used=set()
    joint=False
    for index, decision in enumerate(decisions):
        prefix=f"decision:{index}:"
        if required(decision,("action","handoff_or_deliverable","negative_case")):
            issues.append(prefix+"incomplete_workflow_evidence")
        refs=decision.get("facts", [])
        if not isinstance(refs,list) or not refs or any(key not in valid_facts for key in refs):
            issues.append(prefix+"unknown_or_empty_fact_refs")
            continue
        participating={valid_facts[key] for key in refs}
        used.update(participating)
        joint |= len({task["files"][path] for path in participating})>=2
    if core-used:
        issues.extend(f"file:{path}:core_file_never_changes_a_decision" for path in sorted(core-used))
    if not joint:
        issues.append("no_decision_uses_independent_cross_file_evidence")
    distinct=len({task["files"][path] for path in used})
    if distinct<(complex_minimum if task["level"]=="L3" else minimum):
        issues.append("too_few_distinct_used_core_files")
    if case.get("review_status")!="approved":
        issues.append("context_review_not_approved")
    return issues, distinct


def audit(tasks, design, minimum, complex_minimum):
    origins=design.get("origins",{})
    declared=design.get("tasks",{})
    if set(declared)-tasks.keys():
        raise ValueError("Case design contains task IDs outside the suite")
    origin_issues=check_origins(origins)
    valid=origins.keys()-origin_issues.keys()
    result={}
    raw_under=0
    status=Counter()
    for id,task in tasks.items():
        ordinal=len(set(task["files"].values()))
        floor=complex_minimum if task["level"]=="L3" else minimum
        under=ordinal<floor
        raw_under+=under
        issues, used=check_case(task,declared.get(id),origins,valid,minimum,complex_minimum)
        if under:
            issues.append("declared_distinct_inputs_below_profile_floor")
        status.update(issues)
        result[id]={"revision":task["revision"],"level":task["level"],
                    "declared_input_count":len(task["files"]),"distinct_declared_inputs":ordinal,
                    "distinct_used_core_files":used,"issues":issues}
    eligible=[id for id,item in result.items() if not item["issues"]]
    return {"status":"pass" if len(eligible)==len(tasks) and not origin_issues else "fail",
            "profile":{"min_standard":minimum,"min_L3":complex_minimum},
            "task_count":len(tasks),"eligible_count":len(eligible),
            "declared_distinct_input_distribution":dict(sorted(Counter(
                value["distinct_declared_inputs"] for value in result.values()).items())),
            "raw_count_below_floor":raw_under,"issue_counts":dict(status),"origin_issues":origin_issues,
            "task_revisions":{id:item["revision"] for id,item in result.items()},"by_task":result}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", type=Path)
    parser.add_argument("--design", type=Path, help="reviewed case-design.json")
    parser.add_argument("--min-standard",type=int,default=3)
    parser.add_argument("--min-l3",type=int,default=4)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--strict",action="store_true")
    args=parser.parse_args()
    if args.min_standard<3 or args.min_l3<args.min_standard:
        parser.error("standard cases require at least 3 files; L3 must meet or exceed the standard")
    root=args.suite.expanduser().resolve()
    dest=args.output.expanduser().resolve()
    if dest.is_relative_to(root) or (args.design and dest==args.design.expanduser().resolve()):
        raise ValueError("Write the report outside the suite and case design")
    design=read(args.design) if args.design else {}
    result=audit(load_manifest(root),design,args.min_standard,args.min_l3)
    result["suite"]=str(root)
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({key:result[key] for key in ("status","task_count","eligible_count","raw_count_below_floor")}))
    return 2 if args.strict and result["status"]!="pass" else 0


if __name__=="__main__":
    try:
        sys.exit(main())
    except (ValueError,OSError,KeyError,TypeError,AttributeError) as exc:
        sys.exit(f"case context check failed: {exc}")
