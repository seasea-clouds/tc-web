# -*- coding: utf-8 -*-
"""自检：R65 —— 法规落款日期块以「日.」起行"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate_cs_nodot(work):
    # REG427 实证：cs 落款 `18. listopadu 2025` 单行成块，被解析成 LIST
    p = H.lang_file(work, "cs", "regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n18. listopadu 2025\n")


def mutate_sr_dot(work):
    p = H.lang_file(work, "sr", "regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n18. новембра 2025.\n")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("R65", mutate_cs_nodot, "cs 落款 18. listopadu 2025", "regulation"),
        ("R65", mutate_sr_dot, "sr 落款 18. новембра 2025.", "regulation"),
    ]))