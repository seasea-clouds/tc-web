# -*- coding: utf-8 -*-
"""R50：证书样本「备案」块不得混入注册/归档词根

母版块含「备案」且不含「注册」时（两制度并列块不判），对齐译文块：
  · 命中本语「注册词根」→ error；
  · 命中「归档/存档词根」（archiv*/arkiv*/archivering 类）→ warning。

词形走 phrase-block 两个新用途：`filing-registration-root`（注册词根，error）
与 `filing-archive-root`（归档词根，warning）。注册词根以 judge-forms
R29|filing 正形为反面对照，只收两制度在成品译文中已分化的语向；已定稿锚点
（REG355 块39、REG297 备案条款）里以注册词根译备案的语向整语向不收，宁少不多。

豁免：母版同块含「注册」的并列块不判；法规解读段（<!-- original --> 之前）
一般叙述不判；块数与母版不一致跳过对齐。
"""
import re
import unicodedata

from plugins._lexicon import phrase_block

RULE = "R50"
RULES = [RULE]
PHASE = 40
CATEGORY = "language"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG355 块39（证书样本「确认和备案」）实测：备案（filing）与注册"
          "（registration）是两套制度；备案块混入注册词根会把行政程序写错主体。"
          "注册词根以 judge-forms R29|filing 正形为反面对照枚举，归档/存档词根"
          "（archiv*/arkiv*/archivering）按第三类错给 warning。母版同块含「注册」"
          "的并列块、解读段一般叙述不判；REG355/REG297 两个已定稿锚点回扫为 0 "
          "命中，锚点上以注册词根译备案的语向整语向不收词根，避免误伤；未收词根"
          "的语向本判据跳过，不拦截。"
          "2026-12-04 REG322 回流（精度修正）：母版第十条块同时含「实名登记」"
          "与「仅销售预包装食品备案」，hu 第25块 regisztr、id 第25/33/34/45/"
          "49/50/52/86/87 块 terdaftar、ja 第25块 登録 全部是实名登记义的合法"
          "词根，被判红 11 处。块级词根无法区分同块并列的两种制度，故母版块含"
          "「登记」时同样不判（与既有「母版含注册的并列块不判」同一精度取向）。",
}

_FILING = "备案"
_REG = "注册"
_REGISTER = "登记"
_MARK = "<!-- original -->"


def _norm(text):
    return "".join(c for c in unicodedata.normalize("NFD", text or "")
                   if not unicodedata.combining(c)).casefold()


def _rows_hit(rows, text):
    """两遍匹配：原始串先比，NFD 去符号归一后兜底；词形与译侧同时归一。"""
    raw = text or ""
    low = _norm(raw)
    for form, meta in rows or ():
        mode = (meta or {}).get("mode", "regex")
        try:
            if mode == "substring":
                if form in raw or _norm(form) in low:
                    return form
            else:
                if re.search(form, raw, re.IGNORECASE | re.UNICODE):
                    return form
                if re.search(_norm(form), low, re.UNICODE):
                    return form
        except re.error:
            if form in raw or _norm(form) in low:
                return form
    return ""


def evaluate(lg, tblocks, mblocks, reg_rows, arch_rows, official_from=0):
    """纯函数：返回 [(severity, 块号, 明细)]；供自检臂直测。"""
    out = []
    if len(tblocks) != len(mblocks):
        return out
    for i, mblock in enumerate(mblocks):
        if i < official_from:
            continue
        if _FILING not in mblock or _REG in mblock:
            continue
        if _REGISTER in mblock:
            # REG322 回流：母版同块并列「实名登记」时，注册词根是登记义的合法
            # 译形（hu regisztr / id terdaftar / ja 登録），块级无法区分两种
            # 制度，按精度优先跳过。
            continue
        tblock = tblocks[i]
        reg_hit = _rows_hit(reg_rows, tblock)
        if reg_hit:
            out.append(("error", i,
                        "备案块混入注册词根「%s」（%s）" % (reg_hit, lg)))
            continue
        arch_hit = _rows_hit(arch_rows, tblock)
        if arch_hit:
            out.append(("warning", i,
                        "备案块出现归档/存档词根「%s」（%s）" % (arch_hit, lg)))
    return out


def _official_offset(body, mblocks):
    """母版解读段占的块数；marker 缺失时返回 0（全文照判）。"""
    if _MARK not in body:
        return 0
    tail = body.split(_MARK, 1)[1]
    tail_blocks = [b.strip() for b in tail.split("\n\n") if b.strip()]
    return max(0, len(mblocks) - len(tail_blocks))


def run(view, emit):
    reg_map = phrase_block(view, "filing-registration-root")
    arch_map = phrase_block(view, "filing-archive-root")
    for art in view.articles:
        if not art.is_reg:
            continue
        ml = art.master_lang
        if not ml:
            continue
        mblocks = art.blocks(ml)
        off = _official_offset(art.body(ml) or "", mblocks)
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            reg_rows = reg_map.get(lg) or ()
            arch_rows = arch_map.get(lg) or arch_map.get("*") or ()
            tblocks = art.blocks(lg)
            for sev, i, detail in evaluate(
                    lg, tblocks, mblocks, reg_rows, arch_rows, off):
                emit(RULE, sev, "%s/%s" % (lg, art.slug),
                     "第%d块：%s" % (i + 1, detail))


