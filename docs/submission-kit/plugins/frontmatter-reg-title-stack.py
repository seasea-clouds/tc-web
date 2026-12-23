# -*- coding: utf-8 -*-
"""R26 v2：法规标题不得写成「机构缩写 + 文号数字 + 名词堆叠」的文号式题录。

v2 修订（2026-11-25 全库把关回流）：zh 母版官方题名「海关总署公告2025年第257号
（关于…的公告）」是官方原文逐字保留对象，文号数字是法定标识串的一部分，
按 README「官方题名逐字保留」铁律不得判红。v1 对 zh 母版一律调用
title_violations() 导致 9 篇官方题名误伤。v2 只对中国母版（zh）豁免，
译语标题仍按文号式堆叠判（译语应写自然法规名，文号由 doc_number 展示）。
"""
import re

RULE = "R26"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["frontmatter"]}

RATIONALE = {
    RULE: "2026-11-25 REG284 回流（文号式题录）；v2 同日全库把关回流："
          "zh 母版官方题名带文号属官方原文逐字保留（如「海关总署公告2025年第257号"
          "（关于…的公告）」），v1 对 zh 也判红致 9 篇误伤；v2 豁免 zh 母版，"
                    "只判译语标题的文号式堆叠。"
                    "REG346 阶段3回流（2026-12-01）：fi/hr/sl 按统一出稿规格写"
                    "「法规名 (2021, 修订词)」，其中 asetus/Uredba 属 _DECREE_STEMS，"
                    "v2 的 `_BARE_NUM_RE.search` 把修订年份 2021 当文号数字，"
                    "三条合规题名误报。v3 改为年份（_YEAR_RE）不参与堆叠判定，"
                    "文号（284/739）仍照拦。",
}

_LEADING_ABBRS = ("gacc", "nmpa", "samr", "cnipa", "mee", "mofcom", "moa")
_DECREE_STEMS = (
    "decree", "dekret", "decreto", "besluit", "keputusan", "ordonnance",
    "orden", "ordenanza", "uredba", "asetus", "beslut",
    "уредба", "указ", "приказ", "qarar", "qərar", "karar", "decizie",
)
_DECREE_STEM_RE = re.compile(r"(?i)\b(?:" + "|".join(_DECREE_STEMS) + r")\b")
_BARE_NUM_RE = re.compile(r"(?<!\d)(\d{3,})(?!\d)")
_YEAR_RE = re.compile(r"^(19|20|21)\d{2}$")


def title_violations(title):
    problems = []
    low = title.casefold().strip()
    if not low:
        return problems
    first = low.split()[0].rstrip(",:") if low.split() else ""
    if first in _LEADING_ABBRS:
        problems.append("标题不得以机构缩写起头（如 GACC）；应写本语自然法规名，发布机构由 issuer 字段单独展示")
    if _DECREE_STEM_RE.search(low):
        # REG346 v3：修订年份（`2021`）不是文号；旧口径只看「有 3 位以上数字」
        # 就把「asetus (2021, muutettu)」这类合规题名判成文号式堆叠。
        if any(not _YEAR_RE.match(m.group(1))
               for m in _BARE_NUM_RE.finditer(low)):
            problems.append("标题不得写成「法规名 + 文号数字」堆叠形状；法规名应自然成文，文号由 doc_number 字段展示")
    for match in _BARE_NUM_RE.finditer(low):
        if not _YEAR_RE.match(match.group(1)):
            problems.append("标题不得夹带文号数字 %s；文号由 doc_number 字段单独展示" % match.group(1))
            break
    return problems


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        for lg in sorted(art.parsed):
            if lg == "zh":  # v2：zh 母版官方题名逐字保留，豁免
                continue
            title = str((art.fm(lg) or {}).get("title") or "")
            for msg in title_violations(title):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug), msg)


