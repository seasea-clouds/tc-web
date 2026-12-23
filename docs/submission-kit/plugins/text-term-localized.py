# -*- coding: utf-8 -*-
"""P31：本土概念必须用本语术语，不得照抄英文（拉丁语向补位）

P30 靠字符集只能查非拉丁语向；本条用策略库 lexicons 表（term-localization）覆盖荷/丹/瑞典/
捷克等拉丁语向——它们照抄英文时字符集判据完全看不见。

v2（REG301 es 回流）：旧实现用 `(?![A-Za-z])` 判词边界，把 `importándose`
里的 `import` 当成独立英文词（`á` 不属 A-Za-z）。现改为 Unicode 词边界
`(?<![^\\W_])…(?![^\\W_])`，重音字母、变音字母都算词内字符；真正的独立
英文词仍照报。

v3（REG362 回流）：官方英文系统名/声明串（策略库 `official-en-literal`）
逐字保留，不属「术语未本地化」。中国海关「金关二期」各语正文以
`Golden Customs II` 括注官方名，旧版把 `customs` 判成未本地化英文词，
16 语同时报 warning 且无法靠改写收敛（改译名反而丢官方称谓）。现先按
`official_en()` 正则剥离这些串，再跑词表比对。

v4（REG419 2026-12-21 回流）：官方网址 `https://online.customs.gov.cn/...`
里的域名 `customs` 被判成未本地化英文，47 语稳定误报 46 条且无法靠改写收敛
（改网址会指向错误地址）。全库 26867 份 mdx 反证：`customs` 在 URL/FQDN 内
命中 479 处（全为 online.customs.gov.cn 官方域名），裸词真命中 7306 处；
`bonded`/`import`/`export` 在 URL 内 0 处。改为先整体掩码 URL/FQDN/邮箱
再比对，只消除域名内误报，正文裸词照报。
"""
import re

from plugins import _lexicon
from plugins._lexicon import term_localization

RULE = "P31"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['body']}

_TERM_RE_CACHE = {}
_IMAGE_RE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
# v4（REG419）：URL/FQDN/邮箱掩码。域名里的英文词（customs.gov.cn 的
# customs）是网址组成部分，不是「照抄未本地化的术语」，改译会指向错误地址。
_URL_RE = re.compile(
    r"https?://[^\s<>\)\]\},]+|www\.[^\s<>\)\]\},]+|"
    r"\b[A-Za-z0-9][A-Za-z0-9-]*(?:\.[A-Za-z0-9-]+)+\.[A-Za-z]{2,}\b|"
    r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b",
    re.I)


def _forms(local):
    """词形规整为列表：兼容整形层元组、单串、串内 | 分隔变体。"""
    if isinstance(local, (list, tuple)):
        return [str(x).strip() for x in local if str(x).strip()]
    return [x.strip() for x in str(local or "").split("|") if x.strip()]


def _term_hits(table, lang, body, official=None):
    """English terms still used where this language has its own word.

    `table` = {英文术语: {语向: (本语词形, ...)}}。图片引用先剥离；词边界按
    Unicode 字母判，不能用 ASCII 字母集。
    """
    t = _IMAGE_RE.sub("", body or "")
    # v4：先掩码 URL/FQDN/邮箱，域名内英文词不是术语未本地化。
    t = _URL_RE.sub(" ", t)
    # v3：先剥离官方英文串（系统名、官方声明整句），它们按规则逐字保留。
    if official is not None:
        t = official.sub(" ", t)
    out = []
    for eng, per_lang in table.items():
        forms = _forms(per_lang.get(lang))
        if not forms:
            continue
        # v3（REG319 zh/47 语回流）：词表里存在「本语词形 = 英文原词」的自反条目
        # （如 yuan→各语仍写 yuan），这类条目没有本地化要求，报了只会输出
        # 「出现英文 'yuan'，本语言应写作 'yuan'」的自相矛盾 warning。
        # 任一登记形与英文相同（忽略大小写与首尾空白）即视为无需本地化，跳过。
        if any(f.casefold() == eng.strip().casefold() for f in forms):
            continue
        pat = _TERM_RE_CACHE.get(eng)
        if pat is None:
            pat = _TERM_RE_CACHE[eng] = re.compile(
                r"(?<![^\W_])%s(?![^\W_])" % re.escape(eng), re.I)
        if pat.search(t):
            out.append((eng, forms[0]))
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
                    "改 Unicode 边界后同一句不再命中，独用 `import` 仍命中。"
                    "v3（REG362 2026-12-03 实测）：ca/cs/da/el/hr/hu/id/it/ms/nl/no/"
                    "pl/ro/sv/th 等 16 语的「金关二期」写成 `Golden Customs II` 括注，"
                    "`customs` 被 P31 判成未本地化英文；把译名换成意译反而丢掉海关"
                    "官方系统名。改为按 `official-en-literal` 先剥离官方英文串再比对，"
                    "词表登记 `Golden Customs`/`Gold Customs` 两个基串，各语黏着部分"
                    "（φάσης、fase、fáze II）不受影响。"
                    "v4（REG419 2026-12-21 实测）：官方网址 `https://online.customs.gov.cn/` "
                    "里的域名 `customs` 被判成未本地化英文，47 语稳定报 46 条且改译会指向"
                    "错误网址、无法收敛。全库 26867 份 mdx 反证：`customs` 在 URL/FQDN 内 "
                    "479 处（全为官方域名），裸词真命中 7306 处；`bonded`/`import`/`export` "
                    "在 URL 内 0 处。改为先整体掩码 URL/FQDN/邮箱再比对，只消除域名误报，"
                    "正文裸词照报。",
}


def run(view, emit):
    official = _lexicon.official_en_re(view)
    table = term_localization(view)
    for art in view.articles:
        for lg in sorted(art.parsed):
            for eng, local in _term_hits(table, lg, art.body(lg) or "",
                                            official):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "术语未本地化: 出现英文 %r，本语言应写作 %r" % (eng, local))


