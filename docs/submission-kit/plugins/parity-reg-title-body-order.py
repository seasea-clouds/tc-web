# -*- coding: utf-8 -*-
"""R45：法规正文首个 H2 标题与 frontmatter.title 不得语序互换

REG317 47 语人工通读：it 的 frontmatter 已改为 `Disposizioni della Cina…`，
正文 H2 仍是 `Cina Disposizioni…`；ro 的 frontmatter 已改为
`Regulamentul Chinei…`，正文 H2 仍是 `China Regulamentul…`。机检只比
frontmatter 与块结构，查不出「题录改了、正文标题没跟着改」。

判据只抓「首词互换」这一可机判子集：H2 首词是 frontmatter 的非首词，且
frontmatter 首词被挪到 H2 第二位（或反向）。按词干前 4 字比较，容纳
China/Chinei、Cina/Cine 一类屈折；CJK/无词间距语向跳过，避免把分词差异
误判为语序问题。
"""
import re
import unicodedata

from core.consts import TERM_BOUNDARY

RULE = "R45"
RULES = [RULE]
PHASE = 60
CATEGORY = "parity"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "2026-11-29 REG317 人工通读回流：it/ro 两语 frontmatter 题名已按本语"
          "自然语序改写，正文首个 H2 仍是旧语序（`Cina Disposizioni…` / "
          "`China Regulamentul…`），而 P21–P27 只对齐块类型与规模，不比对标题"
          "文字；读者在正文看到的是未改的旧标题。本条只判首词互换，宁可漏判"
          "也不把普通改写误报成语序错误。",
}

_TOKEN_RE = re.compile(r"[^\W\d_]+(?:['’\-][^\W\d_]+)*", re.UNICODE)


def _tokens(text):
    text = unicodedata.normalize("NFKC", text or "")
    return [t.casefold() for t in _TOKEN_RE.findall(text)]


def _same(a, b):
    """词干等价：完全相同，或前 4 字相同（容纳 China/Chinei 一类屈折）。"""
    if not a or not b:
        return False
    if a == b:
        return True
    # 词干等价：前 4 字（容纳 China/Chinei、Cina/Cine 屈折）。
    # 站方 11-29：短切片已在 title_order_violation 过滤（len>=3）。
    return len(a) >= 4 and len(b) >= 4 and a[:4] == b[:4]


def _first_h2(blocks):
    for block in blocks:
        s = (block or "").strip()
        if s.startswith("## "):
            return s[3:].strip()
    return ""


def title_order_violation(title, h2, lang):
    """返回语序互换说明；无问题返回空串。

    仅拉丁/西里尔/希腊等有词间距的语向参与；ja/zh/ko/th 等跳过。
    """
    if TERM_BOUNDARY.get(lang, "letter") != "letter":
        return ""
    a, b = _tokens(title), _tokens(h2)
    # 站方 11-29：天城文等按音节切分会产生单/双字符碎片（च/नक），
    # 无语义，不参与语序比较。
    a = [x for x in a if len(x) >= 3]
    b = [x for x in b if len(x) >= 3]
    if len(a) < 2 or len(b) < 2 or a == b:
        return ""
    # 站方 11-29 回流：正文 H2 常带冠词（A/The/Die/El…），不是语序互换。
    _ARTICLES = {"a", "the", "der", "die", "das", "el", "la", "los", "las",
                 "il", "lo", "le", "les", "un", "une", "o", "os", "as"}
    while b and b[0] in _ARTICLES:
        b = b[1:]
    if len(b) < 2:
        return ""
    # H2 把 frontmatter 的非首词提到句首，同时 frontmatter 首词退到 H2 第二位
    if _same(b[1], a[0]) and any(_same(b[0], t) for t in a[1:]):
        return ("正文 H2 首词「%s」与题录首词「%s」位置互换，"
                "H2 应改回与 frontmatter.title 同序" % (b[0], a[0]))
    # 反向：frontmatter 以某词起头，H2 把该词挪到后面
    if _same(b[0], a[1]) and any(_same(a[0], t) for t in b[1:]):
        return ("正文 H2 把题录首词「%s」挪到后面，"
                "H2 应改回与 frontmatter.title 同序" % a[0])
    return ""


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        for lg in sorted(art.parsed):
            title = str((art.fm(lg) or {}).get("title") or "")
            h2 = _first_h2(art.blocks(lg))
            msg = title_order_violation(title, h2, lg)
            if msg:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug), msg)


