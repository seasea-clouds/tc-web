# -*- coding: utf-8 -*-
"""P182：术语被写成该语不存在的词形 / 跨语假友（蜂场阴性形、批次误作聚会、花粉误作肾）

F-13（蜂花粉·蜂胶·蜂蜜三套标准）47 语人工终审回流。三类缺陷在初稿里
全部机检为绿：

  ① 蜂场：es/it/pt/ca 四语写成阴性 *apiaria / *apiária / *apiària。四个
     语向都没有这个阴性形（本语正形 es colmenar / it apiario / pt apiário /
     ca apiari），是照「-a 表阴性」的类推造词，全篇两处，词形表对不上任何
     词典条目，靠逐语直读才发现。
  ② 一批：af 把「一批蜂蜜」写成 Partytjie（= 小聚会 / 派对），正形是
     Lot 或 besending；数字、标准号、术语锚全部对齐，S08 契约无感。
  ③ 花粉：ur 把波斯语借词 گرده（花粉）按字形转写成 گردہ——乌尔都语里
     这是「肾」，全篇 12 处，读起来是「蜂蜜和肾」。
  ④ 蜂花粉：ka 写成 ყვავილის მტვერი（花的花粉）而非 ფუტკრის მტვერი
     （蜂的花粉），把「三者中文名都带蜂字」这条论证的反面写了进去。

为什么现有判据覆盖不了：S08/S09 术语契约只断言「正形必须出现」，对「同时
出现了另一种说法」无感（正形出现一次即满足）；P107 只抓同篇近形异写，
抓不到根本不在本语词汇表里的造词。本条把四族合成一张「语向 × 缺陷形 ×
正形提示」表，命中即报出正形，供译者直接替换。
"""
import re

RULE = "P182"
RULES = [RULE]
PHASE = 60
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "error"

COVERAGE = {"langs": ["es", "it", "pt", "ca", "af", "ur", "ka"],
            "zones": ["body"]}

RATIONALE = {
    RULE: "F-13 47 语人工终审回流（REG-F13/2026-12-15）：四族「本语不存在"
          "的词形 / 跨语假友」全部机检为绿——"
          "①es/it/pt/ca 把蜂场写成阴性 *apiaria/*apiária/*apiària（本语正形 "
          "colmenar / apiario / apiário / apiari），是类推造词；"
          "②af 把「一批」写成 Partytjie（= 小聚会，正形 Lot/besending）；"
          "③ur 把波斯语 گرده（花粉）按字形转写成 گردہ（= 肾），全篇 12 处；"
          "④ka 把蜂花粉写成 ყვავილის მტვერი（花的花粉）。"
          "S08/S09 契约只断言正形必须出现，正形出现一次即满足，对同时出现的"
          "另一种说法无感；P107 只抓同篇近形异写，抓不到不在本语词汇表里的"
          "造词。本草表按语向给出缺陷形与正形提示，蜂场/批次/花粉三族报 error，"
          "蜂花粉（ka 术语选择）报 warning 由人工裁定。"
          "v1.1（2026-12-22 存量稿复核回流）：ur `گرد(ہ|ے|وں)` 全库 5 处命中中，"
          "4 处母版为「肾斑皮蠹」、1 处为「微小小盘旋线虫 Rotylenchulus parvus」"
          "（肾形线虫），均是「肾」的正译，零处「花粉」误译；F-13 蜂花粉稿的 "
          "ur 已用 زرگل。与 R47 同类缺陷族：同形词在另一中文概念下是正解，"
          "只按译语裸词形判红必然误伤。改为**母版同块条件化**：ur 该错形仅在"
          "同序号母版块含「花粉/蜂花粉」时判红；母版块缺失时不放宽，"
          "保留自检臂的追加块正向控制。",
}

# 需按母版同块条件化的语向 → 中文锚词（其余语向维持无条件行为）
_ANCHORS = {"ur": ("花粉", "蜂花粉")}

# (语向集合, 缺陷形正则, 缺陷名, 正形提示, 严重级)
_CASES = [
    (("es", "it", "pt", "ca"),
     r"\bapi[áàa]ri[ae]s?\b|\bapiàri[ae]s?\b",
     "「蜂场」造出本语不存在的阴性形",
     "es colmenar / it apiario / pt apiário / ca apiari", "error"),
    (("af",),
     r"\b[Pp]artytjie\w*",
     "「一批」误作「聚会」",
     "Lot / besending", "error"),
    (("ur",),
     r"\bگرد(?:ہ|ے|وں)\b",
     "「花粉」被写成同形异义词「肾」",
     "زرگل", "error"),
    (("ka",),
     r"ყვავილის\s+მტვერ",
     "「蜂花粉」写成「花的花粉」",
     "ფუტკრის მტვერი", "warning"),
]

_COMPILED = [(set(langs), re.compile(pat), what, hint, sev)
             for langs, pat, what, hint, sev in _CASES]

_LINK_RE = re.compile(r"!?\[[^\]]*\]\([^)]*\)")


def _ctx(block, m, width=26):
    a = max(0, m.start() - width)
    b = min(len(block), m.end() + width)
    return block[a:b].replace("\n", " ").strip()


def run(view, emit):
    for art in view.articles:
        anchors = _ANCHORS
        zhb = None
        if anchors:
            try:
                zhb = art.blocks("zh")
            except Exception:                   # noqa: BLE001 - 无 zh 侧时按原行为
                zhb = []
        for lg in getattr(art, "langs", ()):
            cases = [c for c in _COMPILED if lg in c[0]]
            if not cases:
                continue
            hits = []
            for bi, block in enumerate(art.blocks(lg), 1):
                if "<!-- original -->" in block:
                    continue
                if lg in anchors and zhb is not None and bi - 1 < len(zhb):
                    zh = zhb[bi - 1]
                    if not any(w in zh for w in anchors[lg]):
                        continue
                clean = _LINK_RE.sub(" ", block)
                for _langs, pat, what, hint, sev in cases:
                    for m in pat.finditer(clean):
                        hits.append((bi, what, hint, sev, _ctx(clean, m)))
            if not hits:
                continue
            sev = ("error" if any(h[3] == "error" for h in hits)
                   else "warning")
            parts = ["第%d块 %s「…%s…」→ 应为 %s" % (b, w, x, h)
                     for b, w, h, _s, x in hits[:3]]
            more = "；等共 %d 处" % len(hits) if len(hits) > 3 else ""
            emit(RULE, sev, "%s/%s" % (lg, art.slug),
                 "%s 正文出现本语不存在/错指的术语词形 %d 处 —— %s%s"
                 % (lg, len(hits), "；".join(parts), more))