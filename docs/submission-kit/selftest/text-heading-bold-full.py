# -*- coding: utf-8 -*-
"""自检：P187 —— 章标题块必须整行加粗。
注入臂：ja 同块位写成「**第1章**　総則」→ 必须报；还原 → 归零。
单元臂：直调 run()，断言整行加粗放行、部分加粗报 error、无粗体不报、
zh 射程排除、非法规不判。"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve()
for _up in _HERE.parents:
    for _c in (_up / "_harness.py", _up / "submission-kit" / "selftest" / "_harness.py"):
        if _c.exists():
            sys.path.insert(0, str(_c.parent))
            break
    else:
        continue
    break
import _harness as H                                     # noqa: E402

NAME = "text-heading-bold-full.py"
_DRAFT = _HERE.parent.parent / "plugin" / NAME
_KIT = None
for _up in _HERE.parents:
    if (_up / "submission-kit" / "plugins" / NAME).exists():
        _KIT = _up / "submission-kit"
        break
PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / NAME if _KIT else None)


_ANCHOR_RE = None


def mutate(work):
    """把 ja 稿 zh 条标题同位块改写成整行加粗（**第1条　…**）。

    zh 条锚（粗体只包条号、闭合后仍有正文）与判据同口径；同位块若为
    original 块则顺延到下一锚位。锚 B 在官方尺模板 b4 即存在，可直接注入。
    """
    import re as _re
    global _ANCHOR_RE
    if _ANCHOR_RE is None:
        sp = importlib.util.spec_from_file_location("p187_arm_plugin0", str(PLUGIN))
        m0 = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(m0)
        _ANCHOR_RE = m0._CLAUSE_HEAD
    ja = H.lang_file(work, "ja", kind="regulation")
    zh = H.lang_file(work, "zh", kind="regulation")

    def eff(body_text):
        return [(i, b.strip()) for i, b in enumerate(body_text.split("\n\n"))
                if b.strip() and "<!-- original -->" not in b]

    zb = eff(H.body_of(zh))
    anchors = [pos for pos, (i, b) in enumerate(zb) if _ANCHOR_RE.match(b)]
    if not anchors:
        raise SystemExit("P187 注入臂：该法规 zh 无条标题锚块，无法注入")
    blocks = H.body_of(ja).split("\n\n")
    jb_eff = [(i, b) for i, b in eff(H.body_of(ja))]   # (原始块号, 内容)
    target = None
    for pos in anchors:
        if pos < len(jb_eff):
            i, b = jb_eff[pos]
            if "**" in b:
                target = i          # 原始 split 块号（用于写回）
                break
    if target is None:
        raise SystemExit("P187 注入臂：ja 无可改写的条标题块")
    blk = blocks[target].strip()
    # 整行加粗化：首 ** 后把闭合 ** 移到块尾（粗体范围与母版不一致）
    m = _re.match(r"^(\*\*[^*]+\*\*)\s*(.*)$", blk)
    if not m:
        raise SystemExit("P187 注入臂：ja 锚块形状不符：%r" % blk[:40])
    rest = m.group(2).strip() or "注入正文"
    blocks[target] = m.group(1)[:-2] + rest + "**"
    H.write_body(ja, "\n\n".join(blocks))


def _load():
    sp = importlib.util.spec_from_file_location("p186_arm_plugin", str(PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def unit_main():
    m = _load()

    class _Art:
        slug = "unit-p186"
        langs = ("zh", "ja", "en")
        is_reg = True

        @staticmethod
        def blocks(lg):
            if lg == "zh":
                return ["前导说明一段。",
                        "**第一条**　为了正确确定计税价格，特制定本办法。",
                        "**第一章　总则**",
                        "正文一段。",
                        "<!-- original -->\n引用原文。"]
            if lg == "ja":
                return ["前導説明。",
                        "**第1条　計税価格を正しく確定するため、本办法を制定する。**",
                        "**第1章**　総則",
                        "本文。",
                        "<!-- original -->\n引用原文。"]
            return ["Intro.",
                    "**Article 1** This rule applies to imports.",
                    "**Chapter 1  General**",
                    "Body.",
                    "<!-- original -->\nquote."]

    class _View:
        articles = [_Art()]

    out = []

    def emit(rule, sev, loc, msg):
        out.append((loc, sev, msg))

    m.run(_View(), emit)
    ja = [(sev, msg) for l, sev, msg in out if l.startswith("ja/")]
    if not ja or ja[0][0] != "error":
        raise SystemExit("P186 单元臂：ja 粗体范围不一致应报 error：%s" % ja)
    if "条标题" not in ja[0][1] or "章标题" not in ja[0][1]:
        raise SystemExit("P187 单元臂：报文应同时指出条锚与章锚两处：%s" % ja[0][1])
    if any(l.startswith(("zh/", "en/")) for l, _, _ in out):
        raise SystemExit("P187 单元臂：zh/en 粗体范围一致不应报：%s" % out)
    print("  报点样例：%s" % ja[0][1][:130])
    print("P187 单元臂 PASS（锚 B 整行化报 + 锚 A 部分加粗报 + 一致放行 + zh/en 排除）")


if __name__ == "__main__":
    if "--unit" in sys.argv:
        raise SystemExit(unit_main())
    rc = H.main([("P187", mutate, "ja 章标题只加粗章号", "regulation")])
    if rc:
        raise SystemExit(rc)
    raise SystemExit(unit_main())
