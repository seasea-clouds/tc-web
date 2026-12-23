# -*- coding: utf-8 -*-
"""自检臂：P171 正文残留孤立星号。

注入：en 首块末尾追加一个孤立 `*`（模拟「去斜体只删一半」的形态），
成对加粗不动 —— P26/P154 均不红，只有本条报。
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

_PLUG = _HERE.parent / "plugin" / "parity-stray-asterisk.py"
if not _PLUG.exists():
    _PLUG = _HERE.parent / "plugins" / "parity-stray-asterisk.py"
_spec = importlib.util.spec_from_file_location("p171_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


def mutate(work):
    en = H.lang_file(work, "en")
    blocks = H.body_of(en).split("\n\n")
    blocks[0] = blocks[0] + "*"
    H.write_body(en, "\n\n".join(blocks))


if __name__ == "__main__":
    raise SystemExit(H.main([("P171", mutate, "en 首块行尾残留孤立星号")]))
