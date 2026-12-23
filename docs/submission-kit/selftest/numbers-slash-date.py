# -*- coding: utf-8 -*-
"""自检：P93 —— 裸斜杠数字日期（三段式月日歧义）"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve()
for _up in _HERE.parents:
    if (_up / "_harness.py").exists():
        sys.path.insert(0, str(_up))
        break
    if (_up / "submission-kit" / "selftest" / "_harness.py").exists():
        sys.path.insert(0, str(_up / "submission-kit" / "selftest"))
        break
import _harness as H                                     # noqa: E402

# 草稿优先（自检臂在 tmp/rule-draft/*/arm/），否则现网 plugins/
_DRAFT = _HERE.parent.parent / "plugin" / "numbers-slash-date.py"
_KIT = None
for _up in _HERE.parents:
    if (_up / "submission-kit" / "plugins" / "numbers-slash-date.py").exists():
        _KIT = _up / "submission-kit"
        break
PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / "numbers-slash-date.py" if _KIT else None)


def _official_severity():
    """REG440 回流：official 区裸斜杠日期降 info，正文区仍 warning。"""
    spec = importlib.util.spec_from_file_location("p93_official", str(PLUGIN))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    M = "<!-- original -->"

    def run(body):
        out = []
        class Art:
            slug = "unit"
            parsed = ["vi"]
            langs = ["vi"]
            @staticmethod
            def body(lg): return body
        class View:
            articles = [Art()]
        m.run(View(), lambda r, s, loc, msg: out.append((s, msg)))
        return out

    body = run("Ngày 29/1/2026.\n\n" + M + "\n\n官方 21/05/2026 落款")
    assert len(body) == 2, body
    assert {s for s, _ in body} == {"warning", "info"}, body
    assert "official 区" in [t for s, t in body if s == "info"][0], body
    # 无 marker 时正文照报 warning（回归）
    only = run("生效日 9/30/2026")
    assert len(only) == 1 and only[0][0] == "warning", only
    print("P93 official 降 info 断言 PASS")


def mutate_vi(work):
    # REG228 实证：vi 解读段写成 29/1/2026（日/月/年）
    p = H.lang_file(work, "vi")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nNgày 29/1/2026, thông báo số 14 có hiệu lực ngay.\n")


def mutate_en(work):
    # en 美式月/日/年同样是三段斜杠，歧义同源
    p = H.lang_file(work, "en")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nEffective on 9/30/2026 for all shipments.\n")


if __name__ == "__main__":
    rc = H.main([
        ("P93", mutate_vi, "vi 裸斜杠日期 29/1/2026（REG228 实证）"),
        ("P93", mutate_en, "en 裸斜杠日期 9/30/2026"),
    ])
    if rc:
        raise SystemExit(rc)
    _official_severity()
    raise SystemExit(0)
