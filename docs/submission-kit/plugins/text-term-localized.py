# -*- coding: utf-8 -*-
"""P31：本土概念必须用本语术语，不得照抄英文（拉丁语向补位）

P30 靠字符集只能查非拉丁语向；本条用策略库 lexicons 表（term-localization）覆盖荷/丹/瑞典/
捷克等拉丁语向——它们照抄英文时字符集判据完全看不见。

v2（REG301 es 回流）：旧实现用 `(?![A-Za-z])` 判词边界，把 `importándose`
里的 `import` 当成独立英文词（`á` 不属 A-Za-z）。现改为 Unicode 词边界
`(?<![^\\W_])…(?![^\\W_])`，重音字母、变音字母都算词内字符；真正的独立
英文词仍照报。
"""
import re

from plugins._lexicon import term_localization

RULE = "P31"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"
ENABLED = True

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['body']}

_TERM_RE_CACHE = {}
_IMAGE_RE = re.compile(r"!\[[^\]]*\]\([^)]*\)")


def _term_hits(table, lang, body):
    """English terms still used where this language has its own word.

    `table` = {英文术语: {语向: 本语词形}}。图片引用先剥离；词边界按
    Unicode 字母判，不能用 ASCII 字母集。
    """
    t = _IMAGE_RE.sub("", body or "")
    out = []
    for eng, per_lang in table.items():
        local = per_lang.get(lang)
        if not local:
            continue
        pat = _TERM_RE_CACHE.get(eng)
        if pat is None:
            pat = _TERM_RE_CACHE[eng] = re.compile(
                r"(?<![^\W_])%s(?![^\W_])" % re.escape(eng), re.I)
        if pat.search(t):
            out.append((eng, local))
    return out


RATIONALE = {
    RULE: "v1.21 实测：nl/da/sv/cs 四语把「保税仓」写成 bonded warehouse（照抄"
                    "英文），而本语有 bonded-opslag / bondedlager / bondedlager 一类"
                    "固定词形；这些语向全用拉丁字母，P30 的字符集判据一点都看不见。"
                    "映射表在策略库 term-localization 词表里，新增一组词只改数据、不改判据。"
                    "档位 warning：行业借词（e-commerce、HS code）在部分语向确属惯例，"
                    "交人工裁定，判据只把「本语已有词形却用了英文」的事实摆出来。"
                    "v2（REG301 2026-11-27 实测）：es 的 `importándose`（进口、被进口）"
                    "被旧 ASCII 边界误判为独立英文 `import`，逐篇 warning 无法收敛；"
                    "改 Unicode 边界后同一句不再命中，独用 `import` 仍命中。",
}


def run(view, emit):
    table = term_localization(view)
    for art in view.articles:
        for lg in sorted(art.parsed):
            for eng, local in _term_hits(table, lg, art.body(lg) or ""):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "术语未本地化: 出现英文 %r，本语言应写作 %r" % (eng, local))


def review(finding, view):
    return finding
