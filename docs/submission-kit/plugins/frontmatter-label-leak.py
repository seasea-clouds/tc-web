# -*- coding: utf-8 -*-
"""F13：题录标签泄漏

装配前 raw 前两行是 `TITLE:` / `EXCERPT:` 标签；子代理若把标签写两遍
（`EXCERPT: EXCERPT: …`）或把标签连同正文塞进值，剥标签后值仍以 `TITLE:`/
`EXCERPT:` 开头，随 frontmatter 落进 title/excerpt，机检 F03/F07 都不认，
列表页会显示「EXCERPT: …」字样。判据按值是否以标签 token 开头拦截。
"""
import re

RULE = "F13"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["frontmatter"]}

RATIONALE = {
    RULE: "v2.26 立规（REG323 实证，REG311 复核）：hy 子代理把摘要行写成 "
          "`EXCERPT: EXCERPT: …`，重复标签随装配落进 frontmatter `excerpt`，"
          "F03/F07 均不报、只能逐语直读抓。判据检查 title/excerpt 值是否以 "
          "TITLE:/EXCERPT: 标签开头（含全角冒号与大小写、前导空白）。",
}

_LABEL = re.compile(r"^\s*(?:title|excerpt)\s*[:：]", re.I)


def run(view, emit):
    for art in view.articles:
        for lg in art.langs:
            fm = art.fm(lg)
            for field in ("title", "excerpt"):
                val = str(fm.get(field) or "")
                if _LABEL.match(val):
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "%s 值以题录标签开头（泄漏未剥）：%r"
                         % (field, val[:24]))


