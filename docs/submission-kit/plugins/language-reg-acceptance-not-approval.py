# -*- coding: utf-8 -*-
"""R30：法规「受理」不得译成「许可 / 批准」

REG290 人工终审实测：de 把「予以受理」译成「als zugelassen」，
「自受理之日起」也用 Zulassung；受理是程序性接收，许可/批准是实体决定，
两者混同会让读者误以为申请已获准。P22/P23 只查块形，R29 只查注册/备案，
这一层语义无人守。

口径：
  * 只取母版含**肯定受理**的块（否定受理不算）；
  * 该块译文若命中 approve 词形而完全没有 accept 词形 → warning；
  * approve 与 accept 同块并存时放行（「受理许可申请」本身含许可词）；
  * 块数与母版不一致时跳过，避免错位误报；
  * 词形表走 judge-forms：R30|accept|lang / R30|approve|lang，未入表语向跳过。

【v2 / REG327 回流】否定识别原仅 endswith("不予")，把「三年内不受理…
申请」「不再受理延证手续」误当肯定受理块，10 语因本语「不审理/
不接受」未入 accept 表而误报。改为前窗口含否定词（不/未/拒绝/停止/
不予/不再）即跳过该处；同块另有肯定「受理」仍照常判（并列句不漏）。
"""
import re
import unicodedata

from plugins import _lexicon

RULE = "R30"
RULES = [RULE]
PHASE = 40
CATEGORY = "language"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG290（2026-11-26）人工终审 de 实测：第10条「予以受理」译成"
          "「als zugelassen」、第12/18/19/21条「自受理之日起」也用 Zulassung，"
          "把程序性受理写成实体许可。P22/P23 只看块形，R29 只管注册/备案，"
          "受理/批准这一层语义是机检盲区。通用化：母版肯定受理块对齐译文后，"
          "若只见 approve 词形而毫无 accept 词形即提示人工复核；否定受理"
          "（不予/不受理/不再受理/未受理/拒绝受理/停止受理）块不判，避免把"
          "拒绝受理误报成批准。REG327 回流：原仅识别「不予受理」，把第21/29条"
          "「不再受理延证手续」「三年内不受理申请」误当肯定块，10 语误报；"
          "扩展否定词窗口后收敛。档位 warning：部分法域 accept/approve"
          "可能同词，交人工裁定。",
}

# 否定词窗口：出现在「受理」前 4 字内即视为否定受理。
_NEG = ("不予", "不再", "不受", "不", "未", "拒绝", "停止", "不予接受")


def _norm(text):
    return "".join(c for c in unicodedata.normalize("NFD", text or "")
                   if not unicodedata.combining(c)).casefold()


def _hit(stems, text):
    low = _norm(text)
    return any(_norm(s) in low for s in stems)


def _has_positive_accept(block):
    """块内至少一处「受理」不是否定受理。"""
    for m in re.finditer("受理", block or ""):
        pre = block[max(0, m.start() - 4):m.start()]
        if any(neg in pre for neg in _NEG):
            continue
        return True
    return False


def evaluate(mblocks, tblocks, accept, approve):
    """纯函数：返回 [(块号, 明细)]；供自检臂直测。"""
    findings = []
    if len(tblocks) != len(mblocks):
        return findings
    for i, mb in enumerate(mblocks):
        if not _has_positive_accept(mb):
            continue
        tb = tblocks[i]
        if _hit(approve, tb) and not _hit(accept, tb):
            findings.append((i, "第%d块「受理」只见许可/批准词形、无受理词形：%s"
                             % (i + 1, (tb or "").strip()[:90])))
    return findings


def run(view, emit):
    acc_map = _lexicon.judge_map(view, RULE, "accept")
    app_map = _lexicon.judge_map(view, RULE, "approve")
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
            acc = acc_map.get(lg, [])
            app = app_map.get(lg, [])
            if not acc or not app:
                continue
            for idx, detail in evaluate(mblocks, art.blocks(lg), acc, app):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug), detail)


