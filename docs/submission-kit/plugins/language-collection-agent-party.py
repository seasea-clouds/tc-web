# -*- coding: utf-8 -*-
"""R53：「由海关代征」被代理方不得写成海关 / 纳税人

REG390《增值税法》第三十二条「进口货物的增值税由海关代征」、解读段第 3
块：海关只是代征主体，税款归属与名义上的被代理方是国家（税务机关）。
人工终审实证错误方向：en 初稿「on behalf of the customs」、ar
「نيابة عن الجمارك」、he「מטעם המכס」、fa「به نمایندگی گمرک」——把
海关 itself 当成被代理方；另有把被代理方写成纳税人的同类串方向。现有
R46 是机构名称被替换成另一真实机构名，不覆盖「代征名义方」这一语义
方向；R30 只管受理/批准词形。

口径（母版同块条件化）：
  * 只取母版块含「代征」的对齐块；块数错位跳过；
  * 译文块同时出现名分/代介词族 与 海关词族或纳税人词族，且块内没有
    国家/税务机关词族（正确被代理方）→ warning；
  * v1 只判「名分介词 + 明确机关/纳税人名词」邻接；裸代词（its/his/
    its own behalf）与「secara wakil / thay mặt」类悬空形态属指代不清
    第二类缺陷，留待下一轮扩词表，本轮不判，避免误伤。
"""
import re

RULE = "R53"
RULES = [RULE]
PHASE = 40
CATEGORY = "language"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG390《增值税法》2026-12 人工终审：第三十二条「进口货物的"
          "增值税由海关代征」，海关是代征主体，被代理方为国家/税务机关。"
          "实证反向：en on behalf of the customs、ar نيابة عن الجمارك、"
          "he מטעם המכס、fa به نمایندگی گمرک，把海关本身写成被代理方；"
          "同类还存在写成纳税人的串方向。R46 查机构名被替换成另一真实"
          "机构，R30 查受理/批准词形，均不覆盖代征名义方语义方向。"
          "通用化：母版「代征」锚块对齐译文后，名分/代介词族与海关词族"
          "或纳税人词族同现、且块内无国家/税务机关词族时提示人工复核。"
          "档位 warning：部分法域代征句式以介词悬空或代词承接，被代理方"
          "需结合上下文裁定；裸代词与悬空形态 v1 不判，列入下一轮扩表。",
}

# 名分 / 代介词族（on behalf of / au nom / im Namen / per conto …）。
_BEHALF = [
    "on behalf of", "behalf of", "au nom de", "au nom", "pour compte",
    "per conto", "por cuenta", "im namen", "namens", "v imenu", "u ime",
    "na ime", "za račun", "na račun", "på vegne", "räkning", "puolesta",
    "की ओर से", "सार्भिल", "சார்பில்", "வெனுவென்", "வினுவென்",
    "වෙනුවෙන්", "نمایندگی", "نيابة", "من جانب", "جانب سے", "სახელით",
    "անունից", "adına", "ในนาม", "kwa niaba", "nombre de", "מטעם", "בשם",
    "für den", "für die", "für seinen", "für ihre", "für ihn", "für sie",
    "für es", "für seinen",
]

# 海关词族（错误被代理方之一）。
_CUSTOMS = [
    "customs", "douane", "zoll", "aduana", "dogana", "gümrük", "тамож",
    "митн", "carins", "celn", "tullen", "tollen", "forodha", "kastam",
    "pabean", "hải quan", "ศุลกากร", "ரேகுவ", "சுங்கம்", "گمرک",
    "الجمارك", "מכס",
]

# 纳税人词族（错误被代理方之二）。
_TAXPAYER = [
    "taxpayer", "contribuable", "steuerzahler", "steuerpflicht",
    "contribuyente", "contribuinte", "poplatník", "adófizető", "adózó",
    "данник", "платник податку", "poreznik", "mükellef", "ödəyici",
    "tatimpagues", "contribuabil", "مكلف", "مؤدی", "करदाता", "করদাতা",
]

# 正确被代理方：国家 / 税务机关词族；块内出现即放行。
_AUTH = [
    "state", "staat", "état", "estado", "stato", "állam", "állami",
    "štát", "držav", "shtet", "statul", "الدولة", "دولت", "valtion",
    "государств", "държав", "држава", "სახელმწიფო", "հանրապետ",
    "सरकार", "राज्य", "serikali", "devlet", "authority", "fisc",
    "fisco", "fiscus", "fiskus", "tax authority", "tax authorities", "mamlaka ya kodi",
    "администрац",
    "орган", "fisk", "erario", "dienst", "belastingdienst", "அதிகாரி",
    "behörde", "behörden",
    # Hebrew：מדינה（国家）、רשות/רשויות（机关）、אוצר（财政/国库）；
    # 前缀 ה/ב/ל/מ 粘连时裸词干仍为子串（המדינה ← מדינה）。
    "מדינה", "רשות", "רשויות", "אוצר",
    # REG436《海关确定进出口货物计税价格办法》第三条回流（2026-12-14，
    # 12 句全库实证）：hr porezni tijelo（税务机关，porezn 形容词词干，
    # 不匹配裸 porez/porezi 的「税」义）、sl davčni organ（davčn 词干，
    # 不匹配 davki/davek 的「税」义）、tr vergi dairesi（税务局整形）、
    # ar مصلحة الضرائب（税务局整形；裸 الضرائب＝税收泛指不收，防
    # 「进口税收」被误当被代理方放行）。
    "porezn", "davčn", "vergi dairesi", "مصلحة الضرائب",
]


def _hit(stems, text):
    low = (text or "").casefold()
    return next((s for s in stems if s.casefold() in low), None)


# 裸代词承接（its/his/essi/deze/عنها/خود…）：被代理方未点名，属指代不清
# 第二类缺陷，v1 不判，留待下一轮结合上下文扩表。
_PRONOUN = [
    "di essi", "di essa", "di esso", "di queste", "deze", "diese", "dieses",
    "son compte", "her behalf", "his behalf", "its behalf", "their behalf",
    "own behalf", "عنها", "عنه", "خود", "তার", "அதன்", "எனது", "එහි",
    "آپنی", "اپنی", "его", "её", "їх", "nijeg", "njezin",
]


def _clauses(text):
    """按分号 / 换行切分句，名分介词的被代理方在同一句内判定。"""
    return [c.strip() for c in re.split(r"[;；\n]+", text or "") if c.strip()]


def evaluate(mblocks, tblocks):
    """纯函数：返回 [(块号, 明细)]；供自检臂直测。每块只保留首条命中。"""
    findings = []
    seen = set()
    if len(tblocks) != len(mblocks):
        return findings
    for i, mb in enumerate(mblocks):
        if "代征" not in mb:
            continue
        for clause in _clauses(tblocks[i] or ""):
            behalf = _hit(_BEHALF, clause)
            if not behalf:
                continue
            if _hit(_PRONOUN, clause):
                continue
            customs = _hit(_CUSTOMS, clause)
            party = customs or _hit(_TAXPAYER, clause)
            if not party:
                continue
            if _hit(_AUTH, clause):
                continue
            if i in seen:
                continue
            seen.add(i)
            findings.append((i, "第%d块「代征」名分介词「%s」挂靠在 %s 词族"
                             "「%s」上，且该句内无国家/税务机关被代理方；母版"
                             "被代理方为国家：%s"
                             % (i + 1, behalf,
                                "海关" if customs else "纳税人",
                                party, clause[:90])))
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
