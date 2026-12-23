# -*- coding: utf-8 -*-
"""R55：「X，是指 Y」定义句丢失系词 / 定义动词（裸冒号并列）

REG390《增值税法》第三/四/九/十六/十七条均为「本法所称 X，是指 Y」
定义句式。人工终审实证：ru/uk/be 初稿以「X это Y」裸指代承接、bn 初稿
「…পরিস্থিতিগুলো:」直接冒号罗列，丢掉定义系词/定义动词（понимается /
হলো / हैं / is / means …），定义与列举的句法边界塌成裸并列。现有判据
无人守定义句系词层：P132 只管款项标记序列，R29/R30 是机构/受理语义，
语法系词这一层是盲区。

口径（母版同块条件化，保守 v1）：
  * 只取母版块含「是指」的对齐块；块数错位跳过；
  * 逐行检查：行内出现定义指称名词词干（অর্থ/अर्थ/معنى/maana/…），
    行尾以冒号收束，且全行无系词/定义动词词干（is/est/ist/হলো/हैं/
    понимается/means …）→ warning；
  * 定义动词本身在行内即视为系词在位，放行；未入表语向词干 v1 跳过，
    不做裸冒号全局报警（列举句合法以冒号收尾）。
"""
import unicodedata

RULE = "R55"
RULES = [RULE]
PHASE = 40
CATEGORY = "language"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG390《增值税法》2026-12 人工终审：第三/四/九/十六/十七条为"
          "「本法所称 X，是指 Y」定义句式。实证系词缺失：ru/uk/be 初稿"
          "「X это Y」以裸指代承接，bn 初稿「…পরিস্থিতিগুলো:」冒号"
          "裸罗列，定义系词/定义动词（понимается/হলো/हैं/is/means）"
          "脱落，定义与列举句法边界塌成并列。P132 只管款项标记序列，"
          "R29/R30 为机构/受理语义，定义句系词层无人守。通用化：母版"
          "「是指」锚块对齐译文后，定义指称名词 + 行尾冒号 + 全行无系词/"
          "定义动词时提示人工复核；定义动词在位即放行。档位 warning："
          "各语系词形态分歧大，v1 只入证据语向词干，未入表语向跳过，"
          "不做裸冒号全局报警。",
}

# 定义指称名词词干（「意义/所指」名词，本身不是系词）。
_INTRO_NOUN = [
    "অর্থ", "अर्थ", "معنى", "maana", "பொருள்", "අර්ථ", "maksud",
]

# 系词 / 定义动词词干：行内出现即视为定义链接在位。
_COPULA = [
    "is", "are", "est", "ist", "sind", "son", "è", "είναι", "হলো", "হয়",
    "हैं", "हुन्", "होता", "होती", "यानी", "понимается", "понимаються",
    "означает", "означае", "ներառ", "լինի", "არის", "means", "mean",
    "signifie", "bedeutet", "significa", "betekent", "berarti",
    "bermaksud", "பொருள்பட", "හැඳින්වේ", "වේ", "defined", "se entiende",
    "s'entend", "znači", "estatus", "statu",
]

_COLON = (":", "：")


def _norm(text):
    return "".join(c for c in unicodedata.normalize("NFD", text or "")
                   if not unicodedata.combining(c)).casefold()


def _hit(stems, text):
    low = _norm(text)
    return next((s for s in stems if _norm(s) in low), None)


def evaluate(mblocks, tblocks):
    """纯函数：返回 [(块号, 行号, 明细)]；供自检臂直测。"""
    findings = []
    if len(tblocks) != len(mblocks):
        return findings
    for i, mb in enumerate(mblocks):
        if "是指" not in mb:
            continue
        lines = (tblocks[i] or "").splitlines()
        for ln, line in enumerate(lines, start=1):
            stripped = line.strip()
            if not stripped or not stripped.endswith(_COLON):
                continue
            if not _hit(_INTRO_NOUN, stripped):
                continue
            if _hit(_COPULA, stripped):
                continue
            findings.append((i, ln, "第%d块第%d行定义句「%s」以指称名词起头、"
                             "冒号收束，但全行未见系词/定义动词，疑为裸并列：%s"
                             % (i + 1, ln,
                                _hit(_INTRO_NOUN, stripped),
                                stripped[:80])))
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
            for idx, ln, detail in evaluate(mblocks, art.blocks(lg)):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug), detail)
