# -*- coding: utf-8 -*-
"""P05：正文不出现省略号（… / ...）

正式商务稿的省略号多为残句或机翻截断，读者会以为话没说完。
"""
import re

from plugins._fmt import fmt_hits
from core.textutil import _line_of

# ELLIPSIS_RE（原 core/consts/claims.py，第四批 4a 归位：单用名随判据走）
# 本族数字语言（韩文数字/阿拉伯-印度数字等），normalize_digits 已统一映射
ELLIPSIS_RE = re.compile(r"\.\.\.|…")


RULE = "P05"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "省略号在正式稿件里几乎只有两种来源：作者写残句、机翻把半句吞掉；站方回执要求整句写完，不能用省略号制造悬念。与 P17（整句重复）同属「拼接事故」族：一个吞半句、一个重复整句，都是批量产稿的痕迹。",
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
            hits = [(_line_of(body, m.start()), "%r（疑似残句，请通读该句）" % m.group(0))
                    for m in ELLIPSIS_RE.finditer(bare)]
            if hits:
                emit(RULE, SEVERITY, tag, "出现省略号: " + fmt_hits(hits))

