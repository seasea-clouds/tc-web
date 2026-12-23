# -*- coding: utf-8 -*-
"""P126：同一语向的法条标记词形不一致（词与条号之间的间隔忽有忽无）

REG357 ko 实证：译者为了让启发式闸门认出条号，写成 `제 3 조`（数字两侧带
空格），全篇 58 条都是这一形；而规范形是 `제3조`。同类还有：
`Artikla1` / `Artikla 1` 混用、前缀词后空格忽有忽无、条号后缀 `.`/`。` 混用。
这种「同一语向内部两种写法」机器此前无感：条号计数照旧 1–58 连续，块数不变。

判据不猜「哪种才是对的」（各语词形在术语库里定），只抓**同一语向内部自相
矛盾**：把每块的起始标记拆成（前缀词, 间隔有无, 后缀），前缀词+后缀相同的
两组之间间隔有无不一致即报 warning，交人工按术语库统一。
"""
import re

RULE = "P126"
RULES = [RULE]
PHASE = 60
CATEGORY = "text"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG357 立规（ko `제 3 조` 与规范 `제3조` 的全篇偏移源自闸门阈值）："
                    "同一语向的条号标记词形必须统一，忽有忽无的间隔会让检索、锚点、"
                    "跨语对照全部错位；而条号连续性判据只看数字，看不出词形漂移。"
                    "此判据只抓内部不一致，不预设各语的首选形（词形归术语库）。",
}

# 起始标记：短前缀词 + 可选空格 + 1–2 位数字 + 可选后缀
_MARK_RE = re.compile(
    r"^(?P<pre>[^\d\s*_]{1,10})(?P<sep>[ \u00A0\u3000]?)(?P<num>\d{1,2})"
    r"(?P<post>[.:：．。)])?")
_MIN_TOTAL = 2         # 两种写法各须有实例，合计至少 2 处


def run(view, emit):
    for art in view.articles:
        for lg in sorted(art.parsed):
            blocks = art.blocks(lg)
            forms = {}
            for b in blocks:
                head = (b or "").lstrip().lstrip("*_ \u3000")
                if not head or head.startswith("#") or "<!--" in head:
                    continue
                m = _MARK_RE.match(head)
                if not m:
                    continue
                pre = m.group("pre")
                if any(ch.isdigit() for ch in pre):
                    continue
                key = (pre, m.group("post") or "")
                forms.setdefault(key, {}).setdefault(m.group("sep") == "", []).append(
                    int(m.group("num")))
            for (pre, post), seps in sorted(forms.items()):
                if len(seps) < 2:
                    continue
                tight = seps.get(True, [])
                loose = seps.get(False, [])
                if not tight or not loose or len(tight) + len(loose) < _MIN_TOTAL:
                    continue
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "条号标记「%s%d%s」同篇两种写法：紧贴 %d 处（如第%d条）、"
                     "夹空格 %d 处（如第%d条），须按术语库统一为一种"
                     % (pre, tight[0], post, len(tight), tight[0],
                        len(loose), loose[0]))


