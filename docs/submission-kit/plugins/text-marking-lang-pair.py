# -*- coding: utf-8 -*-
"""P139：官方全文语言标注块「中文」词形不得被本语自称替换（error）

REG355（四语实证）回流：母版「每一包装应以中文或英文标注…」，译语把
「中文」写成译者本语名（he「בעברית 或英语」、bn「বাংলা 或英文」）——
语义错位：箱标语言对是中文/英文，与译者用哪种语言无关。同型缺陷另在
REG189 he、REG196 bn、REG77 he 复现（probe9 全库扫描 4 处，已修复）。

判定口径（probe9 三轮收敛，全库模拟 0 误报）：
  ① 只看法规官方全文块（<!-- original --> marker 之后）且 zh 母版该块
     含触发串「中文或英文」（judge-forms `P139|trigger|*`）；
  ② 译语对应块缺本语「中文」词形（judge-forms `P139|zh|<lang>`，47 语）
     且出现本语自称词形（`P139|local|<lang>`）→ error；
  ③ 中文词形与本语自称都缺＝良性压缩（mango b43 类 11 语先例）不报；
  ④ en 语向无本语自称词形，天然跳过。

词形表全在 lexicons（增补语向/词形不改代码）。
"""
import re

from core.consts import ORIGINAL_MARKER
from plugins import _lexicon as _lx

RULE = "P139"
RULES = [RULE]
PHASE = 41
CATEGORY = "text"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG355（海关总署公告，箱标语言标注）四语人工审核回流：译语把"
          "「以中文或英文标注」写成「以本语或英文标注」（he בעברית / bn "
          "বাংলা），语义错位——箱标语言对是中文/英文，与译者语言无关。"
          "probe9 全库扫描（294 法规条目 × 官方块限定）另抓出 REG189 he、"
          "REG196 bn、REG77 he 同型缺陷共 4 处，已修复。判定只收「官方块"
          "含触发串＋本语中文词形缺席＋本语自称在场」窄形：双词全缺的良性"
          "压缩（mango b43 类 11 语）与 en 语向（无本语自称）均不报，"
          "全库模拟 0 误报。",
}

_ZW_RE = re.compile(r"[\u200C\u200D]")


def run(view, emit):
    trigger = [r["value"] for r in _lx.judge_rows(view, RULE)
               if r["role"] == "trigger" and r["value"]]
    zh_forms, local = {}, {}
    for r in _lx.judge_rows(view, RULE):
        if not r["value"]:
            continue
        if r["role"] == "zh":
            zh_forms.setdefault(r["lang"], []).append(r["value"])
        elif r["role"] == "local":
            local.setdefault(r["lang"], []).append(r["value"])
    if not trigger or not zh_forms:
        return
    for art in view.articles:
        if not art.is_reg:
            continue
        if art.master_lang != "zh":
            continue
        mblocks = art.blocks("zh")
        try:
            mi = mblocks.index(ORIGINAL_MARKER)
        except ValueError:
            continue
        hit_bi = [i for i, b in enumerate(mblocks)
                  if i > mi and any(t in b for t in trigger)]
        if not hit_bi:
            continue
        for lg in sorted(art.parsed):
            if lg == "zh":
                continue
            lb = art.blocks(lg)
            if not lb:
                continue
            for i in hit_bi:
                if i >= len(lb):
                    continue
                low = _ZW_RE.sub("", lb[i]).casefold()
                if any(f.casefold() in low for f in zh_forms.get(lg, ())):
                    continue          # 本语「中文」词形在场 → 合格
                loc = sorted(set(f for f in local.get(lg, ())
                                 if f.casefold() in low))
                if loc:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "第%d块（官方全文）语言标注缺本语「中文」词形，却出现"
                         "本语自称 %s——母版为「中文或英文」，疑似把「中文」误"
                         "写成译者本语名，请改回本语的「中文」词形"
                         % (i + 1, " / ".join(loc)))


