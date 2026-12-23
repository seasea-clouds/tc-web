# -*- coding: utf-8 -*-
"""自检：R52 —— 「两项以上/两个以上」不得译成 more than two

每条臂两段：① 正确包容式（two or more / две или более）必须不报；
② 注入排他式（more than two / более двух）必须报红；还原后归零。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

RULE = "R52"
_ZH = "纳税人发生两项以上应税交易涉及不同税率的，应当分别核算销售额。"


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
        raise AssertionError("R52 对正译误报（%s）：%s"
                             % (ctx, hits[0].detail[:120]))


def _assert_hit(work, ctx):
    hits = H._rules_hit(work, RULE)
    if not hits:
        raise AssertionError("R52 漏报（%s）" % ctx)


def mutate_en(work):
    _pair(work, "en",
          "Where a taxpayer engages in two or more taxable transactions "
          "involving different tax rates, the sales amounts shall be "
          "accounted for separately.")
    _assert_quiet(work, "en two or more 包容式正译")
    _pair(work, "en",
          "Where a taxpayer engages in more than two taxable transactions "
          "involving different tax rates, the sales amounts shall be "
          "accounted for separately.")


def mutate_ru(work):
    _pair(work, "ru",
          "Если у налогоплательщика две или более облагаемые сделки "
          "затрагивают разные ставки, выручка учитывается раздельно.")
    _assert_quiet(work, "ru две или более 包容式正译")
    _pair(work, "ru",
          "Если у налогоплательщика более двух облагаемых сделок "
          "затрагивают разные ставки, выручка учитывается раздельно.")


def mutate_hi_ur_inclusive(work):
    # REG440 回流：hi/ur 包容式「两个或两个以上」字面含排他错形子串，
    # 用纯函数 evaluate 直测——正译不报、裸错形照旧报。
    import importlib.util
    kit = Path(__file__).resolve().parent
    for _up in Path(__file__).resolve().parents:
        if (_up / "submission-kit" / "plugins" / "numbers-count-two-or-more.py").exists():
            kit = _up / "submission-kit" / "plugins" / "numbers-count-two-or-more.py"
            break
    spec = importlib.util.spec_from_file_location("r52plug", kit)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    mb = [ "两个以上国家或者地区参与生产的货物。" ]
    # 包容式正译：不得报
    for lg, good in [
        ("hi", "दो या दो से अधिक देशों के उत्पादन में भाग लेने वाली वस्तुओं की उत्पत्ति।"),
        ("ur", "دو یا دو سے زیادہ ممالک کی پیداوار میں شامل سامان۔"),
    ]:
        got = m.evaluate(mb, [good], m._WRONG[lg], lg)
        if got:
            raise AssertionError("R52 对 %s 包容式正译误报：%s" % (lg, got))
    # 裸排他错形：纯函数必须报
    for lg, bad in [
        ("hi", "दो से अधिक देशों के उत्पादन में भाग लेने वाली वस्तुओं की उत्पत्ति।"),
        ("ur", "دو سے زیادہ ممالک کی پیداوار میں شامل سامان۔"),
    ]:
        got = m.evaluate(mb, [bad], m._WRONG[lg], lg)
        if not got:
            raise AssertionError("R52 对 %s 裸错形漏报" % lg)
    # 注入 hi 裸错形到 work 供框架验红（注入=1 / 还原=0）
    _pair(work, "hi",
          "दो से अधिक देशों के उत्पादन में भाग लेने वाली वस्तुओं की उत्पत्ति।")


if __name__ == "__main__":
    raise SystemExit(H.main([
        (RULE, mutate_en, "en two or more 正译不误报 / more than two 报红",
         "regulation"),
        (RULE, mutate_ru, "ru две или более 正译不误报 / более двух 报红",
         "regulation"),
        (RULE, mutate_hi_ur_inclusive, "hi/ur 包容式正译不误报 / 裸错形报红",
         "regulation"),
    ]))
