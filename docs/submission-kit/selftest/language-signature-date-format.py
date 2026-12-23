# -*- coding: utf-8 -*-
"""自检：P109 —— 落款日期格式（hu/sr/bg/hy）"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    p = H.lang_file(work, "hu", "regulation")
    H.write_body(p, H.body_of(p).rstrip("\n") + "\n\n2026 október 30\n")


def mutate_hy(work):
    p = H.lang_file(work, "hy", "regulation")
    H.write_body(p, H.body_of(p).rstrip("\n") + "\n\n28 հունիսի 2023 թվական\n")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P109", mutate, "hu 落款 2026 október 30", "regulation"),
        ("P109", mutate_hy, "hy 落款 28 հունիսի 2023 թվական", "regulation"),
    ]))
