# -*- coding: utf-8 -*-
"""P122：法规正文块首「编号」与后续文字之间缺分隔（error）

REG320（药品试验数据保护实施办法，47 译语）人工逐字节核对实证：尼泊尔语与
僧伽罗语的附表分类行曾疑似写成「编号紧跟正文」（`3.4其他生物制品…`），逐字节
核对后确认有半角空格、属误判——但这次核对暴露了机检盲区：没有任何判据检查
「块首编号与正文之间是否有分隔」，而附表分类行恰好是编号+分类名的高发位置，
一旦真的粘上，P36 会把它剥成一个数字串，数字锚与分类号同时丢失。
本条只判「块首编号后直接跟字母」这一形态：`3.4Ander…` / `1Klas…`；
`3.1　境外…`（带 U+3000）、`Klas 3\u3000…`（编号不在块首）、`6年`（CJK 量词）
均放行。zh 母版块首用 `3.1　`，跳过 zh。
v2（REG367 回流）：法语落款 `1er décembre 2026` 的 `1er`（premier 序数缩写）
被旧式判成「编号 1 与正文 er 粘连」。放行已知序数后缀（er/re/ème/st/nd/rd/th
等）后接词界的形态，保留对 `3.4Other` / `1Klas` 真粘连的拦截。
"""
import re

RULE = "P122"
RULES = [RULE]
PHASE = 60
CATEGORY = "numbers"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG320 本轮 47 语附表逐块核对实证：ne/si 附表分类行被怀疑写成"
           "「3.4其他生物制品…」这种编号紧跟正文的形态，人工逐字节核对后确认"
           "块首编号后有半角空格、属误判。误判本身暴露了盲区——既有 P 系只比对"
           "数字是否还在，不检查块首编号与正文之间有没有分隔；真粘上时 P36 会把"
           "`3.4Ander` 剥成数字串，分类号与数字锚一起丢失且不报错（REG320 首轮"
           "附表行曾被判成有序列表，说明块首形态确实是事故高发点）。本条只拦"
           "「块首编号后直接跟字母」这一形态，放行 U+3000 分隔、编号不在块首的"
           "行以及 CJK 量词（`6年`）。"
           "v3（存量体检 2026-12-21）：非拉丁文字的本语序数/类别后缀同属完整词形——"
           "ta `2026ஆம் ஆண்டு`/`154ஆம் பிரிவு`（序数 ஆம்）、bn `5টি`/`21শে`"
           "（类别 টি / 序数 শে）、ur `2026ء`（纪元 ء）被旧口径判「编号与正文粘连」"
           "（7 篇 8 条假红）。放行 ஆம்/ஆவது/வது/শে/তম/টি/টা/ء 后缀，"
           "真粘连 `3.4Other`/`1Klas`/`5Klas` 仍报。",
}

# 块首编号后直接跟字母：3.4Ander / 1Klas / 5,1Vaccine
# REG367 回流：法语序数缩写 `1er décembre 2026`（premier）被旧式判成「1 与 er 粘连」。
# 放行已知序数后缀（er/re/ère/ème/eme/st/nd/rd/th/º/ª）后接词界的形态，
# 真粘连 `3.4Other` / `1Klas` 仍报；数字后跟普通词首字母（非序数）仍报。
_ORDINAL_SUFFIX = (r"er|re|ère|ème|eme|st|nd|rd|th|º|ª|e"
                   r"|ஆம்|ஆவது|வது|শে|তম|টি|টা|ء")
_GLUE = re.compile(
    r"^\s*(\d+(?:[.,]\d+)?)(?=[^\W\d_])(?!(?:%s)(?![^\W\d_]))" % _ORDINAL_SUFFIX,
    re.I)


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        for lg in sorted(art.parsed):
            if lg in ("zh", "ja", "ko"):
                continue
            for block in art.blocks(lg) or []:
                m = _GLUE.match(block)
                if not m:
                    continue
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "块首编号 %s 与后续正文之间缺分隔（应写 `%s` + 空格/U+3000，"
                     "否则会被剥成数字串、分类号与数字锚一并丢失）"
                     % (m.group(1), m.group(1)))


