# -*- coding: utf-8 -*-
"""自检：P108 —— 公告编号句方位格误用"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    p = H.lang_file(work, "bg", "regulation")
    body = H.body_of(p).rstrip("\n")
    # 首块改成「在公告中」方位格起句
    H.write_body(p, "В съобщението № 105 за 2026 г. Китай включва седем метода.\n\n"
                 + body)


def _assert_sl_odlocba_exempt():
    """REG340 回流：sl odločba（决定）不是 obvestilo（公告），不得误报。"""
    import re
    # 落盘后的插件与自检臂在 submission-kit 的同级目录；
    # 从任意运行位置都按 __file__ 定位 plugin 目录。
    here = Path(__file__).resolve()
    plug = None
    for p in here.parents:
        cand = p / "plugins" / "language-notice-instrumental-case.py"
        if cand.exists():
            plug = cand
            break
    if plug is None:
        cand = here.parent.parent / "plugin" / "language-notice-instrumental-case.py"
        if cand.exists():
            plug = cand
    if plug is None:
        raise SystemExit("P108 自检臂找不到插件文件")
    import importlib.util
    sp = importlib.util.spec_from_file_location("p108_behavior", str(plug))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    cases = [
        ("V odločbi o kaznovanju ponarejenih zdravil", "sl", False),
        ("V obvestilu št. 105 vlada objavlja", "sl", True),
        ("В съобщението № 105 Китай включва", "bg", True),
    ]
    for text, lg, want in cases:
        got = bool(m._RX[lg].search(text))
        if got != want:
            raise SystemExit("P108 sl 豁免断言失败: %r(%s) got=%s exp=%s"
                             % (text[:40], lg, got, want))
    print("P108 sl odločba 豁免断言 %d/%d PASS" % (len(cases), len(cases)))


_assert_sl_odlocba_exempt()

if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P108", mutate, "bg 首块 В съобщението 方位格", "regulation"),
    ]))
