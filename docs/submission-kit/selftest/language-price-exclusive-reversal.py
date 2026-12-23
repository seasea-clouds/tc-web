# -*- coding: utf-8 -*-
"""自检：R51 —— 价外税不得译反为「含在价内」

每条臂两段：① 正确价外句式（含排除/否定成分）必须不报；② 注入价内
写反句式（包含词 + 价格词同现、无排除/否定）必须报红；还原后归零。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

RULE = "R51"
_ZH = "增值税为价外税，应税交易的销售额不包括增值税税额。"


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
        raise AssertionError("R51 对正译误报（%s）：%s"
                             % (ctx, hits[0].detail[:120]))


def _assert_hit(work, ctx):
    hits = H._rules_hit(work, RULE)
    if not hits:
        raise AssertionError("R51 漏报（%s）" % ctx)


def mutate_en(work):
    _pair(work, "en",
          "VAT is a tax exclusive of the price; the sales amount "
          "excludes the VAT amount.")
    _assert_quiet(work, "en 价外 + 排除词正译")
    _pair(work, "en",
          "VAT is a tax included in the price; the sales amount "
          "includes the VAT amount.")


def mutate_de(work):
    _pair(work, "de",
          "Die Mehrwertsteuer ist eine Steuer, die außerhalb des Preises "
          "erhoben wird; der Umsatzbetrag enthält den Mehrwertsteuerbetrag "
          "nicht.")
    _assert_quiet(work, "de außerhalb + 否定正译")
    _pair(work, "de",
          "Die Mehrwertsteuer ist eine Steuer, die im Preis enthalten ist; "
          "der Umsatzbetrag enthält den Mehrwertsteuerbetrag.")


if __name__ == "__main__":
    raise SystemExit(H.main([
        (RULE, mutate_en, "en 价外正译不误报 / 价内写反报红", "regulation"),
        (RULE, mutate_de, "de 价外正译不误报 / 价内写反报红", "regulation"),
    ]))
