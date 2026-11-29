# -*- coding: utf-8 -*-
"""R31：法规「禁止…但特殊情况经审批可例外」不得整层丢掉禁止主句

REG305 47 语逐语直读实证：母版第六条「禁止进口或者出口公约禁止以商业贸易
为目的进出口的濒危野生动植物及其产品，因科学研究…特殊情况，需要进口或者
出口的，应当经…批准」在 16 个语向被译成「如需进口或出口，应经批准」——
例外审批层完整，主句「禁止」却整层消失。块数、数字、条号、引号、长度全绿，
读者读到的是「经审批即可」，与原文「原则禁止、例外许可」方向相反。

口径：
  * 只取母版块以「第…条 禁止」开头、且同块含「特殊情况」+「需要进口或者
    出口」的条款（本缺陷族的确切射程；其他禁令不误伤）；
  * 对齐块数不一致直接跳过，避免错位误报；
  * 译文必须出现该语向登记在主句中的禁止词形（`judge-forms` 的
    `R31|prohibit|lang`）；词形取「主句形态」而非关系从句里的泛指禁止词
    （如 de 必须见 `ist untersagt`，不能只靠从句 `verboten ist` 蒙混）；
  * 未登记语向跳过（新语向先补词表，不开空表硬判）。
"""
import re

from plugins import _lexicon

RULE = "R31"
RULES = [RULE]
PHASE = 41
CATEGORY = "language"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "error"
ENABLED = True

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG305（2026-11-26）主线程逐语审计：zh 母版第六条以「禁止进口或者"
          "出口…」起句、以「因…特殊情况，需要进口或者出口的，应当经批准」收句，"
          "16 语（af/ar/az/be/de/en/es/fr/hy/ja/ne/pt/ru/si/sq/sw）只译出例外"
          "审批层，禁止主句整层脱落，语义从「原则禁止、例外许可」翻成「经审批"
          "即可」。P22/P23 只看块形，R05 不判法规官方法条，机检全绿；本判据把"
          "「禁止主句 + 特殊情况例外」这一句式固化为对齐块检查，禁词形走 "
          "judge-forms（R31|prohibit|lang），取主句形态以避开关系从句误放行。"
          "块数不一致跳过、未登记语向跳过；其余禁令（不含「特殊情况」+「需要"
          "进口或者出口」）不判。",
}

_ARTICLE = re.compile(r"^\s*第[一二三四五六七八九十百千零〇两\d]+条\s*")


def is_prohibition_with_exception(zh):
    """母版块是否属于「禁止 + 特殊情况例外」句式。"""
    s = _ARTICLE.sub("", zh or "")
    return (s.startswith("禁止") and "特殊情况" in s
            and "需要进口或者出口" in s)


def evaluate(mblocks, tblocks, forms, lang, slug):
    """纯函数：返回 (severity, where, detail) 列表，便于自检臂直测。"""
    out = []
    if not forms.get(lang) or len(mblocks) != len(tblocks):
        return out
    low_forms = [str(f).casefold() for f in forms[lang] if f]
    for i, (zh, other) in enumerate(zip(mblocks, tblocks)):
        if not is_prohibition_with_exception(zh):
            continue
        text = (other or "").casefold()
        if any(f in text for f in low_forms):
            continue
        out.append(("error", "%s/%s" % (lang, slug),
                    "正文第%d块母版「禁止进口或者出口…特殊情况需要进出口应经批准」"
                    "是原则禁止+例外许可；译文未见本语禁止主句词形（%s），"
                    "疑似整层漏译，请回读补回禁止层"
                    % (i + 1, " / ".join(forms[lang])[:70])))
    return out


def run(view, emit):
    _lexicon.set_judge(view, RULE)
    forms = _lexicon.judge(RULE, "prohibit")
    if not forms:
        return
    for art in view.articles:
        ml = art.master_lang
        if not ml or ml not in art.parsed:
            continue
        zb = art.blocks(ml)
        for lg in sorted(k for k in art.parsed if k != ml):
            for severity, where, detail in evaluate(
                    zb, art.blocks(lg), forms, lg, art.slug):
                emit(RULE, severity, where, detail)


def review(finding, view):
    return finding
