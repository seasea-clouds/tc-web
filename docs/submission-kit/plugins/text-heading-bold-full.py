# -*- coding: utf-8 -*-
"""P187：粗体标题块的加粗范围必须与母版一致

REG401 实证（db-write-2，2026-12-09 提出，2026-12-15 落地）：hy/ja/ko/ne/si/ta/th
七语把「**第一章　総則**」写成「**第I章**　総則」（只加粗章号、章名留在粗体
外），P26 只比加粗**对数**（1 对 = 1 对）、P23 只比块形状，双双放行，机检
0 error；人工逐语直读才发现。全库 24,076 份稿探针存量命中 0（七语均已改稿），
本条为防复发判据。

判据（粗体**范围**与母版同位一致，两类锚）：
* 锚 A（章，整行粗体）：zh 块 `**第X章…**` 整行加粗 → 译语同位块若含 `**`
  则必须同样首尾成对包全整行（防「**第I章**　総則」形）；
* 锚 B（条，粗体只包号）：zh 块以 `**第N条**` 开头且闭合 `**` 后仍有正文
  （粗体只包条号，条文在外）→ 译语同位块若含 `**` 且整行加粗 → error
  （防译语把条标题写成整行粗体，加粗范围与母版不一致）。
译语块完全不含粗体由 P02/P26 粗体对数判据管，本条不重复报。
"""
import re

RULE = "P187"
RULES = [RULE]
PHASE = 61
CATEGORY = "text"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG401 回流（2026-12-15 落地）：七语把章标题写成「**第I章**　総則」"
          "（章号加粗、章名脱出粗体），P26 数粗体对、P23 比块形都看不见「加粗"
          "范围」，全绿漏网。本条以 zh 母版粗体块为锚查同位加粗范围一致性："
          "章锚（整行粗体）要求译语同样整行；条锚（粗体只包号、条文在外）"
          "要求译语不得整行粗体。存量探针 0 命中，纯防复发。译语无粗体归"
          "P02/P26 管。",
}

_ORIG = "<!-- original -->"
_NUM = r"[0-9０-９一二三四五六七八九十百IⅣVⅧX]+"
# 锚 A：整行加粗章标题
_CHAPTER_FULL = re.compile(r"^\*\*第%s[^\n]{0,24}\*\*$" % _NUM)
# 锚 B：粗体只包条号，闭合后仍有正文
_CLAUSE_HEAD = re.compile(r"^\*\*第[0-9０-９一二三四五六七八九十百]+条\*\*\s*\S")


def _eff_blocks(blocks):
    """去 original 引用块后的有效块（保留原索引）。"""
    return [(i, b) for i, b in enumerate(blocks) if _ORIG not in b]


def run(view, emit):
    for art in view.articles:
        if not getattr(art, "is_reg", False):
            continue
        zh_eff = _eff_blocks(list(art.blocks("zh")))
        a_anchors = []
        b_anchors = []
        for pos, (i, b) in enumerate(zh_eff):
            s = b.strip()
            if _CHAPTER_FULL.match(s):
                a_anchors.append((pos, i))
            elif _CLAUSE_HEAD.match(s):
                b_anchors.append((pos, i))
        if not a_anchors and not b_anchors:
            continue
        for lg in art.langs:
            if lg == "zh":
                continue
            lg_eff = _eff_blocks(list(art.blocks(lg)))
            n = min(len(zh_eff), len(lg_eff))
            hits = []
            for pos, i in a_anchors:
                if pos >= n:
                    break
                blk = lg_eff[pos][1].strip()
                if "**" not in blk:
                    continue
                if blk.startswith("**") and blk.endswith("**"):
                    continue
                hits.append((i + 1, "章标题须整行加粗", blk[:44]))
            for pos, i in b_anchors:
                if pos >= n:
                    break
                blk = lg_eff[pos][1].strip()
                if "**" not in blk:
                    continue
                if blk.startswith("**") and blk.endswith("**"):
                    hits.append((i + 1, "条标题粗体只包条号（母版同位粗体闭合后仍有正文）",
                                 blk[:44]))
            if not hits:
                continue
            parts = ["第%d块 %s：%s" % (b, k, x) for b, k, x in hits[:3]]
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "粗体标题块加粗范围须与母版同位一致 —— %s"
                 % "；".join(parts))
