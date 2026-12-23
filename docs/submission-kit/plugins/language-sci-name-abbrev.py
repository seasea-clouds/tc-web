# -*- coding: utf-8 -*-
"""P82：拉丁学名缩写形制（属名缩写 + ASCII 点 + 小写种加词）

REG109 hy 实测把 `P. lilacinus` 写成 `P։ Lilacinus`：属名首字母后用本语
句号（U+0589），种加词首字母大写——两处都破坏了学名的可比对性。P79 只
逐字比对母版里的 `f. sp. / spp. / 命名人` 片段，单字母属名缩写不在射程。
本判据不依赖母版：凡 `X. 词` 形态，点为非 ASCII 即红；点为 ASCII 且词首
大写、词尾符合拉丁种加词常见后缀即红。`A. Smith` 一类人名缩写因后缀不符
不判。

v1.3（REG428 回流 2026-12-13：国名形态豁免）
ro 落款 `…a R.P. Chine`（Republica Populară Chineză 缩写）被当学名判
「种加词应小写」。两路豁免：①命中前紧跟「单字母缩写+点」（R.P. 形态）；
②种加词为国家名（chine/china/cina/kina 等）。sinensis 有意不豁免——
Citrus sinensis 是真种加词，排除会让 `C. Sinensis` 真错漏报。

v1.2（E-04 回流 2026-12：国别占位符豁免）
E-04（280 号令第 30 条）zh 母版 B19「A 国工厂／B 国冷库」，sq 译成
«… në vendin A. Magazina …»、sw «… cha nchi A. Ghala …»——单字母 A./B.
后接本语普通词，被判「种加词首字母应小写」。占位符形（`A. 词`）与真学名
缩写（`S. aureus`）完全同构，无法从译语侧区分；区分锚在 zh 母版同序号块：
zh 块含「A 国/B 国/甲/乙」占位符语境时，译语同块单字母「种加词大写」命中
放行；无占位符语境照报（真学名检测不放宽）。「点非 ASCII」分支不受豁免
（占位符也不该写成 `A։`/`A：`）。
"""
import re

RULE = "P82"
RULES = [RULE]
PHASE = 60
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "v2.25 立规（REG109 hy 实证）：学名缩写被本语句点替换 + 种加词首字母"
                    "大写，P65 只认完整「属名 种加词」，P79 只认种下加词与命名人，"
                    "两处都放行。判据按字形判：单字母属名后的点必须是 ASCII「.」，"
                    "种加词必须小写；不绑语向、不绑篇目。"
                    "v1.2（E-04 回流 2026-12）：国别占位符豁免——zh 母版同序号块"
                    "含「A 国/B 国/甲/乙」时，译语同块单字母 A./B. + 本语普通词"
                    "（sq «në vendin A. Magazina»、sw «cha nchi A. Ghala» 实测）"
                    "不再判学名种加词大写；占位符与真学名缩写同构，区分锚只能取"
                    " zh 侧占位符语境。无占位符语境照报。"
                    "v1.3（REG428 回流 2026-12-13）：国名形态豁免两路——"
                    "①命中前紧跟「单字母缩写+点」（ro 落款 `…a R.P. Chine`，"
                    "Republica Populară Chineză 缩写与学名缩写同构）；"
                    "②种加词是国家名（chine/china/cina/kina 等，不收 sinensis："
                    "Citrus sinensis 是真种加词，排除会让 `C. Sinensis` 真错"
                    "漏报——对建议原文 Sinensis 部分的有意偏离）。真学名检测"
                    "不放宽。",
}

# 单字母 + 点 + 拉丁词；点涵盖本语常见句号：ASCII .、全角 ．、亚美尼亚 ։、中文 。
_ABBR_RE = re.compile(r"(?<![A-Za-z])([A-Z])([.．։。])\s*([A-Za-z][A-Za-z-]{2,})")
# 拉丁种加词常见后缀（用于区分人名缩写：Smith / Brown 不命中）
_EPITHET_RE = re.compile(
    r"(?:us|um|a|is|e|ii|ae|icola|ensis|ana|anum|atus|ata|atum)$", re.I)
_DOTS = {".", "．", "։", "。"}
# 罗马数字序号（I. / V. / X. 起首）与学名缩写同形，不参与判定
_ROMAN = set("IVXLCDM")
# zh 占位符语境（E-04：A 国工厂／B 国冷库；甲/乙类占位符一并收录）
_PLACEHOLDER_RE = re.compile(r"[AB]\s*国|[甲乙]")
# v1.3（REG428 回流 2026-12-13）：命中前紧跟「单字母缩写+点」→ 国别缩写形态
# （ro 落款 `…a R.P. Chine`，Republica Populară Chineză 的缩写；`R.P.` 与
# 「属名缩写」同构）。真学名前不会紧邻另一个单字母缩写。
_PRE_ABBR_RE = re.compile(r"(?:^|[^A-Za-z.])[A-Z]\.\s*$")
# v1.3：种加词为国家名 → 不是学名（`P. Chine`）。sinensis 有意不入表：
# Citrus sinensis 是真种加词，排除会让 `C. Sinensis` 真错漏报（偏离
# 建议原文「Chine/China/Sinensis」的 Sinensis 部分，理由记 RATIONALE）。
_COUNTRY_EPITHET = frozenset(
    "chine china chino chinese chinois cina cinese cina sino kina kinesisk".split())


def _zh_has_placeholder(art, bi):
    ml = art.master_lang
    blocks = art.blocks(ml)
    return bi < len(blocks) and bool(_PLACEHOLDER_RE.search(blocks[bi]))


def run(view, emit):
    for art in view.articles:
        for lg in sorted(art.parsed):
            for bi, block in enumerate(art.blocks(lg)):
                hits = []
                for m in _ABBR_RE.finditer(block):
                    genus, dot, epithet = m.group(1), m.group(2), m.group(3)
                    if genus in _ROMAN:
                        continue                      # 罗马数字小节号
                    if m.start() == 0 or block[m.start() - 1] == "\n":
                        continue                      # 行首编号，不是句中缩写
                    if dot != ".":
                        hits.append("%s%s %s（点非 ASCII）" % (genus, dot, epithet))
                    elif epithet[0].isupper() and _EPITHET_RE.search(epithet):
                        if (len(genus) == 1 and _zh_has_placeholder(art, bi)):
                            continue                  # zh 占位符语境（A 国/B 国），非学名
                        if _PRE_ABBR_RE.search(block[:m.start()]):
                            continue                  # v1.3 前缀缩写形态（R.P. Chine），非学名
                        if epithet.casefold() in _COUNTRY_EPITHET:
                            continue                  # v1.3 种加词是国家名，非学名
                        hits.append("%s. %s（种加词首字母应小写）" % (genus, epithet))
                if hits:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "第%d块学名缩写形制错误：%s"
                         % (bi + 1, "、".join(hits[:3])))
