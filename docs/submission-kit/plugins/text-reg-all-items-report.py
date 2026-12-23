# -*- coding: utf-8 -*-
"""R41：B22「全项目检验报告」被缩成部分项目

REG298 审计发现 ro 把「全项目检验报告」译成「所有要求/部分项目」；块结构、
字数、术语表都不红，但检验范围被实质缩小。本条以中文母版含「全项目检验报告」
的块为锚，逐语同块序要求出现「全部/完整/所有」类限定，禁止「部分/局部」类
限定；缺全量词或见部分词即报 error。

只在该锚块存在时启用，避免误伤没有「全项目」表述的法规。
"""
RULE = "R41"
RULES = [RULE]
PHASE = 60
CATEGORY = "text"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG298 逐语审计实证（2026-11-27）：B22「全项目检验报告」被 ro 缩成"
          "「所有要求」、被部分语向缩成「部分项目」。范围缩小不触发任何旧判据，"
          "只能靠块级全量/部分词形共现来拦。锚点绑「全项目检验报告」整句，"
          "不绑泛化的「检验报告」，避免误伤只要求部分项目的条款。",
}

_ALL = (
    "all item", "all-item", "all test", "all requirement", "full",
    "complete", "entire", "whole", "total", "alle", "allem", "gesam",
    "vollst", "sämtlich", "tout", "tous", "toute", "toutes", "complet",
    "intégral", "total", "todos", "todas", "completo", "completa",
    "tutti", "tutte", "tota", "totaal", "volledig", "wszystk", "pełn",
    "komplet", "všech", "všech", "cel", "celý", "celá", "celé",
    "全部", "全項目", "全项目", "すべて", "全て", "전체", "전 항목",
    "모든", "semua", "seluruh", "tüm", "bütün", "ամբողջ", "ամբող",
    "ყველა", "כל", "جميع", "كل", "تمام", "همه", "सभी", "सारे",
    "সমস্ত", "সকল", "සියලු", "அனைத்த", "அனைத்து", "అన్ని",
    "ಎಲ್ಲಾ", "എല്ലാ", "toàn bộ", "tất cả", "toàn", "öň", "doly",
    "пълен", "всички", "цялост", "все", "всех", "полн", "повн",
    "усі", "поўн", "усе", "сай", "бүх", "бүкіл", "толық", "барлық", "সব", "tot", "samtlige", "fuldstændig", "όλω", "kaikki", "ensemble", "svih", "sve", "valamenny", "բոլոր", "सबै", "tutur", "úpln", "vseh", "vse", "gjitha", "свих", "све", "vyote", "ทุก", "всіх", "всі",
    # 站方 11-29 清单回流：REG298 词表覆盖不全，11 语实测全量词干
    "tam", "מלא", "cjelovit", "სრულ", "전항목", "पूर्ण",
    "සම්පූර්ණ", "plotë", "kamili", "πλήρη", "সম্পূর্ণ",
    "πλήρων", "সামগ্রিক",
)

_PARTIAL = (
    "partial", "partiel", "partielle", "partiels", "partielles",
    "parcial", "parciais", "parziale", "parziali", "gedeeltelijk",
    "gedeeltijke", "teilweise", "teilweis", "częściow", "część",
    "części", "čiastoč", "čiastočný", "částeč", "částečn", "delvis",
    "delt", "delvist", "osittain", "osittainen", "kısmi", "qismən",
    "جزئي", "جزئی", "بخشی", "kismi", "sebagian", "sebahagian",
    "บางส่วน", "một phần", "భాగ", "ಭಾಗ", "അംശ", "பகுதி",
    "আংশিক", "भाग", "आंशिक", "කොටස්", "частич", "частков", "част",
    "делум", "части", "частичен", "частична", "частично", "частково",
    "часткова", "частковы", "часткова",
)


def _has_any(text, tokens):
    low = text.lower()
    return any(t in low for t in tokens)


def run(view, emit):
    for art in view.articles:
        zblocks = art.blocks("zh")
        if not zblocks:
            continue
        idx = None
        for i, b in enumerate(zblocks):
            if "全项目检验报告" in b:
                idx = i
                break
        if idx is None:
            continue
        for lg in sorted(art.parsed):
            if lg == "zh":
                continue
            blocks = art.blocks(lg)
            if idx >= len(blocks):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "全项目检验报告段缺失：母版第 %d 块存在，译文只有 %d 块"
                     % (idx + 1, len(blocks)))
                continue
            blk = blocks[idx]
            if not _has_any(blk, _ALL):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "全项目检验报告缺少全量限定：母版第 %d 块要求「全项目」，"
                     "译文同块未见 all/full/全部 类词" % (idx + 1))
            elif _has_any(blk, _PARTIAL):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "全项目检验报告被缩成部分项目：母版第 %d 块要求「全项目」，"
                     "译文同块出现 partial/部分 类限定量" % (idx + 1))


