# -*- coding: utf-8 -*-
"""自检：P110 —— 波斯语 ZWNJ 缺失（REG337 去掉报错上限版）"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

RULE = "P110"

ZWNJ = "\u200c"


def _append(work, sentence):
    p = H.lang_file(work, "fa", "insight")
    body = H.body_of(p).rstrip()
    H.write_body(p, body + "\n\n" + sentence + "\n")


def mutate_plural(work):
    _append(work, "فهرست گونه های محافظت‌شده منتشر می شود.")


def mutate_prefix(work):
    _append(work, "این سند می دهد اطلاعات لازم را.")


def mutate_cert(work):
    _append(work, "گواهی نامه ثبت به دارنده تحویل داده شد.")


def mutate_many(work):
    """REG337：第 6 处及以后的命中也必须报出，禁止每篇只报前 5 条。"""
    for i in range(7):
        _append(work, "گونه های حفاظت‌شده شماره %d ثبت شد." % (i + 1))
    hits = H._rules_hit(work, RULE)
    if len(hits) < 7:
        raise AssertionError("P110 只报 %d 条（应 ≥7，展示上限回归）" % len(hits))


def mutate_punct(work):
    """REG337 第二轮：后缀后跟阿语逗号时不得被整区段负向前瞻屏蔽。"""
    _append(work, "شوینده ها، ضد عفونی کننده ها و سایر مواد ثبت شدند.")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P110", mutate_plural, "fa 复数后缀空格分写"),
        ("P110", mutate_prefix, "fa 进行前缀空格分写"),
        ("P110", mutate_cert, "fa 证书复合词空格分写"),
        ("P110", mutate_many, "fa 第7处仍报·无报错上限", "insight"),
        ("P110", mutate_punct, "fa 复数后缀后跟阿语逗号仍报", "insight"),
    ]))
