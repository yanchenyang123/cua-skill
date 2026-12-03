#!/usr/bin/env python3
"""Audit Mac CUA suite coverage, asset reuse, and task-text similarity.

Usage:
  python audit_task_suite.py /path/to/suite --output audit.json
  python audit_task_suite.py /path/to/suite --model /path/to/local/minilm --output audit.json

Requires Python 3.11 or newer. The default audit uses token TF-IDF. A local mean-pooling sentence-embedding
model adds semantic cosine similarity and requires torch and transformers.
Materials are inventoried by format and inspected for within-format structure,
layout and content. Install pdfplumber to inspect PDFs. Unknown and legacy
formats are inventoried with an explicit coverage status. The script never
downloads a model, runs macros or executes a task.
"""
import argparse
import ast
from email import policy as email_policy
from email.parser import BytesParser
from html.parser import HTMLParser
from collections import Counter, defaultdict
import csv
import hashlib
import heapq
import itertools
import json
import math
from pathlib import Path
import posixpath
import re
import statistics
import sys
import unicodedata
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile


UNKNOWN = "(unspecified)"
SOURCE_MARKER = re.compile(r"The source files are in [^\n]*?\)\.\s*", re.IGNORECASE)
WRAPPER = re.compile(r"(?im)^\s*Original user task:\s*")
TOKEN = re.compile(r"[\u3400-\u9fff]|[^\W\d_]+|\d+(?:\.\d+)?", re.UNICODE)


def read_json(path):
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def child_path(root, relative):
    if not isinstance(relative, str) or Path(relative).is_absolute():
        raise ValueError(f"Expected a suite-relative path: {relative!r}")
    path = (root / relative).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f"File missing or outside the suite: {relative}")
    return path


def unwrap(instruction):
    return WRAPPER.split(instruction, maxsplit=1)[-1].strip()


def focus_text(instruction, metadata):
    for field in ("business_goal", "goal", "objective"):
        value = metadata.get(field)
        if isinstance(value, str) and value.strip():
            return value.strip(), f"metadata.{field}"
    first_block = re.split(r"\n\s*\n", instruction, maxsplit=1)[0].strip()
    source = SOURCE_MARKER.search(first_block)
    if source and first_block[source.end():].strip():
        return first_block[source.end():].strip(), "after_source_sentence"
    return first_block, "first_paragraph"


def normalized(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def load_tasks(root):
    entries = read_json(root / "suite.json")["tasks"]
    if not isinstance(entries, list) or not entries:
        raise ValueError("suite.json must contain a nonempty tasks list")
    seen = set()
    tasks = []
    sha_cache = {}
    assets_by_hash = {}
    protected = {root / "suite.json"}
    for entry in entries:
        task_path = child_path(root, entry)
        protected.add(task_path)
        task = read_json(task_path)
        task_id = task["id"]
        if not isinstance(task_id, str) or not task_id or task_id in seen:
            raise ValueError(f"Invalid or repeated task ID: {task_id!r}")
        seen.add(task_id)
        instruction = unwrap(task["instruction"])
        if not instruction:
            raise ValueError(f"{task_id}: empty instruction")
        metadata = task.get("metadata") or {}
        focus, focus_source = focus_text(instruction, metadata)
        apps = sorted({app["name"] for app in (task.get("requirements") or {}).get("apps", [])})
        assets = set()
        for source in task.get("inputs", []):
            path = child_path(root, source["source"])
            protected.add(path)
            if path not in sha_cache:
                with path.open("rb") as stream:
                    sha_cache[path] = hashlib.file_digest(stream, "sha256").hexdigest()
            digest = sha_cache[path]
            assets.add(digest)
            profile = assets_by_hash.get(digest)
            if profile is None:
                profile = asset_profile(path)
                assets_by_hash[digest] = profile
            profile["paths"].add(source["source"])
            profile["formats"].add(path.suffix.lower() or "(no extension)")
            if profile["columns"] is None and path.suffix.lower() in {".csv", ".tsv"}:
                profile["columns"] = asset_profile(path)["columns"]
        tasks.append({
            "id": task_id, "path": entry,
            "occupation": metadata.get("occupation") or UNKNOWN,
            "scenario": metadata.get("scenario") or UNKNOWN,
            "difficulty": metadata.get("difficulty") or UNKNOWN,
            "category": task.get("category") or UNKNOWN,
            "apps": apps, "focus_source": focus_source,
            "asset_hashes": sorted(assets),
            "output_formats": sorted({Path(output["path"]).suffix.lower() or "(no extension)"
                                      for output in task.get("outputs", [])}),
            "instruction": instruction, "focus": focus,
        })
    return tasks, assets_by_hash, protected


def groups(tasks, key):
    return dict(Counter(task[key] for task in tasks).most_common())


def asset_profile(path):
    columns = None
    if path.suffix.lower() in {".csv", ".tsv"}:
        try:
            with path.open(encoding="utf-8-sig", newline="") as stream:
                dialect = "excel-tab" if path.suffix.lower() == ".tsv" else "excel"
                header = next(csv.reader(stream, dialect=dialect), None)
                columns = [normalized(value) for value in header] if header else None
        except (UnicodeError, csv.Error):
            pass
    return {"paths": set(), "formats": set(), "columns": columns}


def jaccard(left, right):
    return len(left & right) / len(left | right) if left or right else None


def asset_diversity(tasks, profiles, top_k):
    references = Counter(sha for task in tasks for sha in task["asset_hashes"])
    task_bundles = [set(task["asset_hashes"]) for task in tasks]
    counts = Counter()
    buckets = defaultdict(list)
    for i, j in itertools.combinations(range(len(tasks)), 2):
        left, right = task_bundles[i], task_bundles[j]
        similarity = jaccard(left, right)
        if not left or not right:
            counts["pairs_with_missing_inputs"] += 1
            continue
        counts["pairs_with_declared_inputs"] += 1
        counts["overlapping_pairs"] += bool(left & right)
        counts["identical_nonempty_bundles"] += left == right
        cross = UNKNOWN not in (tasks[i]["scenario"], tasks[j]["scenario"]) and tasks[i]["scenario"] != tasks[j]["scenario"]
        if cross:
            counts["cross_scenario_comparable_pairs"] += 1
            counts["cross_scenario_overlapping_pairs"] += bool(left & right)
        buckets["all"].append(similarity)
        if cross:
            buckets["cross_scenario"].append(similarity)
        elif UNKNOWN not in (tasks[i]["scenario"], tasks[j]["scenario"]):
            buckets["within_scenario"].append(similarity)

    schemas = defaultdict(list)
    for sha, profile in profiles.items():
        if profile["columns"] is not None:
            schemas[tuple(profile["columns"])].append(sha)
    matches = []
    comparable = 0
    best = []
    for (left, left_shas), (right, right_shas) in itertools.combinations(schemas.items(), 2):
        score = jaccard(set(left), set(right))
        pair_count = len(left_shas) * len(right_shas)
        comparable += pair_count
        if score is None or score == 0:
            continue
        if score >= 0.75:
            matches.append(pair_count)
        if top_k:
            item = (score, left, right, left_shas[0], right_shas[0])
            if len(best) < top_k:
                heapq.heappush(best, item)
            elif item > best[0]:
                heapq.heapreplace(best, item)
    exact_schema_pairs = sum(len(group) * (len(group) - 1) // 2 for group in schemas.values())
    return {
        "source_formats_by_unique_content": dict(Counter(fmt for profile in profiles.values() for fmt in profile["formats"]).most_common()),
        "source_formats_by_task_reference": dict(Counter(fmt for sha, profile in profiles.items() for fmt in profile["formats"] for _ in range(references[sha])).most_common()),
        "bundle_overlap": {
            **dict.fromkeys(("pairs_with_missing_inputs", "pairs_with_declared_inputs", "overlapping_pairs",
                              "identical_nonempty_bundles", "cross_scenario_comparable_pairs", "cross_scenario_overlapping_pairs"), 0),
            **counts,
            "jaccard_scopes": {scope: summarize_scores(buckets[scope], 1.0)
                               for scope in ("all", "within_scenario", "cross_scenario")},
        },
        "delimited_table_schemas": {
            "scope": "CSV/TSV headers only; identical hashes are already deduplicated",
            "profiled_unique_files": sum(map(len, schemas.values())),
            "distinct_ordered_headers": len(schemas),
            "distinct_files_with_identical_headers_pairs": exact_schema_pairs,
            "comparable_distinct_file_pairs": comparable + exact_schema_pairs,
            "pairs_with_header_jaccard_at_least_0_75": sum(matches) + exact_schema_pairs,
            "identical_header_groups": [
                {"columns": list(header), "sha256": shas}
                for header, shas in schemas.items() if len(shas) > 1
            ],
            "top_distinct_header_pairs": [
                {"score": round(score, 6), "columns": [list(left), list(right)],
                 "paths": [min(profiles[sha]["paths"]) for sha in (a, b)]}
                for score, left, right, a, b in sorted(best, reverse=True)
            ],
        },
    }


# Bound the work per file and report sampling rather than equating absent evidence with diversity.
MAX_UNITS = 50
MAX_TEXT = 120_000
MAX_PART = 16 * 1024 * 1024
DIVISION = 8
CELL_ADDRESS = re.compile(r"^([A-Z]+)(\d+)$")
NUMERIC_VALUE = re.compile(r"(?<!\w)[+\-]?\d+(?:[.,]\d+)*(?!\w)")
PART_NAME = re.compile(r"(\d+)(?=\.xml$)")


def xml_from_bytes(data):
    if len(data) > MAX_PART:
        raise ValueError("XML part exceeds sampling limit")
    if re.search(br"<!\s*(?:DOCTYPE|ENTITY)\b", data.replace(b"\0", b""), re.I):
        raise ValueError("XML declarations with external or expanded entities are unsupported")
    return ET.fromstring(data)


def xml_part(archive, name):
    member = archive.getinfo(name)
    if member.file_size > MAX_PART:
        raise ValueError("XML part exceeds sampling limit")
    return xml_from_bytes(archive.read(member))


def local_name(node):
    return node.tag.rsplit("}", 1)[-1]


def local_nodes(node, name):
    return (child for child in node.iter() if local_name(child) == name)


def direct_node(node, name):
    return next((child for child in node if local_name(child) == name), None)


def parts_matching(archive, pattern):
    names = [name for name in archive.namelist() if re.fullmatch(pattern, name)]
    return sorted(names, key=lambda name: int(PART_NAME.search(name)[1]))


def size_band(count):
    return "0" if count == 0 else str(2 ** (count.bit_length() - 1))


def layout_bin(value, extent):
    return min(DIVISION - 1, max(0, int(float(value) * DIVISION / max(float(extent), 1))))


def placement(counter, kind, x, y, width, height, canvas_width, canvas_height):
    counter[f"kind:{kind}"] += 1
    box = tuple(layout_bin(value, extent) for value, extent in (
        (x, canvas_width), (y, canvas_height), (width, canvas_width), (height, canvas_height),
    ))
    counter[f"box:{kind}:{box}"] += 1


def make_inspection(status="profiled", detail=None):
    return {"status": status, "detail": detail, "organization": Counter(), "layout": Counter(),
            "text": [], "records": Counter(), "visual_hashes": set(), "shape_content": Counter(), "sampled": False}


def add_text(profile, value):
    if value:
        profile["text"].append(str(value)[:MAX_TEXT])


def table_profile(path, profile):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, dialect="excel-tab" if path.suffix.lower() == ".tsv" else "excel")
        rows = list(itertools.islice(reader, 2001))
    if not rows:
        return
    profile["sampled"] |= len(rows) > 2000
    header = [normalized(value) for value in rows[0]]
    profile["columns"] = header
    for column, value in enumerate(header):
        profile["organization"][f"field:{column}:{value}"] += 1
    body = rows[1:2000]
    profile["organization"][f"row_count_band:{size_band(len(body))}"] += 1
    for row in body:
        profile["organization"][f"width:{len(row)}"] += 1
        for col, value in enumerate(row):
            kind = "empty" if not value.strip() else "number" if NUMERIC_VALUE.fullmatch(value.strip()) else "text"
            profile["organization"][f"cell_type:{col}:{kind}"] += 1
    for row in body:
        add_text(profile, " ".join(value for value in row if value.strip()))
        record = tuple(normalized(value) for value in row)
        if any(record):
            profile["records"][hashlib.sha256(repr(record).encode()).hexdigest()] += 1
    if not body:
        profile["detail"] = "Header-only delimited file; no body content"


def style_fingerprints(archive):
    if "xl/styles.xml" not in archive.namelist():
        return []
    styles = xml_part(archive, "xl/styles.xml")

    def signature(node):
        return (local_name(node), sorted(node.attrib.items()), tuple(signature(child) for child in node))

    def lookup(name):
        group = direct_node(styles, name)
        return [signature(child) for child in group] if group is not None else []

    components = {key: lookup(name) for key, name in (("fontId", "fonts"), ("fillId", "fills"), ("borderId", "borders"))}
    formats = direct_node(styles, "cellXfs")
    fingerprints = []
    for style in formats if formats is not None else []:
        resolved = {}
        for key, options in components.items():
            index = int(style.get(key, "0"))
            if 0 <= index < len(options):
                resolved[key] = options[index]
        alignment = direct_node(style, "alignment")
        values = (resolved, signature(alignment) if alignment is not None else None, style.get("numFmtId", "0"))
        fingerprints.append(hashlib.sha256(repr(values).encode()).hexdigest()[:16])
    return fingerprints


def workbook_profile(archive, profile):
    workbook = xml_part(archive, "xl/workbook.xml")
    sheets = list(local_nodes(workbook, "sheet"))
    relationships = xml_part(archive, "xl/_rels/workbook.xml.rels")
    targets = {node.get("Id"): node.get("Target") for node in relationships
               if node.get("TargetMode") != "External"}
    strings = []
    if "xl/sharedStrings.xml" in archive.namelist():
        strings = ["".join(node.text or "" for node in local_nodes(item, "t"))
                   for item in local_nodes(xml_part(archive, "xl/sharedStrings.xml"), "si")]
    styles = style_fingerprints(archive)
    profile["organization"][f"sheet_count:{size_band(len(sheets))}"] += 1
    profile["sampled"] |= len(sheets) > MAX_UNITS
    for sheet in sheets[:MAX_UNITS]:
        relation = next((value for key, value in sheet.attrib.items() if key.endswith("}id")), None)
        target = targets.get(relation)
        if not target:
            continue
        part = target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join("xl", target))
        if not part.startswith("xl/worksheets/"):
            continue
        root = xml_part(archive, part)
        profile["organization"][f"sheet_role:{normalized(sheet.get('name', ''))}"] += 1
        profile["layout"]["worksheet"] += 1
        rows = list(local_nodes(root, "row"))
        profile["sampled"] |= len(rows) > 2000
        profile["organization"][f"row_count_band:{size_band(len(rows))}"] += 1
        for row_index, row in enumerate(rows[:2000]):
            cells = [cell for cell in row if local_name(cell) == "c"]
            profile["organization"][f"width:{len(cells)}"] += 1
            record = []
            for cell in cells:
                address = CELL_ADDRESS.fullmatch(cell.get("r", ""))
                col = address[1] if address else "unknown"
                kind = cell.get("t", "n")
                value = direct_node(cell, "v")
                text = (value.text or "") if value is not None else ""
                formula = direct_node(cell, "f")
                if kind == "s" and text:
                    text = strings[int(text)]
                elif kind == "inlineStr":
                    text = "".join(node.text or "" for node in local_nodes(cell, "t"))
                if text or formula is not None:
                    cell_type = "formula" if formula is not None else "text" if kind in {"s", "str", "inlineStr"} else kind
                    profile["organization"][f"cell_type:{col}:{cell_type}"] += 1
                    absolute_row = int(address[2]) if address else row_index + 1
                    position = str(absolute_row) if absolute_row < 8 else "8+"
                    profile["layout"][f"filled_grid:{col}:{position}"] += 1
                    if row_index == 0 and cell_type == "text":
                        profile["organization"][f"field:{col}:{normalized(text)}"] += 1
                    add_text(profile, text)
                    record.append((col, normalized(text or formula.text or "")))
                    if formula is not None and not text:
                        add_text(profile, formula.text)
                style = cell.get("s")
                if style and style != "0":
                    region = "header" if row_index == 0 else "body"
                    profile["layout"][f"styled_cell:{region}:{col}"] += 1
                    style_index = int(style)
                    if 0 <= style_index < len(styles):
                        profile["layout"][f"style:{region}:{col}:{styles[style_index]}"] += 1
            has_header = row_index == 0 and len(cells) > 1 and all(
                cell.get("t") in {"s", "str", "inlineStr"} for cell in cells
            )
            if record and not has_header:
                profile["records"][hashlib.sha256(repr(tuple(record)).encode()).hexdigest()] += 1
        for kind in ("mergeCell", "autoFilter", "pane", "drawing", "tablePart", "conditionalFormatting"):
            for node in local_nodes(root, kind):
                ref = node.get("ref") or node.get("topLeftCell")
                profile["layout"][f"element:{kind}"] += 1
                if ref:
                    profile["layout"][f"ref:{kind}:{ref.split(':')[0]}"] += 1
        for column in local_nodes(root, "col"):
            width = float(column.get("width", "0"))
            profile["layout"][f"column_width:{column.get('min')}:{int(width / 4)}"] += 1


def powerpoint_profile(archive, profile):
    slides = parts_matching(archive, r"ppt/slides/slide\d+\.xml")
    root = xml_part(archive, "ppt/presentation.xml")
    size = next(local_nodes(root, "sldSz"), None)
    width = int(size.get("cx", 9144000)) if size is not None else 9144000
    height = int(size.get("cy", 6858000)) if size is not None else 6858000
    profile["layout"][f"aspect:{round(width / max(height, 1), 2)}"] += 1
    profile["organization"][f"slide_count:{size_band(len(slides))}"] += 1
    profile["sampled"] |= len(slides) > MAX_UNITS
    shapes = {"sp", "pic", "graphicFrame", "cxnSp", "grpSp"}
    for name in slides[:MAX_UNITS]:
        slide = xml_part(archive, name)
        for node in slide.iter():
            kind = local_name(node)
            if kind not in shapes:
                continue
            placeholder = next(local_nodes(node, "ph"), None) if kind == "sp" else None
            if placeholder is not None:
                kind += ":" + placeholder.get("type", "body")
            profile["organization"][f"object:{kind}"] += 1
            transform = next(local_nodes(node, "xfrm"), None)
            if transform is not None:
                offset, extent = direct_node(transform, "off"), direct_node(transform, "ext")
                if offset is not None and extent is not None:
                    placement(profile["layout"], kind, offset.get("x", 0), offset.get("y", 0),
                              extent.get("cx", 0), extent.get("cy", 0), width, height)
            else:
                profile["layout"][f"unpositioned:{kind}"] += 1
        rel_name = posixpath.join(posixpath.dirname(name), "_rels", posixpath.basename(name) + ".rels")
        if rel_name in archive.namelist():
            for rel in xml_part(archive, rel_name):
                if rel.get("Type", "").endswith("/slideLayout") and rel.get("TargetMode") != "External":
                    layout_path = posixpath.normpath(posixpath.join(posixpath.dirname(name), rel.get("Target", "")))
                    if layout_path.startswith("ppt/slideLayouts/") and layout_path in archive.namelist():
                        layout_root = xml_part(archive, layout_path)
                        profile["layout"][f"slide_layout:{layout_root.get('type') or local_name(layout_root)}"] += 1
        for paragraph in local_nodes(slide, "p"):
            add_text(profile, "".join(node.text or "" for node in local_nodes(paragraph, "t")))
    media = [name for name in archive.namelist() if name.startswith("ppt/media/") and not name.endswith("/")]
    profile["sampled"] |= len(media) > MAX_UNITS
    for name in media[:MAX_UNITS]:
        member = archive.getinfo(name)
        if member.file_size <= MAX_PART:
            profile["visual_hashes"].add(hashlib.sha256(archive.read(member)).hexdigest())
        else:
            profile["sampled"] = True


def pdf_profile(path, profile):
    try:
        import pdfplumber
    except ImportError:
        profile.update(status="unavailable", detail="Install pdfplumber to inspect PDF text and page layout")
        return
    with pdfplumber.open(path) as pdf:
        profile["organization"][f"page_count:{size_band(len(pdf.pages))}"] += 1
        profile["sampled"] |= len(pdf.pages) > MAX_UNITS
        for page in pdf.pages[:MAX_UNITS]:
            profile["layout"][f"page_aspect:{round(page.width / max(page.height, 1), 2)}"] += 1
            font_bands = {int(float(char.get("size", 0)) / 2) for char in page.chars[:4000]}
            for band in font_bands:
                profile["layout"][f"font_size:{band}"] += 1
            words = page.extract_words()
            profile["sampled"] |= len(words) > 4000
            for word in words[:4000]:
                placement(profile["layout"], "word", word["x0"], word["top"],
                          word["x1"] - word["x0"], word["bottom"] - word["top"], page.width, page.height)
            for name in ("images", "rects", "lines", "curves"):
                objects = page.objects.get(name.rstrip("s"), [])
                profile["organization"][f"{name}:{size_band(len(objects))}"] += 1
                for item in objects[:2000]:
                    placement(profile["layout"], name, item.get("x0", 0), item.get("top", 0),
                              item.get("width", 0), item.get("height", 0), page.width, page.height)
                    if name == "images" and item.get("stream") is not None:
                        data = item["stream"].get_rawdata()
                        if isinstance(data, bytes) and len(data) <= MAX_PART:
                            profile["visual_hashes"].add(hashlib.sha256(data).hexdigest())
                profile["sampled"] |= len(objects) > 2000
            add_text(profile, page.extract_text())
            page.close()
    if not profile["text"]:
        profile["detail"] = "No extractable PDF text; OCR was not run"


def svg_profile(path, profile):
    with path.open("rb") as stream:
        root = xml_from_bytes(stream.read(MAX_PART + 1))
    if local_name(root) != "svg":
        raise ValueError("Expected an SVG root element")
    viewbox = [float(value) for value in re.findall(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", root.get("viewBox", ""))]
    if len(viewbox) != 4:
        viewbox = [0, 0, 100, 100]
        for index, name in ((2, "width"), (3, "height")):
            match = re.fullmatch(r"([\d.]+)(?:px)?", root.get(name, ""))
            if match:
                viewbox[index] = float(match[1])
    xmin, ymin, width, height = viewbox
    profile["layout"][f"aspect:{round(width / max(height, 1), 2)}"] += 1
    nodes = list(root.iter())
    profile["sampled"] |= len(nodes) > 20_000
    shape_tags = {"path", "rect", "circle", "ellipse", "line", "polygon", "polyline", "image", "text", "use"}
    for node in nodes[:20_000]:
        tag = local_name(node)
        profile["organization"][f"element:{tag}"] += 1
        if tag in {"text", "title", "desc"}:
            add_text(profile, " ".join(node.itertext()))
        if tag not in shape_tags:
            continue
        keys = {"d", "x", "y", "cx", "cy", "x1", "y1", "x2", "y2", "width", "height", "rx", "ry", "r",
                "points", "transform", "fill", "stroke", "stroke-width", "style"}
        attrs = sorted((key, " ".join(value.split())) for key, value in node.attrib.items() if key in keys)
        if tag != "text" and attrs:
            digest = hashlib.sha256(repr((tag, attrs)).encode()).hexdigest()
            profile["shape_content"][digest] += 1
        command = re.sub(r"[^MmZzLlHhVvCcSsQqTtAa]", "", node.get("d", ""))
        profile["layout"][f"shape:{tag}:{size_band(len(command))}"] += 1
        x = node.get("x", node.get("cx", node.get("x1", "0")))
        y = node.get("y", node.get("cy", node.get("y1", "0")))
        shift = re.search(r"translate\(\s*([+-]?[\d.]+)(?:[ ,]+([+-]?[\d.]+))?", node.get("transform", ""))
        if tag == "path":
            start = re.match(r"[Mm]\s*([+-]?[\d.]+)[ ,]+([+-]?[\d.]+)", node.get("d", "").strip())
            if start:
                x, y = start.groups()
        try:
            offset_x = float(shift[1]) if shift else 0
            offset_y = float(shift[2] or 0) if shift else 0
            placement(profile["layout"], tag, float(x) + offset_x - xmin, float(y) + offset_y - ymin,
                      node.get("width", node.get("r", 0)), node.get("height", node.get("r", 0)), width, height)
        except (ValueError, OverflowError):
            pass
        if tag == "image":
            href = next((val for key, val in node.attrib.items() if key.rsplit("}", 1)[-1] == "href"), "")
            if href.startswith("data:"):
                profile["visual_hashes"].add(hashlib.sha256(href.encode()).hexdigest())


class EvidenceHTMLParser(HTMLParser):
    excluded = {"style", "script", "template", "head"}

    def __init__(self, profile):
        super().__init__(convert_charrefs=True)
        self.profile = profile
        self.excluded_stack = []

    def handle_starttag(self, kind, attrs):
        if kind in self.excluded:
            self.excluded_stack.append(kind)
        if not self.excluded_stack:
            self.profile["organization"][f"html:{kind}"] += 1
            role = dict(attrs).get("role")
            if role:
                self.profile["organization"][f"role:{role}"] += 1

    def handle_endtag(self, kind):
        if self.excluded_stack and kind == self.excluded_stack[-1]:
            self.excluded_stack.pop()

    def handle_data(self, text):
        if not self.excluded_stack:
            add_text(self.profile, text.strip())


def bounded_text(path, profile):
    with path.open(encoding="utf-8-sig") as stream:
        raw = stream.read(MAX_TEXT + 1)
    profile["sampled"] |= len(raw) > MAX_TEXT
    return raw[:MAX_TEXT]


def profile_technical(path, profile, extension):
    raw = bounded_text(path, profile)
    add_text(profile, raw)
    organization = profile["organization"]
    if extension == ".json":
        if profile["sampled"]:
            profile["detail"] = "JSON shape omitted because the input exceeds the text bound"
            return
        def describe(value, location, depth=0):
            if depth > 30:
                profile["sampled"] = True
                return
            organization[f"type:{location}:{type(value).__name__}"] += 1
            if isinstance(value, dict):
                for key, child in value.items():
                    describe(child, f"{location}.{key}", depth + 1)
            elif isinstance(value, list):
                for child in value[:2000]:
                    describe(child, location + "[]", depth + 1)
                profile["sampled"] |= len(value) > 2000
        describe(json.loads(raw), "$")
    elif extension == ".py" and not profile["sampled"]:
        try:
            organization.update(f"python:{type(node).__name__}" for node in ast.walk(ast.parse(raw)))
        except SyntaxError:
            profile["detail"] = "Python text read; syntax tree could not be parsed"
    elif extension == ".ics":
        for line in raw.splitlines():
            attr = line.partition(":")[0].split(";",1)[0].upper()
            if re.fullmatch(r"[A-Z-]+", attr):
                organization[f"calendar:{attr}"] += 1
    elif extension in {".srt",".vtt"}:
        pieces = re.split(r"\n\s*\n", raw.replace("\r\n","\n"))
        organization[f"cue_count:{size_band(sum('-->' in cue for cue in pieces))}"] += 1
        for piece in pieces:
            lines=piece.splitlines()
            for at,line in enumerate(lines):
                if "-->" in line:
                    organization[f"cue_text_lines:{len(lines)-at-1}"] += 1
                    break


def profile_message(path, profile):
    with path.open("rb") as stream:
        payload=stream.read(MAX_TEXT+1)
    profile["sampled"] |= len(payload)>MAX_TEXT
    message = BytesParser(policy=email_policy.default).parsebytes(payload[:MAX_TEXT])
    add_text(profile, message.get("subject"))
    for part in message.walk():
        profile["organization"][f"mime:{part.get_content_type()}"] += 1
        if part.is_attachment():
            profile["organization"]["attachment"] += 1
        elif part.get_content_maintype()=="text" and not part.is_multipart():
            add_text(profile,part.get_content())


def profile_raster(path, profile):
    try:
        from PIL import Image
    except ImportError:
        profile.update(status="unavailable",detail="Install Pillow to inspect raster images")
        return
    with Image.open(path) as image:
        width,height=image.size
        if width*height>20_000_000:
            profile.update(status="inventory_only",detail="Raster pixel count exceeds the bound")
            return
        profile["organization"][f"raster_mode:{image.mode}"]+=1
        profile["layout"][f"aspect:{round(width/max(height,1),2)}"]+=1
        tile=image.convert("RGBA").resize((8,8))
        pixels = list(tile.get_flattened_data()) if hasattr(tile, "get_flattened_data") else list(tile.getdata())
        for index,(r,g,b,a) in enumerate(pixels):
            if a>15:
                profile["layout"][f"occupied:{index}"]+=1
            profile["shape_content"][f"tile:{index}:{r//32}:{g//32}:{b//32}:{a//32}"]+=1
            for offset in ([1] if index % 8 < 7 else []) + ([8] if index < 56 else []):
                adjacent = pixels[index + offset]
                if sum(abs(c-d) for c,d in zip((r,g,b,a),adjacent)) >= 80:
                    profile["layout"][f"edge:{index}:{offset}"] += 1


def inspect_material(path):
    profile = make_inspection()
    extension = path.suffix.lower()
    try:
        if extension in {".csv", ".tsv"}:
            table_profile(path, profile)
        elif extension in {".xlsx", ".xlsm", ".pptx", ".pptm"}:
            with ZipFile(path) as archive:
                if extension in {".xlsx", ".xlsm"}:
                    workbook_profile(archive, profile)
                else:
                    powerpoint_profile(archive, profile)
        elif extension == ".pdf":
            pdf_profile(path, profile)
        elif extension == ".svg":
            svg_profile(path, profile)
        elif extension in {".html",".htm"}:
            EvidenceHTMLParser(profile).feed(bounded_text(path,profile))
        elif extension == ".eml":
            profile_message(path,profile)
        elif extension in {".json",".py",".srt",".vtt",".ics"}:
            profile_technical(path,profile,extension)
        elif extension in {".png",".jpg",".jpeg",".gif",".tif",".tiff",".webp"}:
            profile_raster(path,profile)
        elif extension in {".txt", ".md"}:
            raw_text = bounded_text(path, profile)
            lines = raw_text.splitlines()
            paragraphs = re.split(r"\n\s*\n", raw_text.strip())
            profile["organization"][f"paragraph_count:{size_band(len(paragraphs))}"] += 1
            for index, line in enumerate(lines[:2000]):
                if not line.strip():
                    continue
                marks = ",".join(sorted(set(re.findall(r"[#:;?•%×=]", line))))
                count = size_band(len(line.split()))
                profile["organization"][f"text_line_band:{min(index,4)}:{count}:{marks}"] += 1
                if re.match(r"\s*(?:[#*-] |\d+[.)] )", line):
                    profile["organization"]["structured_line_prefix"] += 1
            add_text(profile, raw_text)
        else:
            profile.update(status="inventory_only", detail="The format has no structured content parser in this script")
    except (ValueError, OSError, SyntaxError, RuntimeError, IndexError, KeyError, LookupError, TypeError, OverflowError, ET.ParseError, BadZipFile, csv.Error) as exc:
        profile.update(status="error", detail=f"{type(exc).__name__}: {str(exc)[:160]}")
    except Exception as exc:
        if extension != ".pdf":
            raise
        profile.update(status="error", detail=f"PDF parser {type(exc).__name__}: {str(exc)[:160]}")
    text = "\n".join(profile["text"])
    profile["sampled"] |= len(text) > MAX_TEXT
    profile["text"] = text[:MAX_TEXT]
    return profile


def weighted_overlap(left, right):
    keys = left.keys() | right.keys()
    return sum(min(left.get(key, 0), right.get(key, 0)) for key in keys) / sum(
        max(left.get(key, 0), right.get(key, 0)) for key in keys
    )


def feature_signature(features):
    return hashlib.sha256(repr(sorted(features.items())).encode()).hexdigest()


def compare_material_channel(items, values, cosine, threshold, top_k):
    present = [(item, value) for item, value in zip(items, values) if value]
    scores = []
    best = []
    for i, j in itertools.combinations(range(len(present)), 2):
        score = max(0.0, min(1.0, cosine(present[i][1], present[j][1])))
        scores.append(score)
        item = (score, i, j)
        if top_k and score > 0:
            if len(best) < top_k:
                heapq.heappush(best, item)
            elif item > best[0]:
                heapq.heapreplace(best, item)
    return {
        "threshold": threshold,
        "files_with_evidence": len(present),
        "files_without_evidence": len(items) - len(present),
        **summarize_scores(scores, threshold),
        "top_pairs": [
            {"score": round(score, 6),
             "paths": [present[n][0]["path"] for n in (i, j)],
             "sha256": [present[n][0]["sha256"] for n in (i, j)]}
            for score, i, j in sorted(best, reverse=True)
        ],
    }


def material_summary(profile, sha, path):
    text = normalized(profile["text"])
    return {
        "sha256": sha, "path": path, "status": profile["status"], "detail": profile["detail"],
        "sampled": profile["sampled"],
        "organization_fingerprint": feature_signature(profile["organization"]) if profile["organization"] else None,
        "layout_fingerprint": feature_signature(profile["layout"]) if profile["layout"] else None,
        "text_fingerprint": hashlib.sha256(text.encode()).hexdigest() if text else None,
        "text_characters_in_sample": len(text),
        "visual_objects": len(profile["visual_hashes"]),
        "svg_shapes_with_geometry_or_styles": sum(profile["shape_content"].values()) if Path(path).suffix.lower() == ".svg" else 0,
        "raster_tiles": sum(profile["shape_content"].values()) if Path(path).suffix.lower() != ".svg" else 0,
    }


def within_format_materials(root, profiles, top_k, form_threshold, content_threshold):
    by_extension = defaultdict(dict)
    for sha, record in profiles.items():
        for path in sorted(record["paths"]):
            extension = Path(path).suffix.lower() or "(no extension)"
            by_extension[extension].setdefault(sha, path)
    result = {}
    cross_format_text = []
    for extension, entries in sorted(by_extension.items()):
        extracted = [inspect_material(child_path(root, path)) for path in entries.values()]
        items = [material_summary(profile, sha, path) for (sha, path), profile in zip(entries.items(), extracted)]
        profiled = [profile for profile in extracted if profile["status"] == "profiled"]
        for key in ("organization", "layout", "text", "records", "shape_content", "visual_hashes"):
            empty = "" if key == "text" else set() if key == "visual_hashes" else Counter()
            for profile in extracted:
                if profile["status"] != "profiled":
                    profile[key] = empty
        text = [profile["text"] for profile in extracted]
        cross_format_text.extend((extension, item, value) for item, value in zip(items, text) if value)
        text_vectors = tfidf(text)
        number_values = [Counter(NUMERIC_VALUE.findall(normalized(value))) for value in text]
        result[extension] = {
            "unique_files": len(items),
            "inspection_status": dict(Counter(row["status"] for row in items)),
            "sampled_files": sum(row["sampled"] for row in items),
            "distinct_organization_fingerprints": len({feature_signature(p["organization"]) for p in profiled if p["organization"]}),
            "distinct_layout_fingerprints": len({feature_signature(p["layout"]) for p in profiled if p["layout"]}),
            "distinct_text_fingerprints": len({row["text_fingerprint"] for row in items if row["status"] == "profiled" and row["text_fingerprint"]}),
            "organization_similarity": compare_material_channel(
                items, [p["organization"] for p in extracted], weighted_overlap, form_threshold, top_k),
            "layout_similarity": compare_material_channel(
                items, [p["layout"] for p in extracted], weighted_overlap, form_threshold, top_k),
            "text_value_similarity": compare_material_channel(
                items, text_vectors, sparse_cosine, content_threshold, top_k),
            "structured_record_overlap": compare_material_channel(
                items, [p["records"] for p in extracted], weighted_overlap, content_threshold, top_k),
            "numeric_value_similarity": compare_material_channel(
                items, number_values, weighted_overlap, content_threshold, top_k),
            "embedded_media_overlap": compare_material_channel(
                items, [p["visual_hashes"] for p in extracted], jaccard, content_threshold, top_k),
            "svg_geometry_and_style_similarity": compare_material_channel(
                items, [p["shape_content"] if extension == ".svg" else {} for p in extracted], weighted_overlap, content_threshold, top_k),
            "raster_tile_similarity": compare_material_channel(
                items, [p["shape_content"] if extension != ".svg" else {} for p in extracted], weighted_overlap, content_threshold, top_k),
            "files": items,
        }
    return result, compare_cross_format(cross_format_text, content_threshold, top_k)


def compare_cross_format(samples, threshold, top_k):
    vectors = tfidf([text for _, _, text in samples])
    scores = []
    best = []
    for i, j in itertools.combinations(range(len(samples)), 2):
        left, right = samples[i], samples[j]
        if left[0] == right[0] or left[1]["sha256"] == right[1]["sha256"] or not vectors[i] or not vectors[j]:
            continue
        score = min(1.0, sparse_cosine(vectors[i], vectors[j]))
        scores.append(score)
        entry = (score, i, j)
        if top_k and score > 0:
            if len(best) < top_k:
                heapq.heappush(best, entry)
            elif entry > best[0]:
                heapq.heapreplace(best, entry)
    return {
        "threshold": threshold, **summarize_scores(scores, threshold),
        "top_pairs": [
            {"score": round(score, 6), "formats": [samples[k][0] for k in (i, j)],
             "paths": [samples[k][1]["path"] for k in (i, j)]}
            for score, i, j in sorted(best, reverse=True)
        ],
    }


def coverage(tasks):
    occupation_scenes = defaultdict(Counter)
    asset_index = defaultdict(list)
    app_index = Counter()
    for task in tasks:
        occupation_scenes[task["occupation"]][task["scenario"]] += 1
        app_index[" + ".join(task["apps"]) or UNKNOWN] += 1
        for digest in task["asset_hashes"]:
            asset_index[digest].append(task["id"])
    reused = {sha: ids for sha, ids in asset_index.items() if len(ids) > 1}
    same_bundle = Counter(tuple(task["asset_hashes"]) for task in tasks if task["asset_hashes"])
    return {
        "task_count": len(tasks),
        "by_category": groups(tasks, "category"),
        "by_occupation": groups(tasks, "occupation"),
        "by_scenario": groups(tasks, "scenario"),
        "occupation_scenarios": {k: dict(v) for k, v in occupation_scenes.items()},
        "by_difficulty": groups(tasks, "difficulty"),
        "by_app_combination": dict(app_index.most_common()),
        "by_output_format": dict(Counter(fmt for task in tasks for fmt in task["output_formats"]).most_common()),
        "by_focus_extraction": groups(tasks, "focus_source"),
        "missing_metadata": {key: sum(task[key] == UNKNOWN for task in tasks)
                             for key in ("occupation", "scenario", "difficulty")},
        "assets": {
            "unique_content_hashes": len(asset_index),
            "reused_content_hashes": len(reused),
            "declared_task_asset_relationships": sum(len(ids) for ids in asset_index.values()),
            "distinct_nonempty_bundles": len(same_bundle),
            "largest_identical_bundle_task_counts": sorted(same_bundle.values(), reverse=True)[:10],
            "top_reused": [{"sha256": sha, "count": len(ids), "task_ids": ids}
                           for sha, ids in sorted(reused.items(), key=lambda item: (-len(item[1]), item[0]))[:10]],
        },
    }


def tfidf(texts):
    docs = [Counter(TOKEN.findall(normalized(text))) for text in texts]
    frequency = Counter(term for doc in docs for term in doc)
    vectors = []
    for doc in docs:
        weights = {term: (1 + math.log(count)) * (1 + math.log((1 + len(docs)) / (1 + frequency[term])))
                   for term, count in doc.items()}
        norm = math.sqrt(sum(value * value for value in weights.values()))
        vectors.append({term: value / norm for term, value in weights.items()} if norm else {})
    return vectors


def sparse_cosine(left, right):
    if len(left) > len(right):
        left, right = right, left
    return sum(weight * right.get(term, 0.0) for term, weight in left.items())


def load_encoder(model_path):
    if not model_path.is_dir():
        raise ValueError(f"Local embedding model directory does not exist: {model_path}")
    try:
        import torch
        from transformers import AutoModel, AutoTokenizer
    except ImportError as exc:
        raise ValueError(f"--model could not load torch or transformers: {exc}") from exc
    tokenizer = AutoTokenizer.from_pretrained(str(model_path), local_files_only=True, trust_remote_code=False)
    model = AutoModel.from_pretrained(
        str(model_path), local_files_only=True, trust_remote_code=False, use_safetensors=True
    ).to("cpu").eval()
    sentence_config = model_path / "sentence_bert_config.json"
    pooling_config = model_path / "1_Pooling" / "config.json"
    if pooling_config.exists():
        pooling = read_json(pooling_config)
        active = {key for key, enabled in pooling.items() if key.startswith("pooling_mode_") and enabled}
        if active != {"pooling_mode_mean_tokens"}:
            raise ValueError("This backend expects mean-token pooling. Supply embeddings for other pooling methods.")
    if sentence_config.exists():
        model_limit = read_json(sentence_config).get("max_seq_length")
    else:
        model_limit = None
    limit = min(tokenizer.model_max_length, getattr(model.config, "max_position_embeddings", 512), model_limit or 512)
    if not isinstance(limit, int) or limit < 1:
        raise ValueError("Invalid model token limit")

    def encode(texts):
        vectors = []
        truncated = 0
        with torch.inference_mode():
            for start in range(0, len(texts), 16):
                batch = texts[start:start + 16]
                lengths = tokenizer(batch, truncation=False, return_length=True, verbose=False)["length"]
                truncated += sum(length > limit for length in lengths)
                tokens = tokenizer(batch, padding=True, truncation=True, max_length=limit, return_tensors="pt")
                hidden = model(**tokens).last_hidden_state
                mask = tokens["attention_mask"].unsqueeze(-1)
                pooled = (hidden * mask).sum(dim=1) / mask.sum(dim=1).clamp_min(1)
                vectors.extend(torch.nn.functional.normalize(pooled, p=2, dim=1).tolist())
        return vectors, truncated

    return encode, limit


def dense_cosine(left, right):
    return math.fsum(a * b for a, b in zip(left, right))


def supplied_vectors(path, views, tasks):
    document = read_json(path)
    result = {}
    task_ids = {task["id"] for task in tasks}
    for view in views:
        vectors = document.get(view)
        if not isinstance(vectors, dict) or set(vectors) != task_ids:
            raise ValueError(f"Embeddings for {view} must map exactly the suite task IDs to vectors")
        dimension = None
        normalized_vectors = []
        for task in tasks:
            vector = vectors[task["id"]]
            if not isinstance(vector, list) or not vector or any(
                type(value) not in (int, float) or not math.isfinite(value) for value in vector
            ):
                raise ValueError(f"Invalid vector for {task['id']} in {view}")
            if dimension is None:
                dimension = len(vector)
            norm = math.hypot(*vector)
            if len(vector) != dimension or not math.isfinite(norm) or norm == 0:
                raise ValueError(f"Incompatible embedding dimension or norm for {task['id']} in {view}")
            normalized_vectors.append([value / norm for value in vector])
        result[view] = normalized_vectors
    return result


def summarize_scores(scores, threshold):
    if not scores:
        return {"pair_count": 0, "flagged_pairs": 0}
    sorted_scores = sorted(scores)

    def quantile(percent):
        index = (len(sorted_scores) - 1) * percent
        low = int(index)
        high = min(low + 1, len(sorted_scores) - 1)
        return round(sorted_scores[low] + (index - low) * (sorted_scores[high] - sorted_scores[low]), 6)

    flags = sum(score >= threshold for score in scores)
    return {
        "pair_count": len(scores), "mean": round(statistics.fmean(scores), 6),
        "p50": quantile(0.50), "p90": quantile(0.90), "p95": quantile(0.95),
        "p99": quantile(0.99), "max": round(sorted_scores[-1], 6),
        "flagged_pairs": flags, "flagged_fraction": round(flags / len(scores), 6),
    }


def compare(tasks, view, vectors, cosine, threshold, top_k):
    scores = defaultdict(list)
    best_pairs = defaultdict(list)
    flagged_tasks = set()
    for i, j in itertools.combinations(range(len(tasks)), 2):
        left, right = tasks[i], tasks[j]
        score = max(-1.0, min(1.0, cosine(vectors[i], vectors[j])))
        different = left["scenario"] != right["scenario"]
        if UNKNOWN in (left["scenario"], right["scenario"]):
            scenario = "scenario_unspecified"
        else:
            scenario = "cross_scenario" if different else "within_scenario"
        for scope in ("all", scenario):
            scores[scope].append(score)
            if top_k:
                pair = (score, i, j)
                heap = best_pairs[scope]
                if len(heap) < top_k:
                    heapq.heappush(heap, pair)
                elif pair > heap[0]:
                    heapq.heapreplace(heap, pair)
        if score >= threshold:
            flagged_tasks.update((left["id"], right["id"]))
    return {
        "threshold": threshold,
        "flagged_task_count": len(flagged_tasks),
        "scopes": {
            scope: {
                **summarize_scores(scores[scope], threshold),
                "top_pairs": [
                    {"score": round(score, 6), "ids": [tasks[i]["id"], tasks[j]["id"]],
                     "scenarios": [tasks[i]["scenario"], tasks[j]["scenario"]],
                     "asset_bundle_jaccard": jaccard(set(tasks[i]["asset_hashes"]), set(tasks[j]["asset_hashes"])),
                     "text": [tasks[i][view], tasks[j][view]]}
                    for score, i, j in sorted(best_pairs[scope], reverse=True)
                ],
            }
            for scope in ("all", "within_scenario", "cross_scenario", "scenario_unspecified")
        },
    }


def exact_duplicates(tasks, view):
    buckets = defaultdict(list)
    for task in tasks:
        buckets[normalized(task[view])].append(task["id"])
    return [ids for ids in buckets.values() if len(ids) > 1]


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("suite", type=Path, help="directory containing suite.json, or suite.json itself")
    parser.add_argument("--output", type=Path, help="write JSON to this path (default: stdout)")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--model", type=Path, help="local Hugging Face mean-pooling model with safetensors weights")
    source.add_argument("--embeddings", type=Path, help="JSON with focus and/or instruction maps of task IDs to vectors")
    parser.add_argument("--view", choices=("both", "focus", "instruction"), default="both")
    parser.add_argument("--threshold", type=float, default=0.85, help="semantic cosine review threshold")
    parser.add_argument("--lexical-threshold", type=float, default=0.80, help="TF-IDF cosine review threshold")
    parser.add_argument("--asset-form-threshold", type=float, default=0.85,
                        help="within-format organization/layout review threshold")
    parser.add_argument("--asset-content-threshold", type=float, default=0.85,
                        help="within-format content review threshold")
    parser.add_argument("--require-asset-format", action="append", default=[], metavar="EXT",
                        help="fail if a requested input extension is absent; repeat for multiple formats")
    parser.add_argument("--min-asset-formats", type=int, help="minimum distinct input formats")
    parser.add_argument("--max-dominant-format-share", type=float, help="maximum share of the most common input format by unique content")
    parser.add_argument("--max-identical-bundle-tasks", type=int, help="maximum tasks allowed to share one exact nonempty asset bundle")
    parser.add_argument("--min-profiled-asset-share", type=float, help="minimum share of unique files successfully inspected")
    parser.add_argument("--max-asset-form-similar-share", type=float,
                        help="maximum flagged-pair share for each comparable format's organization and layout channels")
    parser.add_argument("--max-asset-content-similar-share", type=float,
                        help="maximum flagged-pair share for each comparable format's text, row, media and SVG content channels")
    parser.add_argument("--top-k", type=int, default=10, help="highest-scoring pairs to retain per scope")
    args = parser.parse_args()
    thresholds = (
        args.threshold, args.lexical_threshold, args.asset_form_threshold, args.asset_content_threshold,
        args.max_dominant_format_share, args.min_profiled_asset_share,
        args.max_asset_form_similar_share, args.max_asset_content_similar_share,
    )
    if args.top_k < 0 or not all(0 <= threshold <= 1 for threshold in thresholds if threshold is not None):
        parser.error("thresholds must be between 0 and 1 and --top-k cannot be negative")
    if any(value is not None and value < 1 for value in (args.min_asset_formats, args.max_identical_bundle_tasks)):
        parser.error("format and bundle limits must be positive integers")
    return args


def diversity_gate(args, coverage_report, assets):
    checks = []

    def check(name, actual, operator, limit):
        if limit is None:
            return
        passed = None if actual is None else actual >= limit if operator == ">=" else actual <= limit
        checks.append({"name": name, "actual": actual, "operator": operator, "limit": limit,
                       "status": "insufficient_evidence" if passed is None else "passed" if passed else "failed"})

    formats = assets["source_formats_by_unique_content"]
    check("distinct_input_formats", len(formats), ">=", args.min_asset_formats)
    for requested in args.require_asset_format:
        suffix = "." + requested.strip().lower().lstrip(".")
        check(f"required_input_format:{suffix}", formats.get(suffix, 0), ">=", 1)
    dominant = max(formats.values()) / sum(formats.values()) if formats else None
    check("dominant_input_format_share", dominant, "<=", args.max_dominant_format_share)
    bundles = coverage_report["assets"]["largest_identical_bundle_task_counts"]
    check("largest_exact_input_bundle_task_count", max(bundles) if bundles else None, "<=", args.max_identical_bundle_tasks)
    items = [row for group in assets["within_format"].values() for row in group["files"]]
    if items:
        profiled = len({row["sha256"] for row in items if row["status"] == "profiled"})
        profiled_share = profiled / len({row["sha256"] for row in items})
    else:
        profiled_share = None
    check("profiled_unique_input_share", profiled_share, ">=", args.min_profiled_asset_share)

    def similarity_checks(channels, limit, label):
        if limit is None:
            return
        evidence = False
        for extension, group in assets["within_format"].items():
            values = [(channel, group[channel]) for channel in channels if group[channel]["pair_count"]]
            for channel, summary in values:
                evidence = True
                share = summary["flagged_pairs"] / summary["pair_count"]
                check(f"{extension}:{channel}:flagged_pair_share", share, "<=", limit)
            if not values and group["unique_files"] > 1:
                check(f"{extension}:{label}:no_comparable_pairs", None, "<=", limit)
        if not evidence and not any(c["name"].endswith(f":{label}:no_comparable_pairs") for c in checks):
            check(f"{label}:no_comparable_pairs", None, "<=", limit)

    similarity_checks(("organization_similarity", "layout_similarity"), args.max_asset_form_similar_share, "form")
    similarity_checks(("text_value_similarity", "structured_record_overlap", "embedded_media_overlap",
                       "svg_geometry_and_style_similarity", "raster_tile_similarity"), args.max_asset_content_similar_share, "content")
    return {"status": "not_configured" if not checks else
            "passed" if all(item["status"] == "passed" for item in checks) else "failed", "checks": checks}


def main():
    args = parse_args()
    root = args.suite.parent if args.suite.name == "suite.json" else args.suite
    root = root.expanduser().resolve()
    tasks, profiles, protected = load_tasks(root)
    if args.output and args.output.resolve() in protected:
        raise ValueError("The output path would overwrite an audited suite file")
    views = ("focus", "instruction") if args.view == "both" else (args.view,)
    report = {"suite": str(root), "coverage": coverage(tasks), "asset_diversity": asset_diversity(tasks, profiles, args.top_k), "similarity": {}, "tasks": tasks}
    within_format, cross_format_content = within_format_materials(
        root, profiles, args.top_k, args.asset_form_threshold, args.asset_content_threshold
    )
    report["asset_diversity"]["within_format"] = within_format
    report["asset_diversity"]["cross_format_text_value_similarity"] = cross_format_content
    report["asset_diversity"]["method"] = {
        "format": "filename extension; unique contents deduplicated by SHA-256",
        "organization_and_layout": "weighted Jaccard of format-specific feature counts",
        "text_and_values": "TF-IDF cosine of extractable text and values",
        "numbers": "weighted Jaccard of extracted numeric tokens; units are not inferred",
        "structured_records": "weighted Jaccard of ordered cell/value records in CSV, TSV and Excel",
        "embedded_media": "Jaccard of exact embedded media fingerprints; not perceptual image similarity",
        "raster_tiles": "weighted overlap of quantized RGBA values on an 8 by 8 grid; not pixel identity",
        "svg_geometry_and_style": "weighted Jaccard of explicit SVG geometry and style fingerprints",
        "inspection_limits": "Bounded sampling; no OCR, rendered-page similarity, macro execution, or evaluation of external references",
    }
    report["asset_diversity"]["gate"] = diversity_gate(args, report["coverage"], report["asset_diversity"])
    report["embedding_backend"] = None
    encode = embeddings = None
    if args.model:
        model = args.model.expanduser().resolve()
        encode, max_tokens = load_encoder(model)
        report["embedding_backend"] = {"method": "local_mean_pooling", "model": str(model), "max_tokens": max_tokens}
    elif args.embeddings:
        embeddings = supplied_vectors(args.embeddings, views, tasks)
        report["embedding_backend"] = {"method": "supplied_vectors", "path": str(args.embeddings.resolve())}
    for view in views:
        texts = [task[view] for task in tasks]
        result = {"exact_duplicate_groups": exact_duplicates(tasks, view)}
        result["tfidf_cosine"] = compare(tasks, view, tfidf(texts), sparse_cosine, args.lexical_threshold, args.top_k)
        if encode is not None or embeddings is not None:
            vectors, truncated = encode(texts) if encode is not None else (embeddings[view], None)
            result["embedding_cosine"] = {
                "dimension": len(vectors[0]), "texts_truncated": truncated,
                **compare(tasks, view, vectors, dense_cosine, args.threshold, args.top_k),
            }
        report["similarity"][view] = result
    output = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")
    return 2 if report["asset_diversity"]["gate"]["status"] == "failed" else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, KeyError, TypeError, ValueError, ImportError, RuntimeError) as exc:
        sys.exit(f"audit failed: {exc}")
