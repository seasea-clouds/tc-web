# -*- coding: utf-8 -*-
"""P07：行内不出现连续多空格

连续空格来自复制粘贴或表格对齐，渲染时被折叠但会污染 diff 与检索。
"""
import re

from plugins._fmt import fmt_hits
from core.textutil import _line_of

# DBLSPACE_RE（原 core/consts/claims.py，第四批 4a 归位：单用名随判据走）

DBLSPACE_RE = re.compile(r"(?m)\S(  +)\S")


RULE = "P07"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "中英混排复制时最常见：从 PDF 或表格粘过来的段落里夹着双空格，markdown 渲染会折叠成单空格，但 diff 里每一行都变，评审时看不到真正改动，属于纯噪音；批量替换脚本也会因为匹配不上而静默漏改。",
}


def run(view, emit):
    for art in view.articles:
        for lg in art.langs:
            body = art.body(lg)
            tag = "%s/%s" % (lg, art.slug)
            # B-08 回流实测：掩码必须与原文**等长**。旧实现把图片/链接标记
            # 折叠成单个 \u2063，再拿 bare 里的命中偏移到 body 上数行号——
            # 任何位于标记之后的命中，行号整体前漂（uk 正文 12/14/20 行被
            # 报成 10/12/16 行，审计要靠人工二次定位）。等长掩码保持偏移
            # 一致，命中集合与旧行为完全相同，仅行号回查恢复精确。
            bare = re.sub(r"!\[[^\]]*\]\([^)]*\)",
                          lambda m: "\u2063" * len(m.group(0)), body)
            bare = re.sub(r"\[[^\]]*\]\([^)]*\)",
                          lambda m: "\u2063" * len(m.group(0)), bare)
            hits = [(_line_of(body, m.start()), "连续空格")
                    for m in DBLSPACE_RE.finditer(bare)]
            if hits:
                emit(RULE, SEVERITY, tag, "出现连续空格: " + fmt_hits(hits))

