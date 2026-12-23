# -*- coding: utf-8 -*-
"""自检：P126 —— 把某语两条的「**Article N**」收紧成「**ArticleN**」，制造词形漂移"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    en = H.lang_file(work, "en", kind="regulation")
    body = H.body_of(en)
    # 只改块首标记：`Article N` → `ArticleN`，同篇其余条保持原形
    hits = list(re.finditer(r"(?m)^(?P<b>\*\*)?Article (?P<n>\d{1,2})", body))[:1]
    if len(hits) < 1:
        raise RuntimeError("找不到以 Article N 起首的块")
    m = hits[0]
    bold = m.group("b") or ""
    body = body[:m.start()] + bold + "Article" + m.group("n") + body[m.end():]
    H.write_body(en, body)


if __name__ == "__main__":
    raise SystemExit(H.main([("P126", mutate, "en 条号标记词形漂移", "regulation")]))
