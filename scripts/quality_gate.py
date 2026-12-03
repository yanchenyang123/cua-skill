#!/usr/bin/env python3
"""Detect repetitive Mac CUA candidates and verify the final admission count."""
import argparse
from collections import Counter, defaultdict
import hashlib
import itertools
import json
from pathlib import Path
import re
import sys

from audit_task_suite import load_tasks, normalized, read_json, child_path

PATH = re.compile(r"(?:~/|/Users/|/tmp/|[A-Z]:\\)[^\n]*?\.(?:xlsx|csv|docx|pptx|pdf|zip|txt|svg|json|md|mov|mp4)\b", re.I)
SENTENCE = re.compile(r"(?<=[.!?。！？])\s+|\n+")
PLACEHOLDER = re.compile(r"\[[\w _-]+\]|<[^<>\n]+>")
WORD = re.compile(r"<path>|<value>|<number>|[\u3400-\u9fff]|[^\W\d_]+", re.UNICODE)
LITERAL = re.compile(r"\b(?:[a-z]{2,}-)?\d+(?:[./:-]\d+)*\b", re.I)
CHANNELS = ("organization_similarity", "layout_similarity", "text_value_similarity",
            "structured_record_overlap", "embedded_media_overlap", "svg_geometry_and_style_similarity", "raster_tile_similarity")
VALID_DISPOSITIONS = {"accept", "reject", "revise", "needs_assets"}


def skeleton(text):
    text = PATH.sub(" <path> ", text)
    text = PLACEHOLDER.sub(lambda match: match[0] if match[0] == "<path>" else " <value> ", text)
    text = LITERAL.sub(" <number> ", text)
    return " ".join(WORD.findall(normalized(text)))


def cue(text):
    return " ".join(skeleton(text).split()[:4])


def shingles(text):
    words = text.split()
    return set(zip(*(words[offset:] for offset in range(5))))


def similarity(left, right):
    return len(left & right) / len(left | right) if left or right else None


def groups(keys):
    items = defaultdict(list)
    for task, key in keys:
        if key:
            items[key].append(task)
    return items


def table(items, cap=15):
    return [{"pattern": str(key), "tasks": ids, "count": len(ids)}
            for key, ids in sorted(items.items(), key=lambda pair: (-len(pair[1]), str(pair[0])))[:cap]]


def diagnose(tasks, document, args):
    flags = defaultdict(set)
    opening = {}
    templates = {}
    workflow = {}
    source_families = {}
    paragraph_groups = defaultdict(list)
    sentence_groups = defaultdict(list)
    for task in tasks:
        task_id = task["id"]
        body = task["instruction"]
        templates[task_id] = skeleton(body)
        opening[task_id] = cue(task["focus"])
        declared_quality = document[task_id].get("quality", {})
        source_families[task_id] = declared_quality.get("asset_family")
        declaration = declared_quality.get("workflow_family")
        workflow[task_id] = declaration or " → ".join((
            " + ".join(task["apps"]) or "(no apps)",
            " + ".join(task["output_formats"]) or "(no file outputs)",
        ))
        config_blocks = {skeleton(block) for block in re.split(r"\n\s*\n", body)}
        for block in sorted(config_blocks - {""}):
            if len(block.split()) >= 8:
                paragraph_groups[block].append(task_id)
        sentence_keys = {skeleton(unit) for unit in SENTENCE.split(PATH.sub(" <path> ", body))}
        for key in sorted(sentence_keys):
            if len(key.split()) >= 6:
                sentence_groups[key].append(task_id)

    def repeated(label, items, threshold):
        retained = {key: ids for key, ids in items.items() if len(ids) >= threshold}
        for ids in retained.values():
            for task_id in ids:
                flags[task_id].add(label)
        return retained

    exact_focus = repeated("exact_business_prompt", groups((t["id"], normalized(t["focus"])) for t in tasks), 2)
    exact_template = repeated("same_normalized_prompt", groups(templates.items()), 2)
    hard_clone_groups = {key: ids for key, ids in groups((t["id"], normalized(t["instruction"])) for t in tasks).items()
                         if len(ids) > 1}
    shared_paragraphs = repeated("shared_paragraph", paragraph_groups, args.min_repetitions)
    shared_sentences = repeated("shared_sentence", sentence_groups, args.min_repetitions)
    shared_openings = repeated("repeated_opening", groups(opening.items()), args.min_repetitions)
    workflow_families = groups(workflow.items())
    repeated("concentrated_workflow_family", workflow_families, args.min_repetitions)
    bundles = groups((t["id"], tuple(t["asset_hashes"])) for t in tasks)
    reused_bundle = repeated("identical_asset_bundle", bundles, 2)
    asset_families = groups(source_families.items())
    repeated("concentrated_asset_family", asset_families, args.min_repetitions)
    tokens = {t["id"]: shingles(templates[t["id"]]) for t in tasks}
    high_pairs = []
    nearest = {}
    for left, right in itertools.combinations(tasks, 2):
        a, b = left["id"], right["id"]
        score = similarity(tokens[a], tokens[b])
        if score is not None:
            for task_id, neighbor in ((a, b), (b, a)):
                previous = nearest.get(task_id)
                if previous is None or (score, neighbor) > previous:
                    nearest[task_id] = (score, neighbor)
        if score is not None and score >= args.template_threshold:
            high_pairs.append((score, a, b, workflow[a] == workflow[b]))
            flags[a].add("near_template")
            flags[b].add("near_template")
    return {
        "candidates_flagged": len(flags),
        "flags_by_reason": dict(Counter(reason for reasons in flags.values() for reason in reasons).most_common()),
        "candidate_flags": {task_id: sorted(reasons) for task_id, reasons in sorted(flags.items())},
        "exact_business_groups": table(exact_focus),
        "same_normalized_prompt_groups": table(exact_template),
        "identical_full_prompt_groups": list(hard_clone_groups.values()),
        "repeated_openings": table(shared_openings),
        "repeated_paragraphs": table(shared_paragraphs),
        "repeated_sentences": table(shared_sentences),
        "workflow_families": [
            {"family": family, "count": len(ids),
             "source": "declared" if all(document[task]["quality"].get("workflow_family") for task in ids) else "inferred_from_declared_apps_and_outputs",
             "tasks": ids}
            for family, ids in sorted(workflow_families.items(), key=lambda x: (-len(x[1]), x[0]))
        ],
        "declared_asset_families": table(asset_families),
        "nearest_prompt_by_task": {
            task_id: {"task": neighbor, "score": round(score, 6)}
            for task_id, (score, neighbor) in sorted(nearest.items())
        },
        "largest_workflow_share": max(map(len, workflow_families.values()), default=0) / len(tasks),
        "largest_repeated_sentence_share": max(map(len, sentence_groups.values()), default=0) / len(tasks),
        "near_template": {
            "threshold": args.template_threshold, "flagged_pairs": len(high_pairs),
            "flagged_pairs_same_workflow_family": sum(pair[-1] for pair in high_pairs),
            "top_pairs": [{"score": round(score, 6), "ids": [a, b], "same_workflow_family": same}
                          for score, a, b, same in sorted(high_pairs, reverse=True)[:args.top_k]],
        },
        "reused_asset_bundles": [{"task_ids": ids, "count": len(ids), "sha256": list(bundle)}
                                 for bundle, ids in sorted(reused_bundle.items(), key=lambda x: (-len(x[1]), x[1]))],
    }


def package_revision(task, raw, root):
    files = [child_path(root, task["path"])]
    for entry in raw.get("inputs", []):
        files.append(child_path(root, entry["source"]))
    for name in ("initial_setup.py", "evaluation.py"):
        candidate = (root / task["path"]).parent / name
        if candidate.is_file():
            files.append(child_path(root, str(candidate.relative_to(root))))
    values = []
    for path in sorted(set(files)):
        with path.open("rb") as stream:
            values.append((path.relative_to(root).as_posix(), hashlib.file_digest(stream, "sha256").hexdigest()))
    return hashlib.sha256(json.dumps(values, separators=(",", ":")).encode()).hexdigest()


def batch_revision(revisions):
    return hashlib.sha256(json.dumps(revisions, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def evidence_fields(record, flags):
    required = ("decision", "handoff", "source_evidence", "evaluator_evidence",
                "near_neighbor", "distinction", "tone_evidence")
    absent = [key for key in required if not isinstance(record.get(key), str) or not record[key].strip()]
    if flags and not (isinstance(record.get("flags_resolved"), list) and set(flags) <= set(record["flags_resolved"])):
        absent.append("flags_resolved")
    return absent


def admission(tasks, documents, revisions, flags, reviews, target, asset_report, validation, clone_groups, portfolio, verifier_review, case_context):
    candidates = {}
    accepted = []
    review_notes = {}
    records = reviews.get("tasks", {})
    ids = set(revisions)
    if not isinstance(records, dict) or set(records) - ids:
        raise ValueError("Review includes malformed or unknown task IDs")
    for task in tasks:
        task_id = task["id"]
        record = records.get(task_id)
        if record is None:
            candidates[task_id] = "pending_review"
        elif record.get("revision") != revisions[task_id]:
            candidates[task_id] = "stale_review"
        elif record.get("status") not in VALID_DISPOSITIONS:
            raise ValueError(f"Unknown review disposition for {task_id}")
        elif record["status"] != "accept":
            candidates[task_id] = record["status"]
            if isinstance(record.get("note"), str) and record["note"].strip():
                review_notes[task_id] = record["note"].strip()
        else:
            missing = evidence_fields(record, flags.get(task_id, []))
            neighbor = record.get("near_neighbor")
            if len(tasks) > 1 and (neighbor not in ids or neighbor == task_id):
                missing.append("near_neighbor must name another task in the suite")
            quality = documents[task_id].get("quality", {})
            if not quality.get("workflow_family"):
                missing.append("quality.workflow_family")
            if not quality.get("asset_family"):
                missing.append("quality.asset_family")
            if missing:
                candidates[task_id] = {"status": "incomplete_review", "missing": missing}
            else:
                candidates[task_id] = "accepted"
                accepted.append(task_id)
    batch = reviews.get("batch", {})
    batch_fields = ("task_diversity", "workflow_diversity", "wording_diversity", "asset_format_diversity",
                    "asset_form_diversity", "asset_content_diversity", "validation_evidence", "evaluator_evidence")
    batch_missing = [field for field in batch_fields if not isinstance(batch.get(field), str) or not batch[field].strip()]
    asset_gate = asset_report["asset_diversity"].get("gate", {}).get("status")
    batch_ok = not batch_missing and batch.get("status") == "pass" and batch.get("revision") == batch_revision(revisions)
    # Final mode admits only a final manifest with exactly the reviewed set.
    duplicate_admissions = [sorted(set(group) & set(accepted)) for group in clone_groups
                            if len(set(group) & set(accepted)) > 1]
    ready = (len(tasks) == len(accepted) == target and batch_ok and asset_gate != "failed"
             and not duplicate_admissions and validation["status"] == "current"
             and all(item["passed"] for item in portfolio)
             and verifier_review.get("status") == "pass"
             and verifier_review.get("task_revisions") == revisions
             and case_context.get("status") == "pass"
             and case_context.get("task_revisions") == revisions)
    return {
        "ready": ready, "target": target, "candidate_count": len(tasks),
        "individually_accepted": len(accepted), "remaining": max(0, target - len(accepted)),
        "accepted_ids": accepted, "statuses": dict(Counter(v if isinstance(v, str) else v["status"] for v in candidates.values())),
        "by_task": candidates, "review_notes": review_notes,
        "batch_reviewed": batch_ok, "recorded_batch_disposition": batch.get("status"),
        "batch_review_missing_fields": batch_missing,
        "batch_evidence": {field: batch[field] for field in batch_fields if field not in batch_missing},
        "asset_configured_gate": asset_gate,
        "identical_prompts_cannot_coexist": duplicate_admissions,
        "package_validation": validation,
        "portfolio_checks": portfolio,
        "verifier_review_status": verifier_review.get("status", "missing"),
        "verifier_review_current": verifier_review.get("task_revisions") == revisions,
        "case_context_status": case_context.get("status", "missing"),
        "case_context_current": case_context.get("task_revisions") == revisions,
    }


def package_validation(report_path, root, raw, protected):
    if report_path is None:
        return {"status": "missing"}
    report = read_json(report_path)
    entries = report.get("tasks", [])
    if report.get("valid") is not True or len(entries) != len(raw) or {item["id"] for item in entries} != set(raw):
        return {"status": "wrong_manifest"}
    covered = set()
    for entry in entries:
        for item in entry["files"]:
            path = child_path(root, item["path"])
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            if digest != item["sha256"]:
                return {"status": "stale_file", "file": item["path"]}
            covered.add(path)
    mandatory = protected - {root / "suite.json"}
    # Only existing paths are required; structural validity is delegated to the platform report.
    missing = sorted(str(path.relative_to(root)) for path in mandatory if path.is_file() and path not in covered)
    if missing:
        return {"status": "uncovered_files", "files": missing}
    return {"status": "current", "validated_task_count": len(entries)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", type=Path)
    parser.add_argument("--asset-report", type=Path, required=True)
    parser.add_argument("--target", type=int, required=True)
    parser.add_argument("--reviews", type=Path)
    parser.add_argument("--verifier-review", type=Path)
    parser.add_argument("--case-context-review", type=Path)
    parser.add_argument("--validation-report", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--template-threshold", type=float, default=0.45)
    parser.add_argument("--min-repetitions", type=int, default=4)
    parser.add_argument("--top-k", type=int, default=15)
    parser.add_argument("--max-workflow-share", type=float, help="maximum share of any workflow family")
    parser.add_argument("--max-shared-sentence-share", type=float, help="maximum share containing a repeated normalized sentence")
    parser.add_argument("--admission", action="store_true", help="exit 2 if the final set is not ready")
    args = parser.parse_args()
    ratios = (args.template_threshold, args.max_workflow_share, args.max_shared_sentence_share)
    if args.target < 1 or args.min_repetitions < 2 or args.top_k < 0 or any(not 0 <= ratio <= 1 for ratio in ratios if ratio is not None):
        parser.error("invalid target, repetition count, top pair count or threshold")
    root = args.suite.expanduser().resolve()
    if root.name == "suite.json":
        root = root.parent
    tasks, _, protected = load_tasks(root)
    raw = {task["id"]: read_json(child_path(root, task["path"])) for task in tasks}
    documents = {}
    for task_id, document in raw.items():
        metadata = document.get("metadata") or {}
        documents[task_id] = {"quality": metadata.get("quality") or {}}
    assets = read_json(args.asset_report)
    if assets.get("tasks") != tasks or "within_format" not in assets.get("asset_diversity", {}):
        raise ValueError("Asset report is missing deep inspection or no longer matches the suite")
    if assets.get("suite") != str(root):
        raise ValueError("Asset report belongs to a different suite path")
    for task in tasks:
        for name in ("initial_setup.py", "evaluation.py"):
            protected.add(((root / task["path"]).parent / name).resolve())
    report_inputs = {path.resolve() for path in (args.asset_report, args.reviews, args.validation_report, args.verifier_review, args.case_context_review) if path}
    if args.output and args.output.resolve() in protected | report_inputs:
        raise ValueError("The report path would overwrite evidence or a suite file")
    revisions = {task["id"]: package_revision(task, raw[task["id"]], root) for task in tasks}
    diagnostic = diagnose(tasks, documents, args)
    portfolio = [
        {"metric": key, "actual": diagnostic[key], "maximum": limit, "passed": diagnostic[key] <= limit}
        for key, limit in (("largest_workflow_share", args.max_workflow_share),
                           ("largest_repeated_sentence_share", args.max_shared_sentence_share))
        if limit is not None
    ]
    # Include the flagged content/embedding pairs without treating scores as proof of duplication.
    asset_pairs = {}
    for extension, group in assets["asset_diversity"]["within_format"].items():
        asset_pairs[extension] = {key: {"pairs": group[key]["pair_count"], "above_threshold": group[key]["flagged_pairs"]}
                                  for key in CHANNELS if group[key]["pair_count"]}
    asset_to_tasks = defaultdict(set)
    for task in tasks:
        for sha in task["asset_hashes"]:
            asset_to_tasks[sha].add(task["id"])
    flags = {k: set(v) for k, v in diagnostic["candidate_flags"].items()}
    for group in assets["asset_diversity"]["within_format"].values():
        for channel in CHANNELS:
            for pair in group[channel]["top_pairs"]:
                if pair["score"] >= group[channel]["threshold"]:
                    for sha in pair["sha256"]:
                        for task_id in asset_to_tasks[sha]:
                            flags.setdefault(task_id, set()).add(f"asset_{channel}")
    semantic = assets["similarity"].get("focus", {}).get("embedding_cosine")
    if semantic:
        for pair in semantic["scopes"]["all"]["top_pairs"]:
            if pair["score"] >= semantic["threshold"]:
                for task_id in pair["ids"]:
                    flags.setdefault(task_id, set()).add("semantic_neighbor")
    all_flags = {k: sorted(v) for k, v in sorted(flags.items())}
    reviews = read_json(args.reviews) if args.reviews else {}
    validation = package_validation(args.validation_report, root, raw, protected)
    verifier_review = read_json(args.verifier_review) if args.verifier_review else {}
    if verifier_review.get("suite") != str(root):
        verifier_review = {}
    case_context = read_json(args.case_context_review) if args.case_context_review else {}
    if case_context.get("suite") != str(root):
        case_context = {}
    result = {
        "suite": str(root), "batch_revision": batch_revision(revisions), "task_revisions": revisions,
        "diagnostic": diagnostic, "all_candidate_flags": all_flags,
        "asset_review": {"formats": assets["asset_diversity"]["source_formats_by_unique_content"],
                         "within_format_pairs": asset_pairs, "configured_gate": assets["asset_diversity"]["gate"]},
        "embedding_available": bool(semantic),
        "admission": admission(tasks, documents, revisions, all_flags, reviews, args.target, assets, validation,
                               diagnostic["identical_full_prompt_groups"], portfolio, verifier_review, case_context),
    }
    output = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")
    return 2 if args.admission and not result["admission"]["ready"] else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, KeyError, TypeError, ValueError) as exc:
        sys.exit(f"quality gate failed: {exc}")
