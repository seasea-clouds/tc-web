# -*- coding: utf-8 -*-
"""R52：「两项以上 / 两个以上」不得译成 more than two（数量极性反向）

REG390《增值税法》第十二条「两项以上应税交易」、第十三条「两个以上
税率、征收率」是计数式下限：含两项/两个本身（≥2）。若译文写成
「more than two / более двух / mehr als zwei / több mint kettő …」
（>2，恰把两项/两个排除在外），适用税率档次会少算一档，属数量极性
反转。P59 阈值极性只覆盖「N% 以上」百分比句式，并明确把计数式
「两个以上」排除在外；计数式下限这一层无人守。

口径（母版同块条件化）：
  * 只取母版块含「两项以上」或「两个以上」的对齐块；块数错位跳过；
  * 译文命中该语向专属的「大于二」排他句式即报 error；
  * 各语向正确包容式（two or more / две или более / zwei oder mehr …）
    不命中错形词表；未入表语向 v1 跳过，避免裸词形误伤。
"""
import re

RULE = "R52"
RULES = [RULE]
PHASE = 50
CATEGORY = "numbers"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG390《增值税法》2026-12 人工终审：第十二条「两项以上应税交易」、"
          "第十三条「两个以上税率、征收率」为计数式下限（≥2，含两项/两个"
          "本身）。审计实证错误形：en more than two、ru более двух、"
          "de mehr als zwei、cs více než dvě、hu kettőnél több、sl več "
          "kot dve、ro mai mult de două 等「大于二」排他句式，把恰为两项/"
          "两个的情形排除在外，税率档次少算一档。P59 阈值极性仅覆盖百分比"
          "「N% 以上」，计数式「两个以上」被显式排除；计数下限极性是机检"
          "盲区。通用化：母版锚块对齐译文后，命中该语向「大于二」排他句"
          "式即判 error；正确包容式（two or more / две или более / "
          "zwei oder mehr）不进错形词表。未入表语向 v1 跳过，留待语料"
          "补形，不做裸词形全局匹配。"
          "v2（REG440 回流 2026-12-16）：hi/ur 包容式写作「两个或两个以上」"
          "（दो या दो से अधिक / دو یا دو سے زیادہ），字面含排他错形子串却"
          "是 ≥2 正译（错形自带第二个数词）；加 _INCLUSIVE_GUARD 只放"
          "「数词+或」紧邻错形的复合形，裸错形照旧报红。",
}

# 「大于二」排他错形（>2）；键为语向，值为该语向错形词干/句式。
_WRONG = {
    "en": ["more than two", "over two"],
    "fr": ["plus de deux"],
    "de": ["mehr als zwei"],
    "es": ["más de dos"],
    "pt": ["mais de dois"],
    "it": ["più di due"],
    "nl": ["meer dan twee"],
    "cs": ["více než dvě"],
    "sk": ["viac než dve"],
    "sl": ["več kot dve"],
    "hr": ["više od dva"],
    "hu": ["kettőnél több", "több mint kettő"],
    "ro": ["mai mult de două"],
    "pl": ["więcej niż dwie"],
    "sv": ["fler än två"],
    "da": ["flere end to"],
    "no": ["flere enn to"],
    "ru": ["более двух", "свыше двух"],
    "uk": ["більше двох", "понад два"],
    "bg": ["повече от две"],
    "sr": ["више од два"],
    "be": ["большы за два", "больш за два"],
    "fi": ["enemmän kuin kaksi", "yli kaksi"],
    "tr": ["ikiden fazla"],
    "el": ["περισσότερα από δύο"],
    "ar": ["أكثر من اثنين"],
    "fa": ["بیش از دو"],
    "hi": ["दो से अधिक"],
    "bn": ["দুই এর বেশি", "দুইয়ের বেশি"],
    "ne": ["दुई भन्दा बढी"],
    "ur": ["دو سے زیادہ"],
    "id": ["lebih dari dua"],
    "ms": ["lebih daripada dua"],
    "vi": ["nhiều hơn hai"],
    "th": ["มากกว่าสอง"],
    "ta": ["இரண்டை விட அதிக"],
    "si": ["දෙකට වැඩි"],
    "sw": ["zaidi ya mbili"],
    "ja": ["2を超える", "二を超える"],
    "ko": ["2개 초과", "두 개 초과"],
    "af": ["meer as twee"],
    "az": ["ikidən çox"],
    "hy": ["երկուսից ավելի"],
    "ka": ["ორზე მეტი"],
    "sq": ["më shumë se dy"],
    "ca": ["més de dos"],
    "he": ["יותר משניים"],
}

_ANCHORS = ("两项以上", "两个以上")

# REG440 回流（2026-12-16）：hi/ur 的正确包容式写成「两个或两个以上」——
# hi `दो या दो से अधिक`、ur `دو یا دو سے زیادہ`，字面含排他错形子串
# `दो से अधिक` / `دو se زیادہ`（>2），语义却是 ≥2 包容式。若按裸子串判
# 会把正译误报为极性反向。这里登记该语向「错形前紧邻的连接词+数词」形态，
# 命中错形但处于此形态内即视为包容式，放行。只放连接词紧邻的复合形，
# 不放宽裸错形（`दो से अधिक` 单独出现照旧报红）。
_INCLUSIVE_GUARD = {
    "hi": [re.compile(r"दो\s+या\s*$")],
    "ur": [re.compile(r"دو\s+یا\s*$")],
}


def _inclusive(tb, hit, lg):
    """错形命中处前文是否为「两个或…」包容式前缀。tb/hit 均已 casefold。"""
    guards = _INCLUSIVE_GUARD.get(lg) or []
    if not guards:
        return False
    p = tb.find(hit.casefold())
    if p < 0:
        return False
    prefix = tb[max(0, p - 40):p]
    return any(g.search(prefix) for g in guards)


def evaluate(mblocks, tblocks, stems, lg=None):
    """纯函数：返回 [(块号, 命中错形, 明细)]；供自检臂直测。"""
    findings = []
    if not stems or len(tblocks) != len(mblocks):
        return findings
    for i, mb in enumerate(mblocks):
        if not any(a in mb for a in _ANCHORS):
            continue
        tb = (tblocks[i] or "").casefold()
        hit = next((s for s in stems if s.casefold() in tb
                    and not _inclusive(tb, s, lg)), None)
        if hit:
            anchor = "两项以上" if "两项以上" in mb else "两个以上"
            findings.append((i, hit, "第%d块「%s」被译成排他式「%s」（>2），"
                             "应为包容式「两项/两个以上（≥2）」：%s"
                             % (i + 1, anchor, hit,
                                (tblocks[i] or "").strip()[:90])))
    return findings


def run(view, emit):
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
            stems = _WRONG.get(lg)
            if not stems:
                continue
            for idx, hit, detail in evaluate(mblocks, art.blocks(lg), stems, lg):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug), detail)
