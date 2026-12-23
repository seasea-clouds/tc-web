# -*- coding: utf-8 -*-
"""自检：F07 —— 摘要超长 / 180 软阈值"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

NAME = "frontmatter-excerpt-shape.py"
_DRAFT = Path(__file__).resolve().parent.parent / "plugin" / NAME
_KIT = None
for _up in Path(__file__).resolve().parents:
    if (_up / "submission-kit" / "plugins" / NAME).exists():
        _KIT = _up / "submission-kit"
        break
PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / NAME if _KIT else None)


def mutate(work):
    H.patch_fm(H.lang_file(work, "fr"), "excerpt", "长" * 200)


def _load():
    sp = importlib.util.spec_from_file_location("f07_arm_plugin", str(PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def unit_main():
    m = _load()

    class _Art:
        slug = "unit-f07"
        langs = ("en", "fr")

        def __init__(self):
            self._fm = {
                "en": {"title": "T", "excerpt": "x" * 182},
                "fr": {"title": "T", "excerpt": "x" * 176},
            }

        def fm(self, lg):
            return self._fm[lg]

    class _View:
        articles = [_Art()]

    out = []

    def emit(rule, sev, loc, msg):
        out.append((loc, sev, msg))

    m.run(_View(), emit)
    en_msgs = [(sev, msg) for l, sev, msg in out if l.startswith("en/")]
    fr_msgs = [(sev, msg) for l, sev, msg in out if l.startswith("fr/")]
    if not en_msgs or en_msgs[0][0] != "info" or "接近上限" not in en_msgs[0][1]:
        raise SystemExit("F07 单元臂：en 182 应给 info 软提示：%s" % en_msgs)
    if fr_msgs:
        raise SystemExit("F07 单元臂：fr 176 不应报：%s" % fr_msgs)
    print("  报点样例：%s" % en_msgs[0][1][:120])
    print("F07 单元臂 PASS（180 软提示 info + 185 硬上限不变）")


if __name__ == "__main__":
    if "--unit" in sys.argv:
        raise SystemExit(unit_main())
    rc = H.main([("F07", mutate, "fr 的 excerpt 写成 200 字符")])
    if rc:
        raise SystemExit(rc)
    raise SystemExit(unit_main())
