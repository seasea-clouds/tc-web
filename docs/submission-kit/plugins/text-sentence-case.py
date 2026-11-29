# -*- coding: utf-8 -*-
"""P58：句末标记之后不得以小写开头

句号/问号/叹号/分号之后，本语应有句首大写。缩写表（e.g. / i.e. / No.）与
无大小写概念的文字系统（ka/hy 的部分形态）有单独豁免。法规线 error、博客线
warning——博客的 hy 存量欠账归博客线自己改稿。

v1.76 增「行首罗马章号」豁免：`VIII. fejezet` / `VIII. Kapitel` 这类章标题里
的点不是句末。旧口径靠 `_p58_is_abbrev` 的「≤3 字母＝缩写」放行 I/II/III/VII，
四字以上的 VIII 漏网，把正确的匈牙利语章号判成句首小写 error（REG311 hu 实证：
10 章法规只有 `VIII. fejezet. Felügyelet` 一处报红，其余 IX 以下全放行——
纯字母数巧合，不是规则）。章数 ≥8 的法规在 hu/da/no/sk/hr/sr/bg/uk/be/lt 等
语向都会同型复发，故按缺陷族修判据而不是改稿。
"""
import re

from core.consts import _MD_PH
from plugins._health import _p58_case_hits, _p58_message

RULE = "P58"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"
ENABLED = True

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['body']}

RATIONALE = {
    RULE: "v1.75 立规（REG2 hy 实证 11 处、F3 hy 存量 3 处）：句号后紧跟小写开头，"
                    "是本语正字法硬伤，读者第一眼就看出「这句是拼上去的」。三臂口径"
                    "（分号/缩写/代码围栏）与开普兰语系的大小写规则见常量处 P58 注释。"
                    "分档理由同 P56：法规线 error（译本没有「刻意的全小写」这种写法），"
                    "博客线 warning——存量欠账归博客线自己排期修。"
                    "v1.76（REG311 hu 实证）：行首罗马章号后的点不是句末，"
                    "旧豁免只覆盖 ≤3 字母，VIII. fejezet 被误判 error。",
}

# 行首罗马数字 + 紧跟的点＝章/节序号，不是句子收尾。
# 只吃「行首 + 纯罗马字母串 + 点」这一形状，等长替换成空格以保持行号/列号偏移，
# 顺带让 `_p58_word_end` 看到空白而跳过 A 臂、arm C 的行首字母不再是小写。
_ROMAN_HEAD_RE = re.compile(r"(?m)^[IVXLCDM]+(?=\.)")


def _mask_roman_heads(text):
    """把行首罗马章号的字母掩成等长空格；正文本身不改，只影响检测。"""
    return _ROMAN_HEAD_RE.sub(lambda m: " " * len(m.group(0)), text)


def run(view, emit):
    for art in view.articles:
        sev = "error" if art.is_reg else "warning"
        for lg in sorted(art.parsed):
            body = art.body(lg) or ""
            bare = re.sub(r"!\[[^\]]*\]\([^)]*\)", _MD_PH, body)
            bare = re.sub(r"\[[^\]]*\]\([^)]*\)", _MD_PH, bare)
            bare = _mask_roman_heads(bare)
            hits = _p58_case_hits(bare, lg)
            if hits:
                emit(RULE, sev, "%s/%s" % (lg, art.slug),
                     "句末标记后小写开头（本语应有句首大写）: "
                     + _p58_message(hits))


def review(finding, view):
    return finding
