# -*- coding: utf-8 -*-
"""F14：excerpt 超长 × 题录不一致互锁提示（F07 × M09）

F07 卡 en excerpt ≤185 字符；M09 要求 submission.json 的 excerpt 与 en
frontmatter 逐字一致。中文摘要等义英译往往超 185，两处必须同步改：先压
en excerpt 到上限内，再把题录 excerpt 逐字同步。本判据只在「超长 + 不一致」
同时出现时给一条带处置顺序的 warning，避免作者只改一处、另一处继续报错。
"""
from core.consts import MAX_EXCERPT

RULE = "F14"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["meta", "parsed"]
SEVERITY = "warning"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ["frontmatter", "metadata"]}

RATIONALE = {
    RULE: "REG365 回流：中文 71 字摘要的等义英译必然超过 185 字符，F07 与 "
          "M09 同时报红；作者若只压 en excerpt 而不同步 submission.json，"
          "M09 继续报错，来回成本高。本判据在两条件并存时给一条按处置顺序"
          "书写的提示：先压 en excerpt（F07），再逐字同步题录（M09）。",
}


def _both_drifted(art):
    """返回 (超长, 题录不一致) 两个布尔。"""
    en_fm = art.en[0] if art.en else {}
    if not en_fm:
        return False, False
    meta = art.meta or {}
    en_ex = str(en_fm.get("excerpt") or "")
    meta_ex = str(meta.get("excerpt") or "")
    long_en = len(en_ex) > MAX_EXCERPT
    mismatch = meta_ex.strip() != en_ex.strip()
    return long_en, mismatch


def run(view, emit):
    for art in view.articles:
        if art.meta_state not in ("ok", "empty"):
            continue
        long_en, mismatch = _both_drifted(art)
        if long_en and mismatch:
            emit(RULE, SEVERITY, art.slug,
                 "excerpt 同时超长且题录不一致：先把 en excerpt 压到 ≤%d 字符"
                 "（F07），再把 submission.json 的 excerpt 逐字同步成 en "
                 "frontmatter（M09）；两处必须一致。" % MAX_EXCERPT)


