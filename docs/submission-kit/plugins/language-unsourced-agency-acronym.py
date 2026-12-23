# -*- coding: utf-8 -*-
"""R64：译文凭空补出「国际原子能机构（IAEA）」等机构缩写

REG396《原子能法》47 语人工终审实证：母版第 50 条只写「核进口保障监督」
（safeguards），未出现任何国际机构；译语却把「保障监督」扩写成
「IAEA safeguards」，凭空引入第三方主体：
  sq `garancitë e MAAE-së për importin bërthamor`、
  hy `ՄԱԳԱՏԷ-ի երաշխիքների`、
  be `гарантый МАГАТЭ`、
  cs `záruk MAAE`、sk `záruk MAAE`、sl `nadzora MAAE`。
字形合法、术语契约不涉及，S08/S09/S11 全绿，只有逐语直读才能抓。

判据：逐块对齐 zh 母版。译文块出现 IAEA 族缩写（IAEA/MAAE/AIEA/MAEA/
МАГАТЭ/МАГАТЕ 等），而母版同块不含「国际原子能机构 / 原子能机构 / IAEA」
字样时判 error——译文不得替立法机关添加母版没有的监管主体。
母版同块确有该机构时放行。
"""
import re

RULE = "R64"
RULES = [RULE]
PHASE = 60
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG396 六语（cs/hy/be/sk/sl/sq）人工终审实证：母版第 50 条为「核进口"
          "保障监督」，未提任何国际机构，译语却写成 IAEA safeguards"
          "（MAAE / ՄԱԳԱՏԷ / МАГАТЭ）。这是「无源自造机构」缺陷族：读者会把"
          "国内保障监督义务误读为国际组织承诺，属实质错译，故判 error。"
          "判据以 zh 母版同块为基准：母版出现「国际原子能机构/原子能机构/IAEA」"
          "时放行，避免真提该机构的条目误报。",
}

# IAEA 在各语中的缩写形（大小写不敏感，按词界匹配；西里尔/亚美尼亚形按子串）
# REG391 回流（2026-12-09）：原西里尔/亚美尼亚/僧伽罗形按子串匹配，bg
# `спомагателни`（药用辅料）内含 `магате` 被误判成 IAEA 缩写，41 块假红。
# 非拉丁缩写一律加 `\b` 词界：独立成词仍报，长词子串不再误伤。
_ACRO = [r"\bIAEA\b", r"\bMAAE\b", r"\bAIEA\b", r"\bMAEA\b", r"\bIAEO\b",
         r"\bOIEA\b", r"\bМАГАТЭ\b", r"\bМАГАТЕ\b", r"\bМагатэ\b",
         r"\bՄԱԳԱՏԷ\b", r"\bමාගටේ\b"]

_ACRO_RE = re.compile("|".join(_ACRO), re.I)

# 母版放行锚：同块确提该机构时不判
_ZH_OK = ["国际原子能机构", "原子能机构", "IAEA"]


def unsourced_hits(zh_block, block):
    """纯函数：返回译文块中凭空出现的机构缩写字串列表。"""
    if not block:
        return []
    zh = zh_block or ""
    if any(tok in zh for tok in _ZH_OK):
        return []
    return sorted({m.group(0) for m in _ACRO_RE.finditer(block)})


def run(view, emit):
    for art in view.articles:
        zh_blocks = art.blocks("zh") or []
        for lg in sorted(art.parsed):
            if lg == "zh":
                continue
            blocks = art.blocks(lg) or []
            for bi, block in enumerate(blocks):
                zh_block = zh_blocks[bi] if bi < len(zh_blocks) else ""
                for hit in unsourced_hits(zh_block, block):
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "第%d块凭空补出机构缩写「%s」：母版同块未提国际原子能"
                         "机构，译文不得添加母版没有的监管主体"
                         % (bi + 1, hit))
