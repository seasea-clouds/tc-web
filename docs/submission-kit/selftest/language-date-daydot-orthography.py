# -*- coding: utf-8 -*-
"""自检：P179 —— 本语正字法日号点缺失/混用（warning）

注入 de 正文「8 Februar 2025」必须报红；还原归零；de/cs/sk/hr/sr 带点形
「8. Februar 2024」「8. února 2024」等 0 命中。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
for _p in Path(__file__).resolve().parents:
    if (_p / "submission-kit" / "selftest" / "_harness.py").exists():
        sys.path.insert(0, str(_p / "submission-kit" / "selftest"))
        break
import _harness as H  # noqa: E402


def mutate(work):
    p = H.lang_file(work, "de", kind="regulation")
    body = H.body_of(p).rstrip("\n")
    bl = [b for b in body.split("\n\n") if b.strip()]
    bl.insert(max(len(bl) - 1, 0),
              "Die Bekanntmachung gilt ab dem 8 Februar 2025 f\u00fcr alle Betriebe.")
    H.write_body(p, "\n\n".join(bl) + "\n")


def _negative():
    import importlib.util
    here = Path(__file__).resolve()
    root = here.parent.parent
    draft = here.parent.parent.parent / "tmp" / "rule-draft" / "plugin" / "language-date-daydot-orthography.py"
    plug = draft if draft.exists() else root / "plugins" / "language-date-daydot-orthography.py"
    spec = importlib.util.spec_from_file_location("p179_neg", str(plug))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    cases = {"de": ["8. Februar 2024", "Am 8. M\u00e4rz 2025"],
             "cs": ["8. \u00fanora 2024"],
             "sk": ["8. febru\u00e1ra 2024"],
             "hr": ["8. velja\u010de 2024"],
             "sr": ["8. \u0444\u0435\u0431\u0440\u0443\u0430\u0440\u0430 2024"]}
    hits = sum(len(m._nodot(lg).findall(x)) for lg, xs in cases.items() for x in xs)
    if hits:
        raise SystemExit("P179 负向误报 %d 处（带点形不应命中）" % hits)
    print("P179 负向断言 6/6 PASS")


if __name__ == "__main__":
    _negative()
    raise SystemExit(H.main([("P179", mutate, "de 正文日号缺报红", "regulation")]))