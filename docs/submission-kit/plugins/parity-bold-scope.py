# -*- coding: utf-8 -*-
"""P154：加粗对数相同、但加粗覆盖范围与母版不同（整块加粗被改成局部加粗）

P26 只比「加粗数」；某语把 `**第I章　総則**`（整行加粗）写成
`**第I章**　総則`（只加粗章号）时，两边都是 1 对星号，P26/P23 全绿，
但视觉层级已经变了。本条按块算「加粗字符数 / 可见字符数」的比例：
母版整块加粗（比例 ≥ WHOLE_MIN）而译语不足，即报。

只在**加粗对数相同**时判：对数不同已由 P26 覆盖，重复报会把一条结构错
拆成两条 finding。
"""
import re

from core.textutil import _block_kind

RULE = "P154"
RULES = [RULE]
PHASE = 60
CATEGORY = "parity"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ["body"]}

# 整块加粗的判定阈值：加粗字符 / 可见字符
WHOLE_MIN = 0.9

RATIONALE = {
    RULE: "v1.0 立规（REG401 2026-12-11 db-write-2 实测）：hy/ja/ko/ne/si/ta/th "
                    "七语把章标题写成 `**第I章**　総則`，母版是 `**第I章　総則**`"
                    "（整行加粗）。两边加粗对数都是 1，P26 与 P23 的「加粗数」维度"
                    "一致，机检全绿；读者看到的却是「只有章号重、章名不重」。"
                    "人工通读才发现。本条只补「覆盖范围」这一维，不改 P26 的判定。",
}


def _bold_shape(blk):
    """→ (加粗对数, 加粗字符数/可见字符数)。无可见字符返回 (0, 0.0)。"""
    spans = re.findall(r"\*\*(.+?)\*\*", blk, re.S)
    vis = re.sub(r"^#{1,6}\s*", "", blk).replace("**", "")
    vis = vis.strip()
    if not vis:
        return 0, 0.0
    total = sum(len(s.strip()) for s in spans)
    return len(spans), min(total / float(len(vis)), 1.0)


def run(view, emit):
    for art in view.articles:
        if not art.parity_on:
            continue
        ml = art.master_lang
        base = art.blocks(ml)
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            for bi, blk in enumerate(art.blocks(lg)):
                if bi >= len(base):
                    continue
                if _block_kind(blk) in ("IMG", "TABLE", "CODE"):
                    continue
                bn, br = _bold_shape(base[bi])
                cn, cr = _bold_shape(blk)
                if bn == 0 or bn != cn or br < WHOLE_MIN or cr >= WHOLE_MIN:
                    continue
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "第%d块 整块加粗被改成局部加粗（基准 %.0f%% 加粗，本语言 %.0f%%）：%s"
                     % (bi + 1, br * 100, cr * 100, blk[:40]))
