# -*- coding: utf-8 -*-
"""自检：P133 —— 日期点连写（warning）

注入 `1.12.2026` / `2026.12.1` 必须报红；还原归零；cs 本语标准点形
`1. 12. 2026`（点后带空格）与 ISO dash `2026-12-01`（主流合法形）0 命中。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
for _p in Path(__file__).resolve().parents:
    if (_p / "submission-kit" / "selftest" / "_harness.py").exists():
        sys.path.insert(0, str(_p / "submission-kit" / "selftest"))
        break
import _harness as H                                     # noqa: E402

_HERE = Path(__file__).resolve()
_DRAFT = _HERE.parent.parent / "plugin" / "numbers-date-dot-runon.py"
_KIT = None
for _up in _HERE.parents:
    if (_up / "submission-kit" / "plugins" / "numbers-date-dot-runon.py").exists():
        _KIT = _up / "submission-kit"
        break
_PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / "numbers-date-dot-runon.py" if _KIT else None)


def mutate(work):
    p = H.lang_file(work, "de", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nDie Verordnung tritt am 1.12.2026 in Kraft.\n"
                 + "\n\nDie Frist endet am 2026.12.1.\n")


def _negative():
    """负向形态：本语标准点形与 ISO dash 都不得命中——直接跑判据核。"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("p133_neg", str(_PLUGIN))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    hits = sum(len(m._DOT_DMY.findall(t)) + len(m._DOT_YMD.findall(t))
               for t in ("1. 12. 2026", "2026. 12. 1.", "2026-12-01",
                         "1 December 2026", "1 декабря 2026 (12)"))
    if hits:
        raise SystemExit("P133 负向误报 %d 处（标准点形/ISO 不应在射程）" % hits)
    print("P133 负向断言 5/5 PASS")


def _official_severity():
    """REG440 回流：official 区点连写日期降 info，正文区仍 warning。"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("p133_official", str(_PLUGIN))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    M = "<!-- original -->"

    def run(body):
        out = []
        class Art:
            slug = "unit"
            parsed = ["de"]
            langs = ["de"]
            @staticmethod
            def body(lg): return body
        class View:
            articles = [Art()]
        m.run(View(), lambda r, s, loc, msg: out.append((s, msg)))
        return out

    body = run("am 1.12.2026 in Kraft.\n\n" + M + "\n\nDatum: 21.05.2026")
    assert len(body) == 2, body
    assert {s for s, _ in body} == {"warning", "info"}, body
    assert "official 区" in [t for s, t in body if s == "info"][0], body
    only = run("am 1.12.2026 in Kraft")
    assert len(only) == 1 and only[0][0] == "warning", only
    print("P133 official 降 info 断言 PASS")


if __name__ == "__main__":
    _negative()
    rc = H.main([("P133", mutate, "de 点连写日期两种形报红", "regulation")])
    if rc:
        raise SystemExit(rc)
    _official_severity()
    raise SystemExit(0)
