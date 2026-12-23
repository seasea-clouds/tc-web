# -*- coding: utf-8 -*-
"""P178：RTL 语向不得使用德语族低开引号 „

RTL 语向（ar/fa/he/ur）的站点体例是角括号 «…» 或本语弯引号 “…”；德语族
低开引号 „ 在 RTL 排版里开引号落在行尾一侧，与正文方向相反，一对引号在页面上
看起来是「闭在前、开在后」。P60 只判 „ 的闭引号是否成对、P63 只判跨族配对，
都放过「整族用错语向」这一形状：ur 曾整篇用 „ذاتی“ 且配对完整，机检全绿。

口径：只在 RTL 语向判；de/nl/fi/hu/pl/cs/sk/hr/sl/sr/sq 等德语族语向整族合法。
存量不追溯：本条落库为 warning，仅作逐语终审提示，不阻断交付。
"""
import re

RULE = "P178"
RULES = [RULE]
PHASE = 60
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "E-14 48 语终审实测：ur 正文两处 „ذاتی“（德语族低开引号 + 本语弯引号闭），"
                    "配对完整、同族，P60/P63/P81 三条引号判据全绿；逐语直读才发现"
                    "与 ur 语向体例（«…» / “…”）不符，页面方向镜像后开闭位置颠倒。"
                    "全库探针：ur 4/132、he 16/133 存量文件存在同形状，属同一缺陷族，"
                    "按存量不追溯落为 warning。",
}

# 阿拉伯字母系 RTL 语向：站点体例用 «…» 或 “…”；„ 属德语族，方向相反
_RTL = {"ar", "fa", "he", "ur"}

_LINK_RE = re.compile(r"!?\[[^\]]*\]\([^)]*\)")


def _low9_hits(block):
    """返回块内德语族低开引号 „ 的位置列表。"""
    return [i for i, ch in enumerate(block) if ch == "\u201e"]


def run(view, emit):
    for art in view.articles:
        for lg in sorted(art.parsed):
            if lg not in _RTL:
                continue
            hits = []
            for bi, block in enumerate(art.blocks(lg)):
                clean = _LINK_RE.sub(" ", block)
                n = len(_low9_hits(clean))
                if n:
                    hits.append((bi + 1, n))
            if hits:
                total = sum(n for _b, n in hits)
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     u"RTL 语向出现德语族低开引号 „：%s，共 %d 处"
                     u"（本语体例为 «…» 或 “…”；RTL 下开引号方向相反）"
                     % (u"、".join(u"块%d×%d" % r for r in hits[:3]), total))
