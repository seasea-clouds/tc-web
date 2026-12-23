# -*- coding: utf-8 -*-
"""P188：落款标签只许出现在末块行首

译文落款行常以「日期 + 点」开头（`7. september 2021`），Markdown 会把它当有序
列表，于是编写侧统一加本语标签（fi `Annettu:`、da `Dateret:`、de `Den:`、
hu `Kelt:`、sr `Датум:` …）。这类批量修法有一个固定事故形状：把标签当成
「行首保护」全局替换，结果插进摘要或正文句中——REG439 的 fi 摘要一度变成
「…julkaistiin **Annettu:** 7. syyskuuta 2021…」，长度、数字锚、标题全绿，
机检一句话都看不见。

判据只看「标签 + 冒号 + 数字」这一强形状，并要求它出现在末块之外：
末块（落款块）允许，摘要与其余正文块一律报 warning。
"""
import re

RULE = "P188"
RULES = [RULE]
PHASE = 60
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

# 判据真实射程（自检台架据此校验注入点）
COVERAGE = {"langs": "all", "zones": ["frontmatter", "body"]}

RATIONALE = {
    RULE: "REG439 实测：为躲 Markdown 有序列表，落款统一加本语标签；fi 的批量"
                    "替换把 `Annettu:` 插进摘要句中（`julkaistiin Annettu: 7. syyskuuta`），"
                    "F07/F03/P77/P131 全绿。标签是体例零件，只有落款块行首需要它；"
                    "出现在摘要或正文句中就是事故。判据取「标签+冒号+数字」强形状，"
                    "避免把正文里正常的 `Datum` 词义误伤；末块（落款块）永远放行。",
}

# 只收落款标签本体：本语「日期/签发」词，后接冒号与数字才算
_LABELS = (
    "Annettu", "Dateret", "Datert", "Dated", "Given", "Signed", "Issued",
    "Kelt", "Kelt.", "Datum", "Dne", "Dated:", "Датум", "Дати", "Издадено",
    "Data", "Fecha", "Date",
)
_LABEL_RE = re.compile(
    r"(?<![^\W\d_])(?:%s)\s*[:：]\s*\d" % "|".join(re.escape(x) for x in _LABELS)
)
_MARK = "<!-- original -->"


def _blocks(body):
    out = []
    for chunk in re.split(r"\n\s*\n", body):
        if chunk.strip():
            out.append(chunk)
    return out


def run(view, emit):
    for art in view.articles:
        for lg in art.langs:
            hits = []
            fm = art.fm(lg)
            ex = str(fm.get("excerpt") or "")
            if _LABEL_RE.search(ex):
                hits.append(("excerpt", ex[:60]))
            body = art.body(lg) or ""
            if body:
                head = body.split(_MARK, 1)[0] if _MARK in body else body
                blks = _blocks(head)
                for i, blk in enumerate(blks, 1):
                    if i == len(blks):          # 末块 = 落款块，标签本就该在
                        continue
                    if _LABEL_RE.search(blk):
                        hits.append(("第%d块" % i, blk[:60]))
            if not hits:
                continue
            parts = "%s：…%s…" % (hits[0][0], hits[0][1].replace("\n", " "))
            more = "；等共 %d 处" % len(hits) if len(hits) > 1 else ""
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "落款标签出现在非落款位置（%s）——标签只加在末块落款行首，"
                 "批量替换不得命中摘要与正文句中" % parts + more)