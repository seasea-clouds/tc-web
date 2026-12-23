# -*- coding: utf-8 -*-
"""自检：R55 —— 「X，是指 Y」定义句丢失系词 / 定义动词

每条臂两段：① 系词在位（হলো / हैं）的定义句必须不报；
② 指称名词 + 行尾冒号 + 全行无系词的裸并列必须报红；还原后归零。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

RULE = "R55"
_ZH = "本法所称销售货物，是指下列情形："


def _append(work, lg, sentence, kind="regulation"):
    p = H.lang_file(work, lg, kind)
    body = H.body_of(p).rstrip()
    H.write_body(p, body + "\n\n" + sentence + "\n")


def _pair(work, lg, lg_sent):
    _append(work, "zh", _ZH)
    _append(work, lg, lg_sent)


def _assert_quiet(work, ctx):
    hits = H._rules_hit(work, RULE)
    if hits:
        raise AssertionError("R55 对正译误报（%s）：%s"
                             % (ctx, hits[0].detail[:120]))


def _assert_hit(work, ctx):
    hits = H._rules_hit(work, RULE)
    if not hits:
        raise AssertionError("R55 漏报（%s）" % ctx)


def mutate_bn(work):
    _pair(work, "bn",
          "এই আইনের অধীনে মালামাল বিক্রয়ের অর্থ নিম্নলিখিত "
          "পরিস্থিতিগুলো হলো:")
    _assert_quiet(work, "bn 系词 হলো 在位正译")
    _pair(work, "bn",
          "এই আইনের অধীনে মালামাল বিক্রয়ের অর্থ নিম্নলিখিত "
          "পরিস্থিতিগুলো:")


def mutate_hi(work):
    _pair(work, "hi",
          "इस कानून के अंतर्गत माल की बिक्री का अर्थ निम्नलिखित "
          "स्थितियाँ हैं:")
    _assert_quiet(work, "hi 系词 हैं 在位正译")
    _pair(work, "hi",
          "इस कानून के अंतर्गत माल की बिक्री का अर्थ निम्नलिखित "
          "स्थितियाँ:")


def mutate_si(work):
    _pair(work, "si",
          "මෙම රීතිවල පහත පාරිභාෂික ශබ්දවල අර්ථය පහත "
          "සඳහන් පරිදි වේ:")
    _assert_quiet(work, "si වේ 系词在位正译")
    _pair(work, "si",
          "මෙම රීතිවල පහත පාරිභාෂික ශබ්දවල අර්ථය පහත "
          "සඳහන් පරිදි:")


if __name__ == "__main__":
    raise SystemExit(H.main([
        (RULE, mutate_bn, "bn হলো 在位不误报 / 裸冒号并列报红", "regulation"),
        (RULE, mutate_hi, "hi हैं 在位不误报 / 裸冒号并列报红", "regulation"),
        (RULE, mutate_si, "si වේ 在位不误报 / 裸冒号并列报红", "regulation"),
    ]))
