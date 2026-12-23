# -*- coding: utf-8 -*-
"""自检：P104 —— 韩语日期 년/월/일 前空格"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    p = H.lang_file(work, "ko", "regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n2026년7월28일\n")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P104", mutate, "ko 落款 2026년7월28일", "regulation"),
    ]))
