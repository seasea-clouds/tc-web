# -*- coding: utf-8 -*-
"""P184：罗曼语系把「只问了一句：测的是哪款产品」写成逗号直连疑问词

F-13（蜂花粉·蜂胶·蜂蜜三套标准）人工终审回流：中文母版有一句
「它只问了一句，这份报告测的是哪款产品」——汉语用逗号承接间接问句是
合法的，二十多个语向照搬逗号，出了两类问题：

  · 罗曼语系（es/fr/it/pt/ca/ro）与英语：逗号后面直接跟疑问词（cuál /
    quel / quale / qual / quin / care / what）是把两个独立小句拿逗号粘在
    一起（comma splice），规范写法是冒号引出问句，或加连词；
  · 斯拉夫语族与德语、荷兰语：逗号引出让步/宾语从句是**正字法要求**
    （die Frage, welches Produkt … / вопрос, какой продукт …），逗号不是
    缺陷，本条**不覆盖**这些语向，避免把合语法写成缺陷。

本条只在「同时出现提问义线索词（pregunta / question / demande / domanda /
pergunta / pregunta / întrebare）与 `, 疑问词`」时报出，且要求线索词与该
疑问词之间没有冒号，因此不与正常的冒号引问、也不与纯新闻报道句冲突。
严重级 warning：它是文体/句法规范项，由人工按上下文裁定是否改冒号。
"""
import re

RULE = "P184"
RULES = [RULE]
PHASE = 60
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": ["en", "es", "fr", "it", "pt", "ca", "ro"],
            "zones": ["body"]}

RATIONALE = {
    RULE: "F-13 47 语人工终审回流（2026-12-15）：中文母版「它只问了一句，"
          "这份报告测的是哪款产品」用逗号承接间接问句合法，罗曼语系与英语"
          "照搬逗号即成 comma splice（cuál / quel / quale / qual / quin / "
          "care / what 直连逗号），二十余语初稿全数如此，机检全绿。"
          "本条以「提问义线索词 + 逗号 + 疑问词、且两者之间无冒号」为判据，"
          "报 warning 由人工裁定；斯拉夫语族与德语/荷兰语不覆盖——那里的"
          "逗号引出让步/宾语从句是正字法要求（die Frage, welches Produkt …），"
          "按缺陷处理会把合语法写成错。",
}

# 提问义线索词（须与「, 疑问词」同块且之间无冒号）
_ASK = {
    "en": r"\b(?:ask|asks|asked|asking|question|questions)\b",
    "es": r"\b(?:pregunt\w*|pregunta\w*)\b",
    "fr": r"\b(?:demand\w*|question\w*)\b",
    "it": r"\b(?:chied\w*|domand\w*)\b",
    "pt": r"\b(?:pergunt\w*|questã\w*)\b",
    "ca": r"\b(?:pregunt\w*)\b",
    "ro": r"\b(?:întreb\w*|întreab\w*)\b",
}

# 疑问词（逗号后首个词）
_Q = {
    "en": r"what|whether|how\s+many",
    "es": r"qué|cuál|cuáles|cómo|cuántos|cuántas",
    "fr": r"quel|quelle|quels|quelles|quoi|comment|combien",
    "it": r"quale|quali|cosa|quanto|quanti",
    "pt": r"qual|quais|o\s+que",
    "ca": r"quin|quina|quins|quines|què|com|quants",
    "ro": r"care|ce|câți|câte|cum",
}

_COMPILED = {lg: (re.compile(_ASK[lg], re.I), re.compile(_Q[lg], re.I))
             for lg in _ASK}
_LINK_RE = re.compile(r"!?\[[^\]]*\]\([^)]*\)")


def _ctx(text, a, b, width=30):
    lo = max(0, a - width)
    hi = min(len(text), b + width)
    return text[lo:hi].replace("\n", " ").strip()


def run(view, emit):
    for art in view.articles:
        for lg in getattr(art, "langs", ()):
            pair = _COMPILED.get(lg)
            if not pair:
                continue
            ask_re, q_re = pair
            hits = []
            for bi, block in enumerate(art.blocks(lg), 1):
                if "<!-- original -->" in block:
                    continue
                clean = _LINK_RE.sub(" ", block)
                for m in ask_re.finditer(clean):
                    seg = clean[m.end():m.end() + 400]
                    qm = re.search(r"[,、]\s*(?:%s)(?=\s|$|[^\w])" % q_re.pattern,
                                   seg, re.I)
                    if not qm:
                        continue
                    if ":" in seg[:qm.start()] or "：" in seg[:qm.start()]:
                        continue      # 已是冒号引问，规范
                    hits.append((bi, m.group(0),
                                 _ctx(seg, qm.start(), qm.end())))
                    break             # 每块只报首处，避免同一句式连报
            if not hits:
                continue
            parts = ["第%d块「%s…」：…%s…" % (b, cue, x) for b, cue, x in hits[:3]]
            more = "；等共 %d 处" % len(hits) if len(hits) > 3 else ""
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "%s 用逗号直连疑问词引出间接问句 %d 处（规范写法是冒号或加连词）"
                 " —— %s%s" % (lg, len(hits), "；".join(parts), more))