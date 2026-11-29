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
ENABLED = True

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
          "故本条先按 warning 提示复核，不按 error 阻断；待存量摘录补齐单句后再升级。",
}

# 缩写词干（casefold 后比对）：其后的句点不是句末标记
_ABBR_STEMS = {"no", "br", "nr", "inc"}

# v2（REG298 回流）：本语题录惯用缩写。只在该语生效；`n` 若进全局表会
# 把所有以 n 结尾的单词句末点误豁免（例如德语 Firmen.），故按 lang 分表。
_ABBR_STEMS_BY_LANG = {
    "bg": {"г"},
    "ca": {"núm"},
    "cs": {"č"},
    "el": {"αριθ"},
    "es": {"n"},          # n.º
    "it": {"n"},          # n.
    "ne": {"नं"},
    "pt": {"n"},          # n.º
    "sk": {"č"},
    "sl": {"št"},
    "sr": {"бр"},
    "sw": {"na"},
}


def _ordinal_dot(text, i):
    """句点前一个非空白字符是数字 → 日期序数点（1. prosinca / 1. децембра）。"""
    j = i - 1
    while j >= 0 and text[j] == " ":
        j -= 1
    return j >= 0 and text[j].isdigit()


def _abbr_dot(text, i, lang=None):
    """句点前的连续字母（可含内嵌点）落在缩写词干集合内 → 缩写点。"""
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
                     "一个完整句（日期序数点与 No./br./Nr./INC. 缩写点已豁免）"
                     % len(extra))


def review(finding, view):
    return finding
