# -*- coding: utf-8 -*-
"""P115：同一词内混用两套字母（混写字）

REG348 实测：塞尔维亚语正文出现 `стoci`（西里尔 ст + 拉丁 c+i），是「стоци」被
输入法切错。前半句读起来完全通顺，机器检查（P22/P23 只看块数行数、P110 只看
波斯语 ZWNJ）全绿，只有逐语直读才看得见。

全库实测：14419 个 mdx 里按本判据只命中 3 个真错字（`стoci`、`уdeo`、`wав`），
无假阳性。关键是放行两类合法混排，否则误报上千：
  1. 连字符连接：`GACC-ը`、`M-ի`、`QR-код`、`WOAH-ის`（拉丁缩写接本语后缀）；
  2. 带标点：亚美尼亚句号 `։`、引号、括号等（`III։`、`China“։`）。

判据：正文块内单个词（不含连字符、不含标点）同时含西里尔+拉丁，或格鲁吉亚/
亚美尼亚字母+拉丁/西里尔，即 error。
"""
import re

RULE = "P115"
RULES = [RULE]
PHASE = 60
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": ["es", "fr", "de", "ja", "pt", "ru", "ar", "ko", "it", "nl",
                      "tr", "vi", "id", "th", "hi", "pl", "sv", "el", "cs", "ro",
                      "hu", "fi", "da", "no", "uk", "bg", "hr", "sr", "sk", "sl",
                      "ms", "ka", "he", "sw", "bn", "ca", "fa", "ur", "ta", "af",
                      "sq", "az", "hy", "be", "ne", "si"],
            "zones": ["body"]}

RATIONALE = {
    RULE: "REG348 实测：sr 正文 `стoci` 是 `стоци` 的输入法切错，词内西里尔+拉丁混写，"
          "前半句通顺，现有机检全绿。全库 14419 篇按本判据只命中 3 个真错字、无假阳性。"
          "必须放行连字符复合（GACC-ը / QR-код 是本语合法形态）与带标点的缩写。",
}

_CYR = re.compile(r"[\u0400-\u04FF]")
_LAT = re.compile(r"[A-Za-z]")
_GEO = re.compile(r"[\u10A0-\u10FF]")
_ARM = re.compile(r"[\u0531-\u058F]")
_WORD = re.compile(r"\S+")
# 连字符复合、带标点（含亚美尼亚句号/问号与各类引号）一律不判
_SKIP_CHARS = set('/:@=_<>[](){},.;:"|') | set("\u0589\u055d\u201c\u201d\u00ab\u00bb\u201e\u201f\u2018\u2019")
_EDGE = "".join(sorted(_SKIP_CHARS))


def _mixed(word):
    """去掉首尾标点后判断：词内是否同时出现两套字母。连字符复合不算。"""
    word = word.strip(_EDGE)
    if not word or "-" in word or any(c in word for c in _SKIP_CHARS):
        return None
    cy = bool(_CYR.search(word))
    la = bool(_LAT.search(word))
    ge = bool(_GEO.search(word))
    ar = bool(_ARM.search(word))
    if (cy and la) or (ge and (la or cy)) or (ar and (la or cy)):
        return word
    return None


def run(view, emit):
    for art in view.articles:
        for lang in sorted(art.parsed):
            hits = []
            for bi, block in enumerate(art.blocks(lang)):
                for w in _WORD.findall(block):
                    hit = _mixed(w)
                    if hit:
                        hits.append((bi + 1, hit))
            if hits:
                bi, w = hits[0]
                emit(RULE, SEVERITY, "%s/%s" % (lang, art.slug),
                     "%s/%s：第%d块「%s」等 %d 处词内混用两套字母，须改单套"
                     % (art.slug, lang, bi, w, len(hits)))


