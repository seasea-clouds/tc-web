# -*- coding: utf-8 -*-
"""P181：发布类公告「等 N 项」总数与正文「其余 M 项」的算术互证

REG431/REG437（国家卫生健康委食品安全国家标准公告）逐语审计反复见到同一类
失真：题名或摘要有「等 50 项食品安全国家标准和 9 项修改单」，正文却写成
「国家标准（含 GB 7718-2025）」，把「其余 49 项见公告原文」整句压掉；译语
照抄压缩后的正文，机检零报错，但读者拿不到总数，公告的可核验性断链。

判据只做一件事：母版（zh）题名/摘要出现「等 N 项」、正文出现「其余 M 项」时，
断言 M == N - 1（N 项含首条，其余为 N-1）。两处数字都显式出现才触发，
缺一处即不判——存量篇目大多只写一处，零误伤。
"""
import re

RULE = "P181"
RULES = [RULE]
PHASE = 60
CATEGORY = "text"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

COVERAGE = {"langs": ["zh"], "zones": ["frontmatter", "body"]}

RATIONALE = {
    RULE: "REG437（GB 7718-2025 等 50 项标准公告）人工审核：有译语把正文"
          "「其余 49 项……见公告原文」压成「国家标准（含 GB）」，题名的"
          "「等 50 项」与正文总数无法互证，机检零覆盖。同一形状在 REG431"
          "（47 项 + 6 项修改单）已出现过一次。",
}

_N = re.compile(r"等\s*(\d+)\s*项")
_REST = re.compile(r"其余\s*(\d+)\s*项")


def run(view, emit):
    for art in view.articles:
        kind = getattr(art, "kind", "") or ""
        if kind and kind != "regulation":
            continue
        fm = art.fm("zh") or {}
        head = "%s\n%s" % (str(fm.get("title") or ""),
                           str(fm.get("excerpt") or ""))
        body = art.body("zh") or ""
        m = _N.search(head)
        if not m:
            continue
        total = int(m.group(1))
        seen = 0
        for mm in _REST.finditer(body):
            seen += 1
            rest = int(mm.group(1))
            if rest != total - 1:
                emit(RULE, SEVERITY, "zh/%s" % art.slug,
                     "题名/摘要称「等 %d 项」，正文写「其余 %d 项」，"
                     "按首条在内应为 %d 项；总数口径断链"
                     % (total, rest, total - 1))
        if not seen:
            emit(RULE, "info", "zh/%s" % art.slug,
                 "题名/摘要称「等 %d 项」但正文未见「其余 N 项」总数互证句，"
                 "请人工确认公告总数是否在正文可核验" % total)
