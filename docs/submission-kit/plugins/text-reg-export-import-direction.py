# -*- coding: utf-8 -*-
"""R43：法规解读段「出口玩具首次报检」被译成「进口申报」（实物流向反转）

REG322 逐语终审实测：zh 解读第 2 块为「出口玩具首次报检须提供检测报告…
生产企业须建立质量安全控制与追溯体系」，pt/ru/it/nl 四语译成
「importação / импортных / importati / ingevoerd」——把出口报检写成进口申报，
但块数、数字锚、术语词形都正常，机检 0 error。本条以母版含该锚的块为锚，
逐语同块扫：命中本语「进口」词形且完全没有「出口」词形即报 warning。

词形走 judge-forms：R43|import|lang / R43|export|lang，未入表语向跳过。
「进出口」并列块同时含两词形，放行。
"""
import unicodedata

from plugins import _lexicon

RULE = "R43"
RULES = [RULE]
PHASE = 42
CATEGORY = "text"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"
ENABLED = True

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG322（2026-11-28）47 语逐语终审实测：zh 解读块「出口玩具首次"
          "报检须提供检测报告」，pt/ru/it/nl 四语把出口报检译成进口申报"
          "（importação / импортных / importati / ingevoerd），实物流向完全"
          "反转，机检 0 error——P22/P23 只看块形、R30 管受理/许可、R42 管"
          "豁免/禁止，都不覆盖进出口方向。通用化：母版含「出口玩具首次报检」"
          "锚块对齐译文后，若只见进口词形而毫无出口词形即提示人工复核；"
          "「进出口」并列块双形并存放行。词形走 judge-forms，增语向只改数据。"
          "档位 warning：部分语言进出口同词或上下文可辨，交人工裁定。",
}

ANCHOR = "出口玩具首次报检"


def _norm(text):
    return "".join(c for c in unicodedata.normalize("NFD", text or "")
                   if not unicodedata.combining(c)).casefold()


def _hit(stems, text):
    low = _norm(text)
    return any(_norm(s) in low for s in stems)


def evaluate(mblocks, tblocks, imp, exp):
    """纯函数：返回 [(块号, 明细)]；供自检臂直测。"""
    findings = []
    if len(tblocks) != len(mblocks):
        return findings
    for i, mb in enumerate(mblocks):
        if ANCHOR not in (mb or ""):
            continue
        tb = tblocks[i]
        if _hit(exp, tb):
            continue
        if _hit(imp, tb):
            findings.append((i, "第%d块母版为「出口玩具首次报检」，译文只见进口"
                             "词形、无出口词形（实物流向反转）：%s"
                             % (i + 1, (tb or "").strip()[:90])))
    return findings


def run(view, emit):
    _lexicon.set_judge(view, RULE)
    imp_map = _lexicon.judge_map(view, RULE, "import")
    exp_map = _lexicon.judge_map(view, RULE, "export")
    for art in view.articles:
        if not art.is_reg:
            continue
        ml = art.master_lang
        if not ml:
            continue
        mblocks = art.blocks(ml)
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            imp = imp_map.get(lg, [])
            exp = exp_map.get(lg, [])
            if not imp or not exp:
                continue
            for idx, detail in evaluate(mblocks, art.blocks(lg), imp, exp):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug), detail)


def review(finding, view):
    return finding
