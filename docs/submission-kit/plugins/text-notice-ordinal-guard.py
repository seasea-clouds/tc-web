# -*- coding: utf-8 -*-
"""P121：法规正文块以 Markdown 有序列表标记开头（error）

REG320（NMPA 2026 年第 47 号公告《药品试验数据保护实施办法》）47 语人工审核
实证：译文把公告「一、二、三」写成 `1. / 2. / 3.`，Markdown 把它们解析成有序
列表块，与本语正文块结构不符，引发 P21/P22/P23/P26 共 521 条级联报错（首轮
773 error / 40 warning 的主因）。既有 P21/P22/P26 只报「块被解析成列表」的
后果，缺一条直接指向成因的前置判据：条目编号不得写成 `N.` / `N)`。
本条只拦法规正文中「整块以编号标记开头」的情形；落款日期块（`15. Mai 2026`
一类纯日期行）与附表分类号块（`3.1　…`）不属于条目编号，均放行。
"""
import re

RULE = "P121"
RULES = [RULE]
PHASE = 60
CATEGORY = "text"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG320 本轮 47 译语齐备后的机检实证：773 error 中 521 条由 P21/P22/"
           "P23/P26 级联报出，根因是译文把公告「一、二、三」写成 Markdown 有序"
           "列表标记 `1. / 2. / 3.`，整块被解析成列表。既有判据只描述「块被解析"
           "成列表」这一后果，作者要反推成因才知道该改哪里；德/克/塞/斯洛文尼亚"
           "语落款 `15. Mai 2026` 也被同一条连锁误伤，说明「行首编号」需要与"
           "「条目编号」分开判。本条前置到成因层：法规正文整块以 `N.` / `N)` 开头"
           "即报，并显式放行落款纯日期块与带小数点的附表分类号块（`3.1　…`），"
           "使级联在源头就被拦住。zh 母版用「一、二、三」，不受影响。"
           "REG442（2026-12-17 维护者线）：日号+月名+年三连起首的整句"
           "（fi「1. tammikuuta 2022 alkaen…」）同形是日期不是条目编号，按日期放行；"
           "真条目编号不以「实词紧跟四位年」开头，全库探针 0 误放。",
}

# 整块以条目编号开头：N. / N) + 空白（半角空格或 U+3000）
_ORD = re.compile(r"^\s*(\d{1,2})[.)][ \u3000]")
# 落款纯日期块：数字 + 点 + 月份名 + 年（可带尾点）
_DATE_LINE = re.compile(
    r"^\s*(?:\*\*)?(?:\d{1,2}\.\s*[^\W\d_][^\n]{0,24}?\s*\d{4}\.?"
    r"|[\d]{4}\.\s*\d{1,2}\.\s*\d{1,2}\.?)\s*$")
# REG442 回流（2026-12-17 维护者线）：「日号. + 月名(≥3) + 四位年」三连起首的
# 整句（fi「1. tammikuuta 2022 alkaen…」、cs「1. ledna 2022 …」）同形是日期
# 而非条目编号，按日期放行；真条目编号（「3. This Measures shall…」）不以
# 「实词紧跟四位年」开头，全库 17183 份 reg mdx 探针 0 真列表误放。
_SENT_DATE = re.compile(
    r"^\s*(?:\*\*)?\d{1,2}\.\s+[^\W\d_]{3,}\s+(?:19|20)\d{2}(?!\d)")


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        for lg in sorted(art.parsed):
            for block in art.blocks(lg) or []:
                m = _ORD.match(block)
                if not m:
                    continue
                if _DATE_LINE.match(block) or _SENT_DATE.match(block):
                    continue
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "正文块以有序列表标记 %s 开头（条目编号写成 `N.` / `N)` 会被"
                     "Markdown 解析成列表块，触发 P21/P22/P23/P26 连锁；改用"
                     "（1）/1）或本语条目形）" % m.group(1))


