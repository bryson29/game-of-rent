"""List every visitor-visible sentence that changed between the site before handoff 05 (a copy of the files is in handoff/before_05/) and now.

Visible text is taken from assets/questions.json, assets/how_this_works.md and the text of the strings in the Python files that draw the
site (views/, site_lib.py, charts.py, factors.py). A sentence that is no longer there is paired with the closest new sentence (when they
are alike) to show before and after; the rest are listed as removed or as new. Used by scripts/write_report_05.py.

  .venv/bin/python -I -B scripts/proofreading_changes.py
"""
import ast
import difflib
import json
import re
import sys
from pathlib import Path

C = Path(__file__).resolve().parent.parent
OLD = C / "handoff" / "before_05"

PY_FILES = ["views/welcome.py", "views/questions.py", "views/results.py", "views/shared.py", "views/tab_ranking.py", "views/tab_compare.py",
            "views/tab_map.py", "views/tab_how.py", "site_lib.py", "charts.py", "factors.py", "app_common.py", "app.py"]


def py_strings(path: Path) -> set:
    if not path.exists():
        return set()
    tree = ast.parse(path.read_text(encoding="utf-8"))
    doc_ids = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body and isinstance(node.body[0], ast.Expr) and isinstance(getattr(node.body[0], "value", None), ast.Constant):
            doc_ids.add(id(node.body[0].value))
    out = set()
    for node in ast.walk(tree):
        s = None
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in doc_ids:
            s = node.value
        elif isinstance(node, ast.JoinedStr):
            s = "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in node.values)
        if s is None:
            continue
        s = " ".join(s.split())
        if len(s) < 12 or " " not in s or re.search(r"==|\(\)|^[.#<]|\[data-|[{};]{2}|^https?:|\.(csv|json|md|geojson|svg)$|^\w+\|\w+$|^%\{|<extra>", s):
            continue
        if re.match(r"^[a-z_]+( [a-z_]+)*$", s) and not s.endswith("."):
            continue
        out.add(s)
    return out


def json_strings(path: Path) -> set:
    out = set()

    def walk(o, key=""):
        if isinstance(o, dict):
            for k, v in o.items():
                if not str(k).startswith("_"):
                    walk(v, k)
        elif isinstance(o, list):
            for v in o:
                walk(v, key)
        elif isinstance(o, str) and " " in o:
            out.add(" ".join(o.split()))
    walk(json.loads(path.read_text(encoding="utf-8")))
    return out


def md_sentences(path: Path) -> set:
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    out = set()
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("|") and set(line) <= set("|-: "):
            continue
        line = re.sub(r"^[-*#\d.]+\s+", "", line)
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z\"*(])", line):
            sent = " ".join(sent.replace("**", "").split())
            if len(sent) > 12 and " " in sent:
                out.add(sent)
    return out


def collect(root: Path) -> set:
    out = set()
    for f in PY_FILES:
        out |= py_strings(root / f)
    out |= json_strings(root / "assets" / "questions.json")
    out |= md_sentences(root / "assets" / "how_this_works.md")
    return out


def changes(old_root=None):
    old, new = collect(old_root or OLD), collect(C)
    gone, added = sorted(old - new), sorted(new - old)
    pairs, used = [], set()
    for g in gone:
        best, score = None, 0.0
        for a in added:
            if a in used:
                continue
            r = difflib.SequenceMatcher(None, g, a).ratio()
            if r > score:
                best, score = a, r
        if best is not None and score >= 0.6:
            pairs.append((g, best))
            used.add(best)
    paired_old = {g for g, _ in pairs}
    removed = [g for g in gone if g not in paired_old]
    new_only = [a for a in added if a not in used]
    return pairs, removed, new_only


if __name__ == "__main__":
    p, r, n = changes()
    print(f"changed {len(p)}, removed {len(r)}, new {len(n)}")
    for g, a in p[:12]:
        print("-", g[:110], "\n+", a[:110])
    sys.exit(0)
