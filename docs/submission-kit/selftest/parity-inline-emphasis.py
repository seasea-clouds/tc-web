# -*- coding: utf-8 -*-
"""自检臂：P26 行内强调位置 + 根因提示顺序（REG371 回流三收口）。

台架臂：注入 zh 首段整段加粗 → 报红；还原归零。
直测臂：三类根因同时命中时，提示顺序固定为「标题加粗 → CRLF → 孤儿块」。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent


def _find_kit() -> Path:
    p = _HERE
    for _ in range(6):
        if (p / "submission-kit").is_dir():
            return p / "submission-kit"
        p = p.parent
    raise RuntimeError("未定位 submission-kit")


_KIT = _find_kit()
if str(_KIT) not in sys.path:
    sys.path.insert(0, str(_KIT))
sys.path.insert(0, str(_KIT / "selftest"))
import _harness as H                                     # noqa: E402

_PLUG = _HERE.parent / "plugin" / "parity-inline-emphasis.py"
if not _PLUG.exists():
    _PLUG = _HERE.parent / "plugins" / "parity-inline-emphasis.py"
_spec = importlib.util.spec_from_file_location("p26_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


def _direct() -> bool:
    ok = True
    body = "**第一章 总则**\n\n**第三条**\n\n正文内容。\n"
    hint = M._p26_hints(body, True)
    ib = hint.find(M._BLOCK_MISALIGN_BOLD_HEADING_HINT)
    ic = hint.find(M._BLOCK_MISALIGN_CRLF_HINT)
    io = hint.find(M._BLOCK_MISALIGN_ORPHAN_HINT)
    if not (ib != -1 and ic != -1 and io != -1):
        print("  FAIL 三类根因提示未全部生成：%s" % hint)
        ok = False
    elif not (ib < ic < io):
        print("  FAIL 提示顺序错误（应 加粗→CRLF→孤块）：%s" % hint)
        ok = False
    # 仅 CRLF 命中时不掺孤块提示
    if "孤儿" in M._p26_hints("普通正文。\n", False):
        print("  FAIL 无孤块形态时混入孤块提示")
        ok = False
    print("  %-4s P26 根因提示顺序直测" % ("OK" if ok else "FAIL"))
    return ok


def mutate(work):
    # 母版首段整段加粗，译文首段不加粗：块规模不变，加粗数 1≠0
    p = H.lang_file(work, "zh")
    blocks = H.body_of(p).split("\n\n")
    blocks[0] = "**" + blocks[0].strip() + "**"
    H.write_body(p, "\n\n".join(blocks))


if __name__ == "__main__":
    d = _direct()
    r = H.main([("P26", mutate, "zh 首段加粗、译文未加粗")])
    raise SystemExit(0 if (d and r == 0) else 1)
