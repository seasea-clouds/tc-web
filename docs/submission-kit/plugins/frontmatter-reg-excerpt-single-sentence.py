# -*- coding: utf-8 -*-
"""R28：法规 excerpt 必须是本语一个完整句（内部不得出现第二个句末标点）

REG284 实测：原稿 excerpt 写成无主谓逗号串，或 ja/ko 写成 4 个独立句子、合计
200~300 字符；现统一为单句。长度上限（≤185）归 F07，本条不重复判长度。
v3（REG301 hy 回流）：亚美尼亚语摘录用 U+2024「ONE DOT LEADER」作句读，
旧判据只认 `։`，机检漏报；补入 U+2024，仍保留结尾单句标点口径。
"""
from core.consts import EXCERPT_TERMINAL

import unicodedata

RULE = "R28"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
# 校准为 warning：存量已交付法规摘录普遍保留两句/残句形状，框架层没有「已交付」
# 状态位供插件区分，硬 error 会全库误报；新篇据此提示人工复核。待存量清账后升 error。
SEVERITY = "warning"

# 判据真实射程：只看法规线 frontmatter.excerpt；博客线不判。
COVERAGE = {"langs": "all", "zones": ["frontmatter"]}

RATIONALE = {
    RULE: "2026-11-25 REG284 47 语题录回流：原稿 excerpt 多为 "
          "`Decree 284, 1 Dec 2026, checks imports …, classifies …, keeps records, "
          "ends export filing, tightens risk credit controls.` 这类无主谓逗号串，"
          "或 ja/ko 写成 4 个独立句子、合计 200~300 字符，列表页摘要读起来像残句堆叠。"
          "判据口径：excerpt 内部除结尾一个句末标点外，不得出现第二个句末标点"
          "（.。！？!?।۔։…؟෴）。豁免两类点：① 日期序数点（fi `1. joulukuuta`、"
          "hr/sr `1. prosinca` / `1. децембра`：数字紧跟的句点）；② 常见缩写点"
          "（No. / br. / Nr. / INC. 等词干后的句点）。长度 ≤185 沿用 F07，本条不重复。"
          "v2（REG298 回流）：各国题录惯用的本语缩写点（bg `2021 г.`、ca `núm.`、"
          "cs/sk `č.`、el `αριθ.`、es/it/pt `n.º`、ne `नं.`、sl `št.`、sr `бр.`、"
          "sw `Na.`）被旧白名单误判为第二句末；改为按 lang 增补本语缩写词干，"
          "只在该语生效，避免 `n.` 一类短词干全球放宽误吞真实句末。"
          "v3（REG301 hy 回流）：U+2024 `․` 未被旧集合收录，hy 摘要用它分隔两段"
          "义务链时 check 静默；现把 U+2024 纳入句末标记，与 `։` 同判，"
          "结尾仍只允许一个句末标点。"
          "存量校准：早期已交付法规摘录存在两句/残句形状，插件层无法识别已交付状态，"
          "故本条先按 warning 提示复核，不按 error 阻断；待存量摘录补齐单句后再升级。"
          "v4（REG388 回流 2026-12-06）：hy `թ.`、pl `r.` 均为本语「年」缩写，"
          "按 lang 补入词干表，只在本语生效，真多句仍报。"
          "v5（REG418 回流 2026-12-12）：es `núm.`（número 号）与 v2 已收的 ca `núm.` "
          "同形同义，REG298 仅给 ca 收、es 遗漏，致 es 摘要 `Anuncio 2026 núm. 171` "
          "被误报多句堆叠而靠改稿规避；按 lang 给 es 增补 `núm`，只在该语生效，"
          "es 真多句仍红。"
          "v6（REG401 回流 2026-12-12）：be/ru `г.`（год 年）、uk `р.`（рік 年）"
          "与 v4 的 pl `r.` / v2 的 bg `г.` 同形同义——REG401 摘要 "
          "`1 снежня 2026 г.`（be）、`1 грудня 2026 р.`（uk）被误报多句堆叠。"
          "按 lang 补 be {г}、ru {г}、uk {р}，只在该语生效，真多句仍红；"
          "同型遗漏与 v5 es `núm.` 一并按缺陷族收口。"
          "v7（REG422 回流 2026-12-12）：de 摘要 `1. Oktober 2022` 的日期序数点"
          "后接大写月份名，被 v6 的 `_next_upper` 护栏判成新句句首，单句摘要误报多句。"
          "全库探针（15830 份摘要）：数字点+大写词 89 处，其中「大写词+四位年份」"
          "30 处全为合法日期，其余 59 处（如 `nr. 75. Forbuddet`）是真编号终止点+新句。"
          "口径：数字序数点后大写词紧跟四位年份时仍豁免（合法日期），其余大写句首照判；"
          "不放宽缩写点，真多句仍红。"
          "v8（REG397/REG429 回流）：报错文案补「用逗号/连接词把各层信息连成一句」"
          "的可执行示例，编写者不必靠删信息达标；判定与档位不变。",
}

# 缩写词干（casefold 后比对）：其后的句点不是句末标记
_ABBR_STEMS = {"no", "br", "nr", "inc"}

# v2（REG298 回流）：本语题录惯用缩写。只在该语生效；`n` 若进全局表会
# 把所有以 n 结尾的单词句末点误豁免（例如德语 Firmen.），故按 lang 分表。
_ABBR_STEMS_BY_LANG = {
    "be": {"г"},             # v6：год 年（REG401）
    "bg": {"г"},
    "ca": {"núm"},
    "cs": {"č"},
    "el": {"αριθ"},
    "es": {"n", "núm"},      # n.º（v2）+ núm.（v5 REG418）
    "it": {"n"},          # n.
    "ne": {"नं"},
    "pt": {"n"},          # n.º
    "ru": {"г"},             # v6：год 年（REG401）
    "sk": {"č"},
    "sl": {"št"},
    "sr": {"бр"},
    "sw": {"na"},
    # REG388 回流：hy 摘要「2026 թ. մարտի 20-ից」中 թ. 是「年」缩写；
    # pl 摘要「2026 r.;」中 r. 是「年 rok」缩写。只在各自语向生效，
    # 避免全球放宽吞掉真实句末（如 en 的 n.）。
    "hy": {"թ"},
    "pl": {"r"},
    "uk": {"р"},             # v6：рік 年（REG401）
}


def _next_upper(text, i):
    """v6 校准：点后第一个非空白字符是否大写字母（新句句首惯例）。
    缩写/序数点豁免只覆盖句内延续——`2026 г. уводзіцца`（后小写）是缩写点，
    `2026 г. Другая фраза`（后大写）是该点兼任句末，须计句。
    天城文/泰文等无大小写文字 isupper() 恒 False，天然不受影响。"""
    k = i + 1
    while k < len(text) and text[k] in " \u00a0\u202f\t":
        k += 1
    return k < len(text) and text[k].isalpha() and text[k].isupper()


def _month_name_then_year(text, i):
    """点后大写词紧跟四位年份（`1. Oktober 2026` / `23. Januar 2026`）→
    合法日期序数点，即便月份名大写也不按句末计。
    REG422 回流（2026-12-12）：de 摘要 `1. Oktober 2022` 的 `_next_upper`
    护栏把大写月份名误判成新句句首，导致单句摘要被报多句。全库探针 15830
    份法规摘要：数字点+大写词 89 处，其中「大写词+四位年份」30 处全是
    合法日期（de 月份名），其余 59 处为 `nr. 75. Forbuddet` 类编号终止点
    后接真新句——本判据只放行前者，后者仍判句末。"""
    k = i + 1
    while k < len(text) and text[k] in " \u00a0\u202f\t":
        k += 1
    if k >= len(text) or not text[k].isalpha():
        return False
    while k < len(text) and text[k].isalpha():
        k += 1
    while k < len(text) and text[k] in " \u00a0\u202f\t":
        k += 1
    return text[k:k + 4].isdigit() and len(text[k:k + 4]) == 4


def _ordinal_dot(text, i):
    """句点前一个非空白字符是数字 → 日期序数点（1. prosinca / 1. децембра）。
    点后接大写句首（`… до 1. Другая фраза`）时不豁免，按句末计；
    例外：大写词后紧跟四位年份（`1. Oktober 2026`）是日期，仍豁免。"""
    if _next_upper(text, i) and not _month_name_then_year(text, i):
        return False
    j = i - 1
    while j >= 0 and text[j] == " ":
        j -= 1
    return j >= 0 and text[j].isdigit()


def _abbr_dot(text, i, lang=None):
    """句点前的连续字母（可含内嵌点）落在缩写词干集合内 → 缩写点。
    点后接大写句首（`2026 г. Другая…`）时不豁免——年缩写点在句末位置
    与句末标点同位，豁免会把真两句吞成单句（v6 REG401 负向校准）。"""
    if _next_upper(text, i):
        return False
    j = i - 1
    while j >= 0 and (text[j].isalpha() or text[j] == "."
                      or unicodedata.category(text[j]).startswith("M")):
        j -= 1
    stem = text[j + 1:i].casefold().rstrip(".")
    stems = _ABBR_STEMS | _ABBR_STEMS_BY_LANG.get(lang or "", set())
    return stem in stems


def extra_sentence_marks(excerpt, lang=None):
    """返回除结尾句末标点外的其余句末标点下标列表（空 = 单句合规）。"""
    marks = []
    for i, ch in enumerate(excerpt):
        if ch == ".":
            if _ordinal_dot(excerpt, i) or _abbr_dot(excerpt, i, lang):
                continue
            marks.append(i)
        elif ch in EXCERPT_TERMINAL or ch == "\u2024":
            marks.append(i)
    return marks[1:]


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        for lg in sorted(art.parsed):
            excerpt = str((art.fm(lg) or {}).get("excerpt") or "")
            if not excerpt.strip():
                continue
            extra = extra_sentence_marks(excerpt, lg)
            if extra:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "excerpt 写成多句堆叠：除结尾外还有 %d 处句末标点；摘要须为本语"
                     "一个完整句——用逗号/连接词把各层信息连成一句（如「…适用于X，"
                     "并于 2026 年生效」），只留句末一个句点（日期序数点与 "
                     "No./br./Nr./INC. 缩写点已豁免）"
                     % len(extra))
