# -*- coding: utf-8 -*-
"""自检臂：P154 加粗覆盖范围（整块加粗 vs 只加粗首词）。

注入：zh 与 en 的第二个 H2 都改成整块加粗（`## **…**`），en 再把加粗收窄到
首词（`## **What** to check first`）。两边加粗对数同为 1（P26 不红），
只有覆盖比例不同 —— 正是 REG401 七语踩到的形态。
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

_PLUG = _HERE.parent / "plugin" / "parity-bold-scope.py"
if not _PLUG.exists():
    _PLUG = _HERE.parent / "plugins" / "parity-bold-scope.py"
_spec = importlib.util.spec_from_file_location("p154_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


def mutate(work):
    zh = H.lang_file(work, "zh")
    blocks = H.body_of(zh).split("\n\n")
    for i, b in enumerate(blocks):
        if b.startswith("## "):
            blocks[i] = "## **" + b[3:].strip() + "**"
            break
    H.write_body(zh, "\n\n".join(blocks))

    en = H.lang_file(work, "en")
    blocks = H.body_of(en).split("\n\n")
    for i, b in enumerate(blocks):
        if b.startswith("## "):
            words = b[3:].strip().split(" ")
            blocks[i] = "## **" + words[0] + "** " + " ".join(words[1:])
            break
    H.write_body(en, "\n\n".join(blocks))


if __name__ == "__main__":
    raise SystemExit(H.main([("P154", mutate, "en 章标题由整块加粗改为首词加粗")]))
