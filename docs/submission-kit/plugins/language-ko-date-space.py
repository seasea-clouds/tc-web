# -*- coding: utf-8 -*-
"""P104：韩语日期须在 년/월/일 前留空格

韩语正字法要求 `2026년 7월 28일`，写成 `2026년7월28일` 是把三个词干硬粘成一个
词。REG318（NMPA 2026 年第 70 号公告）ko 落款即写成无空格形，机检 P96/P58/
R20 全绿；人工逐语回读才发现。段内其他日期、文号年份不受影响。
"""
import re

RULE = "P104"
RULES = [RULE]
PHASE = 60
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "error"

COVERAGE = {"langs": ["ko"], "zones": ["body"]}

RATIONALE = {
    RULE: "REG318 ko 落款 `2026년7월28일` 实证：韩语日期词干之间必须有空格，"
          "无空格形在韩文里不是合规范日期；P96 只管行首序号点、P58 只管句首"
          "大小写，均看不见。本条只扫 ko 正文中的四位年份+월+일形状，命中"
          "未完整留空格的串即报红，不判其他语言（zh/ja 日期本不加空格）。",
}

_DATE_RE = re.compile(r"(?<!\d)\d{4}년\s?\d{1,2}월\s?\d{1,2}일")
_FULL_RE = re.compile(r"\d{4}년\s+\d{1,2}월\s+\d{1,2}일")


def evaluate(text):
    """返回未按 `YYYY년 M월 D일` 完整留空的日期串。"""
    out = []
    for m in _DATE_RE.finditer(text or ""):
        s = m.group(0)
        if not _FULL_RE.fullmatch(s):
            out.append(s)
    return out


def run(view, emit):
    for art in view.articles:
        for lg in sorted(art.parsed):
            if lg != "ko":
                continue
            sev = "error" if art.is_reg else "warning"
            for bi, block in enumerate(art.blocks(lg)):
                hits = evaluate(block)
                if hits:
                    emit(RULE, sev, "%s/%s" % (lg, art.slug),
                         "第%d块韩语日期未在 년/월/일 前留空格：%s；"
                         "规范形为 `YYYY년 M월 D일`"
                         % (bi + 1, "、".join(hits[:3])))


