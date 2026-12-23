# -*- coding: utf-8 -*-
"""自检：F03 —— 标题形态（分隔符形状 + 超长改法）

注入臂：fr 标题用「空格-空格」作副标题分隔 → 必须报。
单元臂：超长标题必须同时给出「需删 N 字符」的改法一条（v1.42），
且未超长时不得凭空出改法（防噪声回归）。
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

NAME = "frontmatter-title-shape.py"
_DRAFT = Path(__file__).resolve().parent.parent / "plugin" / NAME
_KIT = None
for _up in Path(__file__).resolve().parents:
    if (_up / "submission-kit" / "plugins" / NAME).exists():
        _KIT = _up / "submission-kit"
        break
PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / NAME if _KIT else None)


def mutate(work):
    # 标题用「空格-空格」做副标题分隔：列表卡片按 en dash 截断
    p = H.lang_file(work, "fr")
    H.patch_fm(p, "title", "Contrôle des importations - guide pratique")


def _load():
    sp = importlib.util.spec_from_file_location("f03_arm_plugin", str(PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def unit_main():
    m = _load()

    class _Art:
        slug = "unit-f03"
        parsed = {"de": {}, "fr": {}}

        @staticmethod
        def fm(lg):
            if lg == "de":
                return {"title": "Verordnung " + "über die Kennzeichnung " * 4}
            return {"title": "Kurzer Titel"}

    class _View:
        articles = [_Art()]

    out = []

    def emit(rule, sev, loc, msg):
        out.append((loc, msg))

    m.run(_View(), emit)
    de = [msg for loc, msg in out if loc.startswith("de/")]
    fr = [msg for loc, msg in out if loc.startswith("fr/")]
    if not de:
        raise SystemExit("F03 单元臂：超长标题未报")
    if not any("改法" in x and "需删" in x for x in de):
        raise SystemExit("F03 单元臂：超长未给「需删 N 字符」改法：%s" % de)
    if fr:
        raise SystemExit("F03 单元臂：合规标题不应出改法：%s" % fr)
    print("  超长改法：%s" % [x for x in de if "改法" in x][0][:110])
    print("F03 单元臂 PASS（超长→需删字符数改法；合规标题零输出）")


if __name__ == "__main__":
    if "--unit" in sys.argv:
        raise SystemExit(unit_main())
    rc = H.main([("F03", mutate, "fr 标题用 - 作分隔")])
    if rc:
        raise SystemExit(rc)
    raise SystemExit(unit_main())
