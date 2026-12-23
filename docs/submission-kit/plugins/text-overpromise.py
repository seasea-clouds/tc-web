# -*- coding: utf-8 -*-
"""R06：正文不得出现过度承诺（寄样安排 / 保证 / 时限）

承诺「保证通过」「一定放行」「免费寄样」把结果写死，与 R04 的时限承诺同源
但落点是结果与资源，词表分两套。

词表在 `lexicons` 的 `phrase-block`（用途 `promise`）：`*` 是全库共用的
英文正则，其余按语向登记。增补语向改库即可，不动代码。

REG311 回流：法规条目的 `<!-- original -->` 之后是**逐字保留的官方原文区**，
其中的「24 小时内启动召回」是法定时限，不是我方对读者的服务承诺。旧判据全篇
扫，把 en 译稿的 `within 24 hours` 报成过度承诺（47 语含时限法规必踩）。现只
豁免官方区；解读区（marker 之前）与 insight 全篇照旧判，防线不削弱。
"""
from plugins._lexicon import hits as _hits
from plugins._lexicon import phrase_block
from core.consts import ORIGINAL_MARKER
import re

RULE = "R06"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['body']}

RATIONALE = {
    RULE: "v1.10 起执行：早期文案写过「保证清关通过」「免费寄样」，被读者当作"
                    "合同条款引用，实际审批权在海关，寄样由销售按客户资质决定。"
                    "两套词表都在 lexicons 的 phrase-block（用途 promise）："
                    "`*` 行是多语共用词形（guarantee / 保证通过 / garantieren），"
                    "语向行是单语专属说法（各语「包过」「一定放行」的地方表达），"
                    "两套都查，命中即报、每语一处。"
                    "v2.x（REG311 回流）：法规条目官方原文区（`<!-- original -->` "
                    "之后）逐字保留法定时限，`within 24 hours` 一类命中不再按承诺"
                    "判；解读区与 insight 全篇仍在射程，注入解读区的承诺必报。"
                    "v2.30（REG346 现状二，第 5 批）：法规解读段复述法定时限"
                    "（within N hours / N 小时内）按官方义务转述豁免——"
                    "_STATUTORY_TIME_RE 只匹配「数字＋时间单位」复述形态，"
                    "保证/寄样类承诺词不豁免；insight 全篇照判。",
}


# REG346 现状二（第 5 批，R57②判据侧落地）：法规解读段复述法定时限
# （官方「应当在 24 小时内报告」→ en `within 24 hours`）不是服务承诺。
# promise|* 的 within-24-hours 词形对 regulation 解读段豁免（官方区豁免
# 之外的第二层）；insight 全篇照判（「24 小时内寄样」仍是营销承诺）。
_STATUTORY_TIME_RE = re.compile(
    r"(?i)within\s+\d+\s*(?:working\s+)?(?:hours?|days?|months?|years?)\b"
    r"|\b\d+\s*(?:小时|个小时|个工作日|日|天)(?:之?内)?")


def _statutory_spans(body):
    """法定时限复述串的字符区间列表（regulation 解读段豁免用）。"""
    return [(m.start(), m.end()) for m in _STATUTORY_TIME_RE.finditer(body)]


_PROHIBIT_RE = re.compile(
    r"(?:shall|must|may)\s+not\s+(?:contain|include|state)"
    r"|不得(?:含有|出现|标注|载明)|禁止"
    r"|prohibited|interdit|verboten|prohibido|vietato"
    r"|ne doit pas contenir|nu (?:trebuie|poate|pot)\s+(?:să\s+)?conțin",
    re.I)


def _prohibited_context(body, pos):
    """命中词位于「禁止出现……」的法条清单上下文时，属禁止性示例，不是承诺。"""
    return bool(_PROHIBIT_RE.search(body[max(0, pos - 2000):pos]))


def official_cut(art, body):
    """法规条目官方原文区起点；insight 或无 marker 返回 -1（全篇都查）。

    官方区是逐字保留的法条，其中的时限（「24 小时内启动召回」）是法定义务，
    不是我方对读者的服务承诺，不在本判据射程。
    """
    if getattr(art, "kind", None) != "regulation":
        return -1
    return body.find(ORIGINAL_MARKER)


def first_hit(pats, body, cut, skip_spans=()):
    """按词表顺序返回首个命中词；命中落在豁免区（官方区/禁止上下文/法定
    时限复述区间）则跳过。skip_spans 默认空——旧调用与自检臂不受影响。"""
    for pat, meta in pats:
        for term, pos in _hits(pat, meta["mode"], body):
            if _prohibited_context(body, pos):
                continue
            if cut >= 0 and pos >= cut:
                continue
            if any(s <= pos < e for s, e in skip_spans):
                continue
            return term
    return None


def run(view, emit):
    table = phrase_block(view, "promise")
    for art in view.articles:
        for lg in sorted(art.parsed):
            body = art.body(lg) or ""
            cut = official_cut(art, body)
            # REG346：法规解读段复述法定时限（within N hours / N 小时内）
            # 按官方义务转述处理，整段豁免该形态；insight 不豁免。
            skips = _statutory_spans(body[:cut]) if cut >= 0 else ()
            hit = first_hit(table.get("*", ()), body, cut, skips)
            if not hit:
                hit = first_hit(table.get(lg, ()), body, cut, skips)
            if hit:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "正文出现过度承诺（寄样安排/保证/时限）: %r" % hit)


