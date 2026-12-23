# -*- coding: utf-8 -*-
"""自检：R53 —— 「由海关代征」被代理方不得写成海关 / 纳税人

每条臂两段：① 被代理方为国家/税务机关的正确句式必须不报；
② 名分介词挂靠海关/纳税人且块内无国家/机关词族必须报红；还原后归零。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

RULE = "R53"
_ZH = "进口货物的增值税由海关代征。"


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
        raise AssertionError("R53 对正译误报（%s）：%s"
                             % (ctx, hits[0].detail[:120]))


def _assert_hit(work, ctx):
    hits = H._rules_hit(work, RULE)
    if not hits:
        raise AssertionError("R53 漏报（%s）" % ctx)


def mutate_en(work):
    _pair(work, "en",
          "The VAT on imported goods is collected by the customs on "
          "behalf of the tax authorities.")
    _assert_quiet(work, "en tax authorities 被代理方为正译")
    _pair(work, "en",
          "The VAT on imported goods is collected on behalf of the customs.")


def mutate_de(work):
    _pair(work, "de",
          "Die Mehrwertsteuer auf eingeführte Waren wird vom Zoll für "
          "den Staat erhoben.")
    _assert_quiet(work, "de 被代理方为国家正译")
    _pair(work, "de",
          "Die Mehrwertsteuer auf eingeführte Waren wird vom Zoll für "
          "den Steuerpflichtigen erhoben.")


def mutate_sw(work):
    _pair(work, "sw",
          "Ushuru wa bidhaa zinazoingia unakusanywa na forodha kwa "
          "niaba ya mamlaka ya kodi.")
    _assert_quiet(work, "sw mamlaka ya kodi 被代理方为正译")
    _pair(work, "sw",
          "Ushuru wa bidhaa zinazoingia unakusanywa kwa niaba ya forodha.")


def mutate_he(work):
    # ① מטעם המדינה：国家为被代理方，מְדִינָה 命中放行词族 → 不命中
    _pair(work, "he",
          "מס היבוא נגבה מטעם המדינה.")
    _assert_quiet(work, "he מטעם המדינה 国家被代理正译")
    # ② על ידי המכס בשם המדינה：海关为代征主体、国家为被代理方 → 不命中
    _pair(work, "he",
          "מס היבוא נגבה על ידי המכס בשם המדינה.")
    _assert_quiet(work, "he בשם המדינה 国家被代理正译")
    # ③ מטעם המכס：海关本身被当成被代理方、句内无国家/机关词族 → 命中 1
    _pair(work, "he",
          "מס היבוא נגבה מטעם המכס.")


def mutate_ar(work):
    # ① بالنيابة عن مصلحة الضرائب：海关代征、税务局被代理 → 放行
    _pair(work, "ar",
          "تُحصَّل الرسوم الجمركية على الاستيراد من قِبل الجمارك "
          "بالنيابة عن مصلحة الضرائب.")
    _assert_quiet(work, "ar مصلحة الضرائب 税务机关被代理正译")
    # ② بالنيابة عن الجمارك：海关本身被当成被代理方 → 命中
    _pair(work, "ar",
          "تُحصَّل الرسوم الجمركية على الاستيراد بالنيابة عن الجمارك.")


def mutate_hr(work):
    _pair(work, "hr",
          "Uvozni porezi koje carinska uprava naplaćuje u ime "
          "poreznog tijela.")
    _assert_quiet(work, "hr poreznog tijela 税务机关被代理正译")
    _pair(work, "hr",
          "Uvozni porezi se naplaćuju u ime carinske uprave.")


def mutate_sl(work):
    _pair(work, "sl",
          "Uvozni davki, ki jih carinska uprava pobira v imenu "
          "davčnih organov.")
    _assert_quiet(work, "sl davčnih organov 税务机关被代理正译")
    _pair(work, "sl",
          "Uvozni davki se pobirajo v imenu carinske uprave.")


def mutate_tr(work):
    _pair(work, "tr",
          "İthalat vergisi gümrük idaresi tarafından vergi dairesi "
          "adına tahsil edilir.")
    _assert_quiet(work, "tr vergi dairesi 税务局被代理正译")
    _pair(work, "tr",
          "İthalat vergisi gümrük idaresi adına tahsil edilir.")


if __name__ == "__main__":
    raise SystemExit(H.main([
        (RULE, mutate_en, "en 机关被代理正译不误报 / 海关被代理报红",
         "regulation"),
        (RULE, mutate_de, "de 国家被代理正译不误报 / 纳税人被代理报红",
         "regulation"),
        (RULE, mutate_sw, "sw mamlaka ya kodi 正译不误报 / 海关被代理报红",
         "regulation"),
        (RULE, mutate_he, "he מטעם/בשם המדינה 正译不误报 / מטעם המכס 报红",
         "regulation"),
        (RULE, mutate_ar, "ar مصلحة الضرائب 正译不误报 / بالنيابة عن الجمارك 报红",
         "regulation"),
        (RULE, mutate_hr, "hr poreznog tijela 正译不误报 / u ime carinske uprave 报红",
         "regulation"),
        (RULE, mutate_sl, "sl davčnih organov 正译不误报 / v imenu carinske uprave 报红",
         "regulation"),
        (RULE, mutate_tr, "tr vergi dairesi 正译不误报 / gümrük idaresi adına 报红",
         "regulation"),
    ]))
