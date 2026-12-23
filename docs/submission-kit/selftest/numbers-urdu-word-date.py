# -*- coding: utf-8 -*-
"""自检：P172 —— ur 日期日序文字数词（یکم + 月名）"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    p = H.lang_file(work, "ur", "regulation")
    H.write_body(p, H.body_of(p).rstrip("\n") + "\n\nیکم اگست 2023\n")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P172", mutate, "ur 落款 یکم اگست 2023", "regulation"),
    ]))
