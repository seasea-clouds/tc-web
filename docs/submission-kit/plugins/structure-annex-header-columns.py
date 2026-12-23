# -*- coding: utf-8 -*-
"""P141：附表「列头」的五列必须在每个语向的同一块里完整出现

REG323（NHC 2026 年第 7 号公告）三张附表各有一行列头，形如
`附表一 4 种新食品原料…（列：名称／来源或制法／质量规格要求／使用范围／
使用量或限量）`。人工逐语审核发现：译语若把列头整段删掉、或只留三四个
列名（「使用范围／使用量或限量」被并成一段），表体四标签再全也对不上母版
的列义——而既有判据只核表体四标签（`来源或制法——…`）与行锚点，列头本身
没人看。

判据口径（不依赖词表、不依赖篇目）：
  · 母版里含「（列：…）」的块，按分隔符（／、/、|）数出列数 n；
  · 每个语向**同一块号**里必须出现一个括号段，其分隔符数 = n-1；
  · 括号段找不到 → 列头缺失；分隔符数不符 → 列数错位。
列头是读者读表的唯一入口，缺列或多列都使表体数值指向错列，故判 error。
"""
from __future__ import annotations

import re

RULE = "P141"
RULES = [RULE]
PHASE = 55
CATEGORY = "structure"
APPLIES_TO = ["regulation"]
NEEDS = ["body"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG323 人工逐语审核：附表列头是「表体数值属于哪一列」的唯一声明。"
          "既有判据（表体四标签、行锚点、块对齐）都假定列头已正确，一旦某语"
          "把五列压成三列或整段删除，表体四标签照样齐全、机检全绿，读者却读"
          "错列。本条只比「列数」，不比列名译法（译法差异属人工审核范围）。",
}

# 母版列头：括号内以「列：」起头的段
_MASTER_COLS = re.compile(r"[（(][^（）()]{0,20}(?:列|欄|栏)[:：]([^（）()]{2,300})[）)]")
# 任一语向的括号段（取块内最后一个非空括号段作列头候选）
_TGT_PAREN = re.compile(r"[（(]([^（）()]{2,400})[）)]")
_SEPS = re.compile(r"[／/|｜、،]")


def _master_columns(block):
    m = _MASTER_COLS.search(block or "")
    if not m:
        return None
    return len(_SEPS.findall(m.group(1))) + 1


def _target_columns(block):
    """返回块内最后一个括号段的分隔符数（列数）；无括号段返回 None。"""
    hits = list(_TGT_PAREN.finditer(block or ""))
    if not hits:
        return None
    # 取最长的括号段（列头一定是最长的那段）
    seg = max(hits, key=lambda m: len(m.group(1))).group(1)
    return len(_SEPS.findall(seg)) + 1


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        ml = art.master_lang
        mblocks = art.blocks(ml)
        if not mblocks:
            continue
        for bi, mblock in enumerate(mblocks):
            n = _master_columns(mblock)
            if not n or n < 2:
                continue
            for lg in sorted(art.parsed):
                if lg == ml:
                    continue
                blocks = art.blocks(lg)
                tgt = blocks[bi] if bi < len(blocks) else ""
                got = _target_columns(tgt)
                if got is None:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "第%d块缺附表列头（母版该块有 %d 列：%s…）"
                         % (bi + 1, n, (mblock or "").strip()[:40]))
                elif got != n:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "第%d块附表列头列数错位：母版 %d 列，译文 %d 列"
                         % (bi + 1, n, got))


