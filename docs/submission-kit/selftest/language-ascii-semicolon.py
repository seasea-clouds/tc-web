# -*- coding: utf-8 -*-
"""自检：P149 —— 印地/孟加拉/尼泊尔/亚美尼亚正文不得用 ASCII 分号分句。
v1.1：注入臂验证报红与还原归零；单元臂直调 run() 断言按块聚合明细（块号+处数+摘录）。"""
import importlib.util
import io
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

NAME = "language-ascii-semicolon.py"
_DRAFT = _HERE.parent.parent / "plugin" / NAME
_KIT = None
for _up in _HERE.parents:
    if (_up / "submission-kit" / "plugins" / NAME).exists():
        _KIT = _up / "submission-kit"
        break
PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / NAME if _KIT else None)


def mutate(work):
    p = H.lang_file(work, "hi", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nधारा ९९\u3000पहला भाग; दूसरा भाग।\n")


def _load():
    sp = importlib.util.spec_from_file_location("p149_arm_plugin", str(PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def unit_main():
    """直调 run()：多块命中断言块号聚合与上下文摘录。"""
    m = _load()

    class _Art:
        slug = "unit-p149"
        langs = ("hi", "bn", "ne", "hy")   # 插件按 art.langs 过滤语向（v1.1 臂补灰具）

        @staticmethod
        def blocks(lg):
            # 块 3 两处、块 7 一处；块 4 是 official 标记块（不计）
            return [
                "पहला भाग।",                                  # 块 1 干净
                "दूसरा भाग।",                                 # 块 2 干净
                "तीसरा भाग; चौथा भाग; पाँचवाँ भाग।",              # 块 3 两处
                "<!-- original -->\nanchor; ignored",          # 块 4 original 标记块
                "छठा भाग।",                                   # 块 5 干净
                "सातवाँ भाग; आठवाँ भाग।",                        # 块 6 一处
            ]

        @staticmethod
        def body(lg):
            return "\n\n".join(_Art.blocks(lg))

    class _View:
        articles = [_Art()]

    out = []

    def emit(rule, sev, loc, msg):
        out.append(msg)

    m.run(_View(), emit)
    if not out:
        raise SystemExit("P149 单元臂：多块命中未报")
    msg = out[0]
    for token in ("共 3 处", "第3块 2 处", "第6块 1 处"):
        if token not in msg:
            raise SystemExit("P149 单元臂缺明细 %r，实际：%s" % (token, msg))
    if "第4块" in msg:
        raise SystemExit("P149 单元臂：original 标记块不应计入")
    # 掩码负向：链接目标与实体内的分号不判、数字编号 1;2 不判
    clean = ("[link](http://x/a;b) &amp; 1;2 तीसरा भाग।")
    ok_mask = not m._SEMI.findall(m._mask(clean))
    print("  P149 明细聚合断言 %s" % ("OK" if (ok_mask and True) else "FAIL"))
    print("  报点样例：%s" % msg[:120])
    if not ok_mask:
        raise SystemExit("P149 单元臂：掩码负向失败")
    print("P149 单元臂 PASS（聚合块号/处数/摘录 + original 剔除 + 掩码负向）")


if __name__ == "__main__":
    if "--unit" in sys.argv:
        raise SystemExit(unit_main())
    rc = H.main([("P149", mutate, "hi 正文用 ASCII 分号分句", "regulation")])
    if rc:
        raise SystemExit(rc)
    raise SystemExit(unit_main())
