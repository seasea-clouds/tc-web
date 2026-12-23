# -*- coding: utf-8 -*-
"""P30：非拉丁文字语向的正文不得夹用普通英文原词

中文母版写「保税」，ja/ko/es/ar 等各自本地化了，但 30 多个语言正文里保留了
bonded（bonded 台账 / bonded 仓）——同一术语有的翻译、有的照抄英文。
"""
import re

from core.consts import (
    LATIN_SINGLE_SUSPECT, NON_LATIN_SCRIPT_LANGS, _LATIN_WORD_RE,
)
from plugins._lang import latin_residue
from plugins._lexicon import latin_allow, latin_taxon
from plugins import _lexicon

RULE = "P30"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['body']}

RATIONALE = {
    RULE: "v1.20 实测：同一批 48 语稿里 bonded 一词有 12 语译了、30 语照抄，"
                    "读者在同一篇里看到「保税仓」与「bonded 仓」两种写法。判据只在"
                    "非拉丁文字语向生效——拉丁语向的英文残留归 P52（那里能按本语词形"
                    "判「该译没译」，这里只能判「不该出现拉丁词」）。I12 把 1 次 ≥2 扫描"
                    "＋6 次逐词扫描合并为一次 latin_residue，实测调用数从 7 降到 1。"
                    "v2.26 起按**结构**豁免法定拉丁串（学名/双语名标注/官方议定书名/"
                    "附件名），并对「48 语同块一致 + 母版也有」的串整串放行——这两条"
                    "都不依赖篇目，也不依赖词表枚举完整。连续 ≥6 个拉丁词的整句也"
                    "按引用剥离：法定英文声明（`Chia seed to be exported to China "
                    "shall be packed…`）没有稳定字面量，逐条登记永远追不上新公告；"
                    "整段漏译不归本判据管（word-level 判据只管夹用单字），由人工"
                    "语义审计兜底。"
                    "v2.27（REG323 回流）：法定代号 CP-9/PCN/PSU/POM/PET/CJ-B1-P22"
                    " 在 48 语里逐字一致，却仍被 22 个语向连同母版一起报「夹用"
                    "英文原词」。三个成因：① 交集按**块**取，语块边界一错就丢词；"
                    "② 词元按连字符拆开，与 latin_residue 的 `CJ-B1-P22 → cj-b`"
                    " 口径不一致，算出的词元下游根本不产生；③ 本语格后缀/连接符"
                    "会把代号黏成新词元（ka `PS-ის`、sr `UV-заштиту`、no "
                    "`PCN-plast`），「每个语向都有」的严格交集因此整批漏放。"
                    "改为「母版互锁 + 至少 3 个语向逐字沿用」：母版里有（法定串"
                    "的来源）、多数语向沿用（不是某一语的孤立写法）即放行；"
                    "真正的英文残留只有本位语自己用、母版没有，仍照报。"
                    "v2.28（REG323 收口）：两字母全大写树脂/材料代号（PC/PE/PP/"
                    "PS/UV）是 `_LATIN_WORD_RE` 的盲区——该正则 3 字符起步，"
                    "母版「PC、PS、PET」里的 `PS` 进不了母版词集，母版互锁对"
                    "这批代号整批失效（ka `PS-დან` 仍报 ps）。补一路 `_ABBR_RE`"
                    "（前后不接字母、两个全大写 ASCII）与主路并集；母版没有的"
                    "`UV` 照报（sr 已改本语词形「од ултраљубичастог зрачења」）。"
                    "v2.29（E-03 回流 2026-12）：合法双名法学名与未本地化英文"
                    "混在一条 warning 里，导致 warning 数无法作为交付门槛"
                    "（E-03 一篇 75 条 warning 绝大多数是 47 语保留 "
                    "Vibrio parahaemolyticus 学名——合规写法但永远清不掉）。"
                    "拆两档：**≥2 个语向逐字沿用的「属名(首字母大写) 种加词"
                    "(小写)」两词连写对**改报 info（跨语一致性是真学名的判别"
                    "锚——各语会把普通词组各自本地化，只有学名才逐字保留）；"
                    "其余照报 warning。判别负面锚：句首大写普通词组"
                    "（Bonded warehouse 只在某语逐字保留、或两词任一落在英语"
                    "功能词表）不进 info 档。判定本体不放宽，只分档。",
}


_DASH = str.maketrans({"\u2010": "-", "\u2011": "-",
                       "\u2013": "-", "\u2014": "-", "\u2019": "'"})

# v2.28：`_LATIN_WORD_RE` 要求 3 个字符起步，PC/PE/PP/PS/UV 这类两字母全大写
# 树脂/材料代号整批看不见。这里单独收一路，前后都不接字母，避免从
# `PSU`/`PET` 里切出 `ps`；只用于「母版互锁 + ≥3 语向」的放行判定。
_ABBR_RE = re.compile(r"(?<![A-Za-z])[A-Z]{2}(?![A-Za-z])")

# v2.29：双名法形态（属名首字母大写 ≥3 字符 + 种加词小写 ≥3 字符，空白分隔）。
# 属名缩写形（`V. parahaemolyticus`）归 P82；这里只收全写两词连写。
_BINOMIAL_RE = re.compile(
    r"(?<![A-Za-z./@])([A-Z][a-z]{2,})\s+([a-z]{3,})(?![A-Za-z])")
# 句首大写普通词组（Bonded warehouse / During production）不进 info 档：
# 两词任一落在英语功能词/高频普通词表即排除（只滤配对判别，不滤词元本身）。
_EN_STOP = frozenset(
    "the and for not but with from this that these those has have had was were "
    "are its his her our your their there here when while after before also all "
    "any can may will shall must into onto per via about above under over then "
    "than thus hence such same other more most less least only each every some "
    "none both either neither which what who whom whose where why how during "
    "since until because although though however therefore moreover furthermore "
    "bonded warehouse custom customs export imports import product products "
    "goods cargo items items units packaging label labels storage warehouse "
    "inspection quarantine certificate certificates license licences permit "
    "registration filing declaration announcement notice test "
    "testing".split())


def _tokens(txt):
    """拉丁词 → 小写词元集合，口径与 `latin_residue` 完全一致。

    必须逐字对齐下游：`latin_residue` 用同一个 `_LATIN_WORD_RE` 取词后只
    `lower().rstrip('-')`——`CP-9` 得 `cp`、`CJ-B1-P22` 得 `cj-b`（连字符在
    词内保留，正则遇到数字即止）。这里若再把连字符拆开，就会算出 `cj`/`b`
    这类下游永远不产生的词元，交集照样漏掉 `cj-b`。
    连字符形制（U+2010/2011/2013/2014）先规整成 ASCII `-`：否则
    `CP‑9`（U+2011）只剩两个字母，`{2,}` 门槛会整词漏掉。
    v2.28 并上 `_ABBR_RE` 的两字母全大写代号（下游 latin_residue 在
    `PS-დან` 这类带尾连字符形里本就会产出 `ps`，两路口径因此对齐）。
    """
    s = (txt or "").translate(_DASH)
    out = set()
    for w in _LATIN_WORD_RE.findall(s):
        out.add(w.lower().rstrip("-"))
    for w in _ABBR_RE.findall(s):
        out.add(w.lower())
    return out


def _verbatim_latin(art):
    """母版里出现、且被多数语向逐字沿用的拉丁串＝法定逐字保留串。

    2026-11-15：这是「学名/官方缩写」最根本的判据——不靠词表枚举。官方文本
    里的拉丁串（`Diaporthe vaccinii`、`GMT+8`、议定书名）在 48 语里逐字相同，
    且 zh 母版本身就有；未本地化残留不会同时满足这两条（母版是中文，译者
    也会各自处理）。

    母版自身不参与豁免：母版若夹了英文，P30 仍会点出来——那本来就该改母版，
    而不是让 48 语跟着照抄。

    与 latin-taxon 词表是互补关系：词表管「单语向独立可判」的常见属名，
    本函数管「词表没收录、但全篇一致」的新属名/新缩写。
    """
    ml = art.master_lang
    per_lang = {}
    for lg in art.parsed:
        per_lang[lg] = art.blocks(lg)
    if ml not in per_lang:
        return frozenset()
    if len(per_lang) < 3:            # 语向太少时不算数，避免两三语照抄即放行
        return frozenset()
    sets = {lg: _tokens("\n".join(bl)) for lg, bl in per_lang.items()}
    master = sets[ml]
    counts = {}
    for s in sets.values():
        for w in s:
            counts[w] = counts.get(w, 0) + 1
    # 母版互锁 + 多数一致：母版里有（法定串的来源），且至少 3 个语向逐字沿用。
    # 不要求「每个语向都有」——本语格后缀/连接符会把代号黏成别的词元
    # （ka `PS-ის`、sr `UV-заштиту`、no `PCN-plast`），逐语向交集会把这些
    # 法定代号整批漏掉（REG323 实测 21 条 warning 全出自此）。
    return frozenset(w for w in master if counts.get(w, 0) >= 3)


def _binomial_pairs(art):
    """≥2 个语向逐字沿用的「属名 种加词」两词连写对 → {(genus, species)}。

    v2.29：真学名的判别锚是**跨语一致性**——各语向会把普通词组各自
    本地化，只有学名（zh 母版惯例照抄拉丁名）才会在多个语向逐字保留。
    单语保留的连写对与任一词落在功能词表的配对不进本集（照走 warning）。
    """
    counts = {}
    for lg in art.parsed:
        body = art.body(lg) or ""
        if not body:
            continue
        for m in _BINOMIAL_RE.finditer(body):
            g, s = m.group(1).lower(), m.group(2).lower()
            if g in _EN_STOP or s in _EN_STOP:
                continue
            counts.setdefault((g, s), set()).add(lg)
    return frozenset(p for p, lgs in counts.items() if len(lgs) >= 2)


def run(view, emit):
    official = _lexicon.official_en_re(view)
    allow = latin_allow(view)
    taxa = latin_taxon(view)
    for art in view.articles:
        shared = _verbatim_latin(art)
        binom = frozenset(w for pair in _binomial_pairs(art) for w in pair)
        for lg in sorted(art.parsed):
            if lg not in NON_LATIN_SCRIPT_LANGS:
                continue
            # shared ⊆ 母版词集（它要求每个语向都有该词），所以母版也能用：
            # 母版独有的英文不在 shared 里，照旧被报。
            own_allow = allow | shared
            all1 = latin_residue(art.body(lg) or "", 1,
                                 allow=own_allow, taxa=taxa,
                                 official=official)
            res = {w: n for w, n in all1.items() if n >= 2}
            for w in LATIN_SINGLE_SUSPECT:
                if w in all1:
                    res.setdefault(w, all1[w])
            if not res:
                continue
            # v2.29 两档拆分：双名法跨语一致对 → info；其余照报 warning。
            warn = {w: n for w, n in res.items() if w not in binom}
            kept = {w: n for w, n in res.items() if w in binom}
            if warn:
                top = sorted(warn.items(), key=lambda x: -x[1])[:5]
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "正文夹用英文原词（疑似未本地化）: %s"
                     % ", ".join("%s(%d)" % (w, n) for w, n in top))
            if kept:
                top = sorted(kept.items(), key=lambda x: -x[1])[:5]
                emit(RULE, "info", "%s/%s" % (lg, art.slug),
                     "正文保留的双名法学名（≥2 语向逐字一致，合规写法"
                     "，不计入 warning 门槛；如需全库豁免登记 latin-taxon）"
                     ": %s" % ", ".join("%s(%d)" % (w, n) for w, n in top))


