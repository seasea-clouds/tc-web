# -*- coding: utf-8 -*-
"""R51：「价外税」不得译反为「含在价内 / included in the price」

REG390《增值税法》人工直读回流：第七条「增值税为价外税，应税交易的销售额
不包括增值税税额」是全篇税务方向锚。价外税＝税额不含在价款之内；若译文把
该锚块写成「税额包含在价格中 / VAT included in the price」，销项−进项、
计税价格等下游概念会整体反向。现有判据中，R03 只查报价句价格声明，P43
是词库禁用译法，P59 只查百分比阈值极性，均不覆盖「价外↔价内」这一方向
反转。

口径（母版同块条件化，跨语可检）：
  * 只取母版块含「价外税」的对齐块；块数错位跳过；
  * 译文块同时命中「包含词族」与「价格词族」才进入复核；
  * 块内出现价外/排除词族，或包含词被否定词窗口修饰（ne pas / не /
    niet / nicht / não / no inclou …）即放行——「销售额不包括税额」
    本身含包含词，是正确否定句；
  * 既无排除词、包含词又未被否定 → warning，交人工确认是否写反。
"""
import unicodedata

RULE = "R51"
RULES = [RULE]
PHASE = 40
CATEGORY = "language"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG390《增值税法》2026-12 人工终审：第七条「增值税为价外税，"
          "应税交易的销售额不包括增值税税额」为价外/价内方向锚；若译成"
          "「税额含在价格中」，计税价格与销项抵扣方向整体反向。R03 只查"
          "报价价格声明，P43 为词库禁用译法，P59 仅覆盖百分比阈值极性，"
          "价外↔价内反转是机检盲区。通用化：母版「价外税」锚块对齐译文后，"
          "包含词族与价格词族同现、且块内无排除词族、包含词又未被否定词"
          "窗口修饰时提示人工复核。档位 warning：部分法域「tax inclusive/"
          "exclusive」句式同形，需结合下文销售额句裁定，不直接判红。",
}

# 包含词族（税额/价格被包含）。词干取前缀以兼容屈折。
_INCLUSION = [
    "include", "inclu", "enthalten", "compris", "inclus", "einbezogen",
    "incluy", "comprend", "zahrnut", "zahŕň", "uračun", "vključen",
    "uključen", "zawiera", "înclus", "incluz", "включ", "уключан",
    "включва", "tartalmaz", "sisält", "sisällä", "inkluder", "innehåll",
    "içerm", "dahil", "يشمل", "تضمن", "شامل", "शामिल", "অন্তর্ভুক্ত",
    "அடங்க", "รวม", "jumuishi", "termasuk", "bao gồm", "포함", "ներառ",
    "მოიცავ", "περιλαμβάν", "כולל", "समावेश",
]

# 价格词族。
_PRICE = [
    "price", "prix", "preis", "prijs", "precio", "prezzo", "preço",
    "cena", "çmim", "τιμή", "سعر", "قیمت", "цено", "цена", "цената",
    "hinta", "pris", "ราคา", "விலை", "가격", "価格", "মূল্য", "preu",
]

# 价外 / 排除词族：块内出现即说明方向正确，放行。
_EXCLUSION = [
    "exclu", "outside", "außerhalb", "buiten", "hors prix", "fuori",
    "fuera", "خارج", "вне", "извън", "εκτός", "बाहर", "বাইরে", "বাইরের",
    "بیرون", "kənar", "eksterne", "ekster", "ulkopuolinen", "ulkopuoli",
    "kívüli", "դուրս", "გარეთ", "di luar", "jashtë", "poza", "brez",
    "ngoài", "வெளியே", "බාහිර", "price-exclusive", "price exclusive",
    "exclusive of", "excluído", "esclusa", "escluso",
]

# 否定词窗口：出现在包含词前后小窗口内，视为「不包括」正确否定句。
_NEG = [
    "не", "ніje", "nije", "nie", "niet", "nicht", "não", "non", "nu ",
    "nuk", "không", "tidak", "নয়", "না", "नहीं", "नही", "नहि", "ไม่",
    "இல்லை", "නොවේ", "de no", "не укл", "па ", "אינו", "չի ", "არ ",
    "nem ", "ei ", "ikke", "inget", "není", "neni", "ni ", "inte",
    "하지 않", "지 않", "않", "neza", "neukl", "nie w", "ne vključen",
    "no ", "non ", "não ", "no incl", "non comp",
]


def _norm(text):
    return "".join(c for c in unicodedata.normalize("NFD", text or "")
                   if not unicodedata.combining(c)).casefold()


def _stem_hit(stems, text):
    low = _norm(text)
    return next((s for s in stems if _norm(s) in low), None)


def _negated(inclusion, text):
    """包含词前后窗口内是否带否定词（正确的「不包括」句）。"""
    low = _norm(text)
    idx = low.find(_norm(inclusion))
    if idx < 0:
        return False
    window = low[max(0, idx - 10):idx + len(_norm(inclusion)) + 10]
    return any(_norm(n) in window for n in _NEG)


def evaluate(mblocks, tblocks):
    """纯函数：返回 [(块号, 明细)]；供自检臂直测。"""
    findings = []
    if len(tblocks) != len(mblocks):
        return findings
    for i, mb in enumerate(mblocks):
        if "价外税" not in mb:
            continue
        tb = tblocks[i] or ""
        inc = _stem_hit(_INCLUSION, tb)
        price = _stem_hit(_PRICE, tb)
        if not inc or not price:
            continue
        if _stem_hit(_EXCLUSION, tb) or _negated(inc, tb):
            continue
        findings.append((i, "第%d块「价外税」译文同时出现包含词「%s」与价格词"
                         "「%s」，且无排除/否定成分，疑似价外税写反为"
                         "「含在价内」：%s"
                         % (i + 1, inc, price, tb.strip()[:90])))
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
            for idx, detail in evaluate(mblocks, art.blocks(lg)):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug), detail)
