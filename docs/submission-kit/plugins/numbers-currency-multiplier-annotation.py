# -*- coding: utf-8 -*-
"""P153：译语金额后不得追加「N × 10000」算式括注

REG394《中华人民共和国海关行政处罚实施条例》47 语出稿实证：母版写「100万元」
时，子智能体为「便于核对」在译语金额后追加 `(100 × 10000 yuan)` 一类括注，
一次产生 673 处。P36 靠近形数字间接报红，但括注本身不在射程：人工若只删
一个数字、保留括注，P36 即转绿，官方文本却被注入了算式与冗余数字。

判据口径：
  * 只在母版同块出现「N万 / N万元」金额锚时检查译语同序号块；
  * 译语括号内同时出现 10000（含 `10,000` / `10.000` / `10 000` 形）与
    乘号/倍数词（×、x、*、=、mal、fache、times、fold、volta…）即报 warning；
  * 不放行「N × 1000」「无乘号的 10000」等非目标形态，避免误伤条款号与
    合法金额区间；母版无「万」锚不判。

档位 warning：P36 已对金额近形数字报 error，本规则只补「算式括注」这一
形态，提示出稿方删括注、保留完整金额，不叠加 error。
"""
import re

from core.textutil import blocks as _blocks

RULE = "P153"
RULES = [RULE]
PHASE = 50
CATEGORY = "numbers"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG394 47 语逐语审计实证：母版「100万元」被译成 `1000000 yuan "
          "(100 × 10000 yuan)` 一类算式括注 673 处；P36 只能通过多出的 10000 "
          "近形数字间接报红，人工删错数字即可转绿却留下算式括注。母版同块有"
          "「N万」锚且译语括号同时含 10000 族数字与乘号/倍数词即 warning；"
          "非括注、无乘号、无万锚一律不判，避免伤及条款号与合法金额区间。",
}

_ZH_WAN_RE = re.compile(r"\d[\d,，]*\s*万(?:元)?")
_PAREN_RE = re.compile(r"[（(]([^()（）]*)[)）]")
_TENK_RE = re.compile(r"10[\s,.\u00a0]*000")
_MUL_RE = re.compile(
    r"[×xX*=\u00d7]|\b(?:fache|folds?|volta|mal|respectiv|soit|das|times|fold)\b",
    re.I,
)


def evaluate(master_block, target_block):
    """返回命中的括注原文列表；纯函数供自检臂直测。"""
    if not _ZH_WAN_RE.search(master_block or ""):
        return []
    out = []
    for m in _PAREN_RE.finditer(target_block or ""):
        inner = m.group(1) or ""
        if _TENK_RE.search(inner) and _MUL_RE.search(inner):
            out.append(m.group(0))
    return out


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        ml = art.master_lang
        if not ml:
            continue
        zb = art.blocks(ml) or []
        if not zb:
            continue
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            tb = art.blocks(lg) or []
            for i, blk in enumerate(tb[:len(zb)]):
                for snip in evaluate(zb[i], blk):
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "第%d块出现金额算式括注 %s——母版以「万」计金额，"
                         "译语应直接写完整金额（如 1000000 yuan），不得追加"
                         "「N × 10000」括注；该括注引入近形数字并破坏官方文本"
                         "保真。修法＝删括注、保留括注前完整金额。"
                         % (i + 1, snip))
