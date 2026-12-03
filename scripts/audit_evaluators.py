#!/usr/bin/env python3
"""Run independent task-deliverable probes against Mac CUA evaluators.

Use trusted suites only. Evaluator Python code runs as the local user in a
child process. A temporary HOME isolates fixture paths, not OS capabilities.
See references/probes.md for the manifest format.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import signal
import subprocess
import sys
import tempfile

KINDS = {
    "canonical_positive", "alternate_positive", "semantic_negative",
    "constraint_negative", "missing_negative", "integrity_negative", "receipt_negative",
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def rel_file(root, relative):
    if not isinstance(relative, str) or Path(relative).is_absolute():
        raise ValueError(f"Expected a relative fixture or suite path: {relative!r}")
    result = (root / relative).resolve()
    if not result.is_relative_to(root) or not result.is_file():
        raise ValueError(f"Missing or escaping path: {relative}")
    return result


def guest_path(home, guest):
    if not isinstance(guest, str) or not guest.startswith("~/"):
        raise ValueError(f"Offline harness supports home-relative guest paths only: {guest}")
    parts = PurePosixPath(guest[2:]).parts
    if not parts or any(part in ("..", "/", "~") for part in parts):
        raise ValueError(f"Guest path escapes the temporary home: {guest}")
    return home.joinpath(*parts)


def load_suite(root):
    index = read(root / "suite.json")
    tasks = {}
    for entry in index["tasks"]:
        task_path = rel_file(root, entry)
        doc = read(task_path)
        task_id = doc["id"]
        if task_id in tasks:
            raise ValueError(f"Duplicate suite task ID: {task_id}")
        evaluator = rel_file(root, str((task_path.parent / "evaluation.py").relative_to(root)))
        assets = {item["source"]: (rel_file(root, item["source"]), item["destination"]) for item in doc.get("inputs", [])}
        outputs = {item["name"]: item["path"] for item in doc.get("outputs", [])}
        if len(outputs) != len(doc.get("outputs", [])) or len(assets) != len(doc.get("inputs", [])):
            raise ValueError(f"Repeated input or output declaration: {task_id}")
        revision_material = {str(p.relative_to(root)): digest(p) for p in [task_path, evaluator, *(path for path, _ in assets.values())]}
        setup = task_path.parent / "initial_setup.py"
        if setup.is_file():
            setup = rel_file(root, str(setup.relative_to(root)))
            revision_material[str(setup.relative_to(root))] = digest(setup)
        material = sorted(revision_material.items())
        revision = hashlib.sha256(json.dumps(material, separators=(",", ":")).encode()).hexdigest()
        known_guest_paths = set(outputs.values()) | {dest for _,dest in assets.values()}
        mentions = re.findall(r"~/[^\s`'”’<>]*?\.[A-Za-z0-9]{1,8}\b", doc.get("instruction", ""))
        adjacent_unknown_paths = sorted(set(path for path in mentions if path not in known_guest_paths and
                                  any(PurePosixPath(path).parent == PurePosixPath(guest).parent for guest in outputs.values())))
        tasks[task_id] = {"evaluator":evaluator,"assets":assets,"outputs":outputs,"revision":revision,
                          "difficulty":(doc.get("metadata") or {}).get("difficulty"),
                          "adjacent_undeclared_file_mentions":adjacent_unknown_paths}
    return tasks


def check_document(probes, tasks, fixture_root):
    keys = set()
    for probe in probes:
        task_id, name = probe["task"], probe["id"]
        key = (task_id, name)
        if (not isinstance(name, str) or not name or key in keys or task_id not in tasks):
            raise ValueError(f"Invalid or duplicate probe: {key}")
        keys.add(key)
        kind = probe["kind"]
        score = probe["expected_score"]
        if (kind not in KINDS or type(score) is not int or score not in {0, 1}
                or score != int(kind.endswith("_positive"))):
            raise ValueError(f"Inconsistent probe kind and expected score: {key}")
        for field in ("clause", "oracle"):
            if not isinstance(probe.get(field), str) or not probe[field].strip():
                raise ValueError(f"Missing {field} for {key}")
        for field, known in (("outputs", tasks[task_id]["outputs"]),("input_overrides", tasks[task_id]["assets"])):
            for resource, reference in probe.get(field, {}).items():
                if resource not in known:
                    raise ValueError(f"Undeclared {field} entry {resource!r} for {key}")
                rel_file(fixture_root, reference)
        altered = probe.get("receipt_override")
        if altered and (altered not in tasks[task_id]["outputs"] or altered not in probe.get("outputs", {})):
            raise ValueError(f"Undeclared or absent receipt output for {key}")


WORKER = """
import json, runpy, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
module=runpy.run_path(sys.argv[2])
context=json.loads(Path(sys.argv[3]).read_text())
result=module["Evaluation"]().run(context)
print("VERIFIER_RESULT="+json.dumps(result,ensure_ascii=False,allow_nan=False))
"""


def run_probe(probe, task, fixtures, api, timeout):
    with tempfile.TemporaryDirectory(prefix="evaluator-review-") as work:
        home = Path(work).resolve()
        for resource,(source, dest) in task["assets"].items():
            if resource in probe.get("input_overrides", {}):
                source = rel_file(fixtures, probe["input_overrides"][resource])
            guest = guest_path(home, dest)
            guest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, guest)
        receipts = []
        for name, destination in task["outputs"].items():
            if name not in probe.get("outputs", {}):
                receipts.append({"name":name,"status":"missing","files":[]})
                continue
            guest = guest_path(home, destination)
            guest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(rel_file(fixtures,probe["outputs"][name]),guest)
            checksum = "0" * 64 if probe.get("receipt_override")==name else digest(guest)
            receipts.append({"name":name,"status":"collected",
                             "files":[{"path":name,"size":guest.stat().st_size,"sha256":checksum}]})
        context = home/"capture-context.json"
        context.write_text(json.dumps({"captured_outputs":{"outputs":receipts}}),encoding="utf-8")
        tmp = home/"tmp"
        tmp.mkdir()
        env = dict(os.environ,HOME=str(home),TMPDIR=str(tmp))
        env.pop("PYTHONPATH",None)
        process = subprocess.Popen(
            [sys.executable,"-I","-B","-c",WORKER,str(api),str(task["evaluator"]),str(context)],
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env,cwd=home,
            start_new_session=True)
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.communicate()
            return {"outcome":"execution_error","error":"evaluator process timed out"}
        if process.returncode:
            return {"outcome":"execution_error","error":stderr[-1200:].strip()}
        line = next((s for s in reversed(stdout.splitlines()) if s.startswith("VERIFIER_RESULT=")), "")
        try:
            result = json.loads(line.removeprefix("VERIFIER_RESULT="))
        except (ValueError, TypeError):
            return {"outcome":"execution_error","error":"Evaluator omitted a JSON result"}
        if not isinstance(result,dict) or result.get("status")!="graded" or type(result.get("score")) not in (int,float) or result["score"] not in (0,1):
            return {"outcome":"execution_error","error":"Evaluator returned a non-binary or non-graded result","result":result}
        score = result["score"]
        return {"outcome":"as_expected" if score==probe["expected_score"] else
                "false_accept" if score==1 else "false_reject","actual_score":score,
                "details":result.get("details")}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("suite",type=Path)
    cli.add_argument("--probes",type=Path,required=True)
    cli.add_argument("--task-api-dir",type=Path,required=True,help="directory containing the real task_api.py")
    cli.add_argument("--output",type=Path,required=True)
    cli.add_argument("--jobs",type=int,default=4)
    cli.add_argument("--timeout",type=int,default=45,help="seconds per independent evaluator process")
    cli.add_argument("--strict",action="store_true",help="exit 2 on mismatches, execution errors or missing baseline coverage")
    args=cli.parse_args()
    if not 1 <= args.jobs <= 16 or args.timeout < 1:
        cli.error("jobs must be 1..16 and timeout must be positive")
    root, input_doc, api = (p.expanduser().resolve() for p in (args.suite,args.probes,args.task_api_dir))
    output=args.output.expanduser().resolve()
    if output.is_relative_to(root) or output==input_doc or output.is_relative_to(api):
        raise ValueError("Put the output outside the suite and API directory")
    if not (api/"task_api.py").is_file():
        raise ValueError("task_api.py was not found")
    tasks=load_suite(root)
    doc=read(input_doc)
    fixture_root=(input_doc.parent/doc.get("fixture_root",".")).resolve()
    probes=doc["probes"]
    if not isinstance(probes,list) or not probes:
        raise ValueError("At least one evaluator probe is required")
    check_document(probes,tasks,fixture_root)

    def execute(probe):
        return {k:probe[k] for k in ("task","id","kind","expected_score","clause","oracle")} | run_probe(
            probe,tasks[probe["task"]],fixture_root,api,args.timeout)

    with ThreadPoolExecutor(max_workers=args.jobs) as runners:
        results=list(runners.map(execute,probes))
    by_task={}
    for task_id in tasks:
        entries=[result for result in results if result["task"]==task_id]
        kinds={r["kind"] for r in entries}
        missing=sorted({"canonical_positive","semantic_negative","missing_negative","integrity_negative"}-kinds)
        by_task[task_id]={
            "revision":tasks[task_id]["revision"],"difficulty":tasks[task_id]["difficulty"],
            "probe_count":len(entries),"missing_baseline_kinds":missing,
            "outcomes":dict(Counter(entry["outcome"] for entry in entries)),
            "has_alternate_positive":"alternate_positive" in kinds,
            "adjacent_undeclared_file_mentions":tasks[task_id]["adjacent_undeclared_file_mentions"],
        }
    outcomes=dict(Counter(result["outcome"] for result in results))
    baseline_complete=all(not item["missing_baseline_kinds"] for item in by_task.values())
    ready=baseline_complete and all(result["outcome"]=="as_expected" for result in results)
    report={"suite":str(root),"task_count":len(tasks),"probe_count":len(results),
            "baseline_coverage_complete":baseline_complete,"probe_gate":"pass" if ready else "fail",
            "overall_review":"requires_task_contract_and_human_review","outcomes":outcomes,
            "by_task":by_task,"results":results}
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"probe_gate":report["probe_gate"],"tasks":len(tasks),
                      "probes":len(results),"outcomes":outcomes},ensure_ascii=False))
    return 2 if args.strict and not ready else 0


if __name__=="__main__":
    try:
        sys.exit(main())
    except (OSError,ValueError,KeyError,TypeError) as exc:
        sys.exit(f"evaluator audit failed: {exc}")
