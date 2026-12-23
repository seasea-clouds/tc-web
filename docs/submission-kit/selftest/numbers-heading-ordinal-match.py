# -*- coding: utf-8 -*-
"""自检：P127 —— 条/章标题序号与母版不一致 / 同篇条标题重复"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def _append(work, lang, block):
    p = H.lang_file(work, lang, kind="regulation")
    body = H.body_of(p)
    H.write_body(p, body.rstrip("\n") + "\n\n" + block + "\n")


def mutate_en_ordinal(work):
    # REG321 bn 实证的同型缺陷（拉丁语向版）：母版第 55 条，译文标题写成 Article 34
    _append(work, "zh", "**第五十五条**　新的条款正文。")
    _append(work, "en", "**Article 34**　Body of the new provision.")


def mutate_bn_dup_head(work):
    # REG321 bn 实证：条标题写坏导致两条撞成同一标题（正文各对、只有标题号错）
    _append(work, "zh", "**第五十六条**　第一条正文。")
    _append(work, "zh", "**第五十七条**　第二条正文。")
    _append(work, "bn", "**পঁচিশ ধারা**　প্রথম ধারার মূল লেখা.")
    _append(work, "bn", "**পঁচিশ ধারা**　দ্বিতীয় ধারার মূল লেখা.")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P127", mutate_en_ordinal, "en 条标题编号 55→34", "regulation"),
        ("P127", mutate_bn_dup_head, "bn 两条标题撞车", "regulation"),
    ]))
