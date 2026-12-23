# -*- coding: utf-8 -*-
"""P171：正文残留孤立星号（成对标记被半删）

批量修「法规名斜体」时，正则删掉了 `*…*` 的一端却留下另一端，
正文出现 `… Orden …*` 这样的孤立 `*`：加粗对数没变、P26/P23 全绿，
读者看到的是一个多余的符号。

判据：先把合法的 `**…**` 成对加粗整段剥掉，剩余文本里只要还有 `*`
即报。同一篇多语同时出现时按块逐条报，便于一次改净。
"""
import re

RULE = "P171"
RULES = [RULE]
PHASE = 60
CATEGORY = "parity"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "v1.0 立规（F-01 2026-12-13 db-write-1 实测）：本篇 47 语出稿后，"
                    "en/es/fr/de/it/pt 六语的「蜂蜜膏」法规名原为斜体 `*…*`，"
                    "批量去斜体的正则只删了开头星号，行尾留下孤立 `*`"
                    "（es `… Importados* (Orden`）。加粗对数与加粗范围都没变，"
                    "P26/P154 不报，check 仍 PASS，是人工逐语直读时发现的"
                    "字符级残迹。故补一条「剥掉成对加粗后不得再有 `*`」的判据。",
}


def _stray(blk):
    """剥掉成对加粗后剩余的星号个数。"""
    stripped = re.sub(r"\*\*.+?\*\*", "", blk, flags=re.S)
    return stripped.count("*")


def run(view, emit):
    for art in view.articles:
        for lg in sorted(art.parsed):
            for bi, blk in enumerate(art.blocks(lg)):
                n = _stray(blk)
                if not n:
                    continue
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "第%d块 残留孤立星号 %d 个（成对加粗之外的 `*` 应删除）：%s"
                     % (bi + 1, n, blk[:60].replace("\n", " ")))
