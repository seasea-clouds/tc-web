# -*- coding: utf-8 -*-
"""自检：R05 —— 正文不得出现绝对否定表述

REG303 回流后判据对法规线只判解读段（<!-- original --> 之前）。
本臂在 regulation 官方尺的解读段注入「无法出口」，断言截断后仍报红——
证明「官方段豁免」没有让整条判据失效。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

MARK = "<!-- original -->"


def mutate(work):
    # 在解读段（marker 之前）注入绝对否定，截断后仍须报红
    zh = H.lang_file(work, "zh", kind="regulation")
    body = H.body_of(zh)
    if MARK in body:
        head, tail = body.split(MARK, 1)
        H.write_body(zh, head + "\n\n资料不齐的批次无法出口，只能退运。\n\n"
                     + MARK + tail)
    else:
        H.write_body(zh, body.rstrip("\n") + "\n\n资料不齐的批次无法出口，只能退运。\n")


if __name__ == "__main__":
    raise SystemExit(H.main([("R05", mutate, "解读段出现「无法出口」仍报（official 段豁免后）",
                              "regulation")]))
