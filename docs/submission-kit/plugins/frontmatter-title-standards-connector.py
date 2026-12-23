# -*- coding: utf-8 -*-
"""P160：title 里并列的标准号之间必须是本语连词，不能是标点

E-03 实测：af/da/de/id/ms/nl/sv/sw 8 语标题写成 GB 29921/GB 10136 ...，
P158 只把斜杠报成分隔符；真正的病灶是「标准号并列」被写成标点串，
标题从断言句退化成参数标签。

判据口径：逐语扫 title，相邻两个标准号 token 之间的夹层若长度 <= 12 且
不含任何字母，则报 warning，提示改用本语连词（and/und/og/och/et/en/dan/na）。
"""
import re

RULE = "P160"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["frontmatter"]}

RATIONALE = {
    RULE: "E-03（2026-12-11）：8 语把 GB 29921/GB 10136 直接写进 title，"
          "P158 只报斜杠。标准号并列写成标点串会把断言标题降级为标签串，"
          "换成顿号、间隔号或加号同样降级。本条按相邻标准号之间无字母判 warning。",
}

_STD = re.compile(
    r"(?:GB(?:/T)?\s?\d{3,5}(?:\.\d+)?"
    r"|ISO(?:/IEC)?\s?\d{3,5}(?:[-:]\d+)?"
    r"|SN/T\s?\d{3,5}"
    r"|Codex(?:\s?Stan)?"
    r"|CAC(?:/GL)?\s?\d{1,3}(?:-\d{4})?)"
)

MAX_GAP = 12


def _gaps(title):
    ms = list(_STD.finditer(title))
    return list(zip(ms, ms[1:]))


def run(view, emit):
    for art in view.articles:
        for lg in art.langs:
            try:
                title = str((art.fm(lg) or {}).get("title") or "")
            except Exception:                                # noqa: BLE001
                continue
            if not title:
                continue
            for a, b in _gaps(title):
                gap = title[a.end():b.start()]
                if len(gap) > MAX_GAP:
                    continue
                if any(ch.isalpha() for ch in gap):
                    continue                                 # 有连词，合法
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "title 里两个并列标准号（%r 与 %r）之间只有 %r，没有本语"
                     "连词——标题会被读成标准号标签串，母版是一句断言；请改成"
                     "「标准号 + 本语连词（and/und/og/och/et/en/dan/na） + "
                     "标准号 + 断言」形状：%r"
                     % (a.group(0), b.group(0), gap, title[:60]))
