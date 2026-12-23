# -*- coding: utf-8 -*-
"""P190：亚美尼亚语日期月份不得写成序数形「N-ին ամսվա」

G-04（匈牙利商标，2026-12-16）逐语终审实测：hy 第 10 块把
「2027 թվականի հունվարի 1-ից」（2027 年 1 月 1 日起）写成
「2027 թվականի 1-ին ամսվա 1-ից」——把「1 月」按中文「1 月」逐字译成
「第 1 个月」（1-ին ամսվա），日期读起来像「第 1 个月的第 1 天」。
P36 只校年份锚（2027 在，PASS），P133 只认点分/斜杠日期，均不覆盖
「数字月份名」这一形状；只有逐语直读才抓到。

判据口径：
  * 仅 hy；
  * 母版同一块含完整日期（YYYY年M月D日）才生效，避免把正文里
    非日期的「第 1 个月」表述误报；
  * 译语同序号块命中 `\\d+-ին\\s+ամսվա` → error，提示写本语月名
    （հունվարի / փետրվարի …）。
"""
import re

RULE = "P190"
RULES = [RULE]
PHASE = 40
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body", "master"]
SEVERITY = "error"

COVERAGE = {"langs": ["hy"], "zones": ["body"]}

RATIONALE = {
    RULE: "G-04（2026-12-16，匈牙利商标入华）hy 终审实测：第 10 块把"
          "「2027 թվականի հունվարի 1-ից」写成「2027 թվականի 1-ին ամսվա 1-ից」，"
          "把「1 月」逐字译成「第 1 个月」。年份锚 2027 仍在，P36 全绿；"
          "P133 只收点分/斜杠日期，数字月份名不在射程。本条按「母版同块含"
          "完整日期 + hy 同序号块出现 N-ին ամսվա」判 error，提示改用本语"
          "月名（հունվարի…）。母版无完整日期的块不判，避免误伤非日期表述。",
}

_PAT = re.compile(r"\d+-ին\s+ամսվա")
_MASTER_DATE = re.compile(r"\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日")


def _blocks(art, lg):
    try:
        return art.blocks(lg)
    except Exception:                                       # noqa: BLE001
        return [b for b in re.split(r"\n\s*\n", art.body(lg) or "") if b.strip()]


def _ctx(block, m, width=28):
    a = max(0, m.start() - width)
    b = min(len(block), m.end() + width)
    return block[a:b].replace("\n", " ").strip()


def run(view, emit):
    for art in view.articles:
        master = getattr(art, "master_lang", None)
        mbody = getattr(art, "master_body", "") or ""
        if master != "zh" or not mbody or not _MASTER_DATE.search(mbody):
            continue
        mblocks = _blocks(art, master)
        targets = [i for i, b in enumerate(mblocks) if _MASTER_DATE.search(b)]
        if not targets or "hy" not in art.langs:
            continue
        tblocks = _blocks(art, "hy")
        hits = []
        for i in targets:
            if i >= len(tblocks):
                continue
            for m in _PAT.finditer(tblocks[i]):
                hits.append((i + 1, _ctx(tblocks[i], m)))
        if hits:
            parts = ["第%d块「…%s…」" % (b, x) for b, x in hits[:3]]
            emit(RULE, SEVERITY, "hy/%s" % art.slug,
                 "hy 日期月份写成序数形 N-ին ամսվա（数字月份）%d 处——%s；"
                 "月份须写本语月名（հունվարի、փետրվարի…），不得按中文「N 月」"
                 "逐字写成「第 N 个月」" % (len(hits), "、".join(parts)))
