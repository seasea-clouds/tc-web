# -*- coding: utf-8 -*-
"""R49：第三档「其他检疫性有害生物」必须带「活体」限定

母版块同时含「其他检疫性有害生物」与「活体」时（缺一侧不判），按块索引对齐
各译语向；译文块命中本语「活体」词形才算合格，缺则 error。词形从已定稿
REG355 块50 抽取，并跨 13 篇检疫类成品回扫校准，数据驱动（term-localization
用途 `live-pest`）；未收录可靠词形的语向跳过，不凭空翻译。

豁免：英文合规声明块（含 `This consignment complies with`）不判；块数与母版
不一致的语向跳过对齐，避免错位误报。官方条文段照判（不像 R05 截断）。
"""
import re
import unicodedata

from plugins._lexicon import term_localization

RULE = "R49"
RULES = [RULE]
PHASE = 40
CATEGORY = "language"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG355 块50（不合格第三档）实测：第三档主体是「其他检疫性有害生物活体」，"
          "活体限定一旦漏掉，译语读者读到的是泛指有害生物，处置口径被放宽。判据由"
          "母版块内容驱动（同时含「其他检疫性有害生物」「活体」才判），词形表从 "
          "47 语已定稿译文抽取并跨 13 篇检疫类成品回扫零漏配；无可靠词形的语向"
          "整语向跳过，RATIONALE 不扩写成凭空翻译。英文合规声明块"
          "（This consignment complies with …）是强制逐字保留段，豁免。",
}

_PEST = "其他检疫性有害生物"
_LIVE = "活体"
_DECLARATION = "this consignment complies with"


def _norm(text):
    """NFD 剥离组合符号后 casefold；变音/tonos 类屈折可比对。"""
    return "".join(c for c in unicodedata.normalize("NFD", text or "")
                   if not unicodedata.combining(c)).casefold()


def _match(form, text):
    """两遍匹配：原始串先比，NFD 去符号归一后兜底；词形与译侧同时归一。"""
    raw = text or ""
    low = _norm(raw)
    for alt in str(form).split("|"):
        alt = alt.strip()
        if not alt:
            continue
        try:
            if re.search(alt, raw, re.UNICODE | re.IGNORECASE):
                return True
            if re.search(_norm(alt), low, re.UNICODE):
                return True
        except re.error:
            if alt in raw or _norm(alt) in low:
                return True
    return False


def evaluate(lg, tblocks, mblocks, live_forms):
    """纯函数：返回 [(块号, 明细)]；供自检臂直测。"""
    out = []
    if len(tblocks) != len(mblocks):
        return out
    form = live_forms.get(lg)
    if not form:
        return out
    for i, mblock in enumerate(mblocks):
        if _PEST not in mblock or _LIVE not in mblock:
            continue
        tblock = tblocks[i]
        if _DECLARATION in _norm(tblock):
            continue
        if not _match(form, tblock):
            out.append((i, "第三档「其他检疫性有害生物」译文缺「活体」限定词形（%s）" % lg))
    return out


def run(view, emit):
    live_forms = term_localization(view).get("live-pest", {})
    for art in view.articles:
        if not art.is_reg:
            continue
        ml = art.master_lang
        if not ml:
            continue
        mblocks = art.blocks(ml)
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            tblocks = art.blocks(lg)
            for i, detail in evaluate(lg, tblocks, mblocks, live_forms):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "第%d块：%s" % (i + 1, detail))


