# -*- coding: utf-8 -*-
"""P183：菌落总数（总菌落数）被写成「总菌数 / 细菌总数 / 微生物总数」

F-13（蜂花粉·蜂胶·蜂蜜三套标准）人工终审回流：八个语向把 GB 14963 /
GB 31636 / GB/T 34781 里的「菌落总数」写成「细菌总数」族的说法——

  bg общ брой бактерии｜da samlet bakterietal｜sv totalt bakterieantal｜
  no totalt bakterietall｜fi bakteerien kokonaismäärä｜
  el συνολικός αριθμός βακτηρίων｜tr toplam bakteri sayısı｜
  af totale bakterietelling

这不是同义替换：「菌落总数（aerobic plate count）」数的是 30±1 ℃ 培养出来
的菌落，不等于细菌总数（显微镜/流式计数，含不可培养菌），也不等于微生物
总数（含霉菌酵母）。三份标准把菌落总数与大肠菌群、霉菌并列为三个独立指标，
写成「细菌总数」会让指标口径与表格列名对不上——正是本篇要讲的「指标口径
不同」。中文本体词是「菌落 / colony / koloni」，译文必须落在这个词族上。

为什么现有判据覆盖不了：S08 术语契约只收「蜂胶 / 蜂花粉 / 备案」这类
实体术语，指标名不在库里；P107 只抓同篇近形异写，而「细菌总数」在八个
语向里各自写法不同、彼此不成近形。本条按语向给出「总量词 + 细菌/微生物
词」的组合正则，命中报 warning：它不是拼写错误，是指标名口径偏移，由人工
按下文语境裁定（对比句「不是细菌总数」属合法用法，误伤代价可控）。
"""
import re

RULE = "P183"
RULES = [RULE]
PHASE = 60
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": ["bg", "da", "sv", "no", "fi", "el", "tr", "af"],
            "zones": ["body"]}

RATIONALE = {
    RULE: "F-13 47 语人工终审回流（2026-12-15）：bg/da/sv/no/fi/el/tr/af 八语"
          "把「菌落总数」写成「细菌总数 / 微生物总数」族（общ брой бактерии、"
          "samlet bakterietal、totalt bakterieantal、totalt bakterietall、"
          "bakteerien kokonaismäärä、συνολικός αριθμός βακτηρίων、"
          "toplam bakteri sayısı、totale bakterietelling）。菌落总数是 30±1 ℃ "
          "平板计数，与细菌总数（含不可培养菌）、微生物总数（含霉菌酵母）"
          "口径不同，且三份标准把菌落总数与大肠菌群、霉菌并列为独立指标——"
          "指标名错位会让正文与指标表列名对不上。S08 契约不收指标名，P107 "
          "只抓近形异写，八语各自写法互不近形，故新立本条：按语向匹配"
          "「总量词 + 细菌/微生物词」组合报 warning，对比句误伤由人工裁定。",
}

# (语向, 缺陷形正则, 正形提示)
_CASES = [
    ("bg", r"\b(?:общ|общият|общото|общия)\s+брой\s+"
           r"(?:бактери\w*|микроорганиз\w*|микроб\w*)",
     "общ брой колонии"),
    ("da", r"\b(?:samlet|samlede|totalt|totale)\s+(?:bakterie|mikrobe)\w*"
           r"|\bbakterietal\b|\bmikrobes?tal\b",
     "samlet kimtal"),
    ("sv", r"\b(?:totalt|totala|sammanlagt|sammanlagda)\s+(?:bakterie|mikrob)\w*"
           r"|\bbakterieantal\b|\bmikrobtal\b",
     "totalt kimtal"),
    ("no", r"\b(?:totalt|totale|samlet|samlede)\s+(?:bakterie|mikrob)\w*"
           r"|\bbakterietall\b|\bmikrobtall\b",
     "totalt kimtall"),
    ("fi", r"\b(?:bakteeri|mikrobi)\w*\s+(?:kokonais|yhteis)määr\w*"
           r"|\bkokonais(?:bakteeri|mikrobi)määr\w*",
     "kokonaispesäkeluku"),
    ("el", r"συνολικ\w*\s+(?:αριθμ\w*\s+)?"
           r"(?:βακτηρί\w*|μικροβί\w*|μικροοργανισμ\w*)"
           r"|\bμικροβιακό\s+φορτίο",
     "συνολικός αριθμός αποικιών"),
    ("tr", r"\b(?:toplam|tüm)\s+(?:bakteri|mikroorganizma|mikrop)\s+sayıs\w*",
     "toplam koloni sayısı"),
    ("af", r"\b(?:totale|totalt)\s+(?:bakterie|mikrobe)\w*"
           r"|\bbakterietelling\b|\bmikrobetelling\b",
     "totale kolonietelling"),
]

_COMPILED = [(lg, re.compile(pat), hint) for lg, pat, hint in _CASES]
_LINK_RE = re.compile(r"!?\[[^\]]*\]\([^)]*\)")


def _ctx(block, m, width=26):
    a = max(0, m.start() - width)
    b = min(len(block), m.end() + width)
    return block[a:b].replace("\n", " ").strip()


def run(view, emit):
    by_lang = {}
    for lg, pat, hint in _COMPILED:
        by_lang.setdefault(lg, []).append((pat, hint))
    for art in view.articles:
        for lg in getattr(art, "langs", ()):
            cases = by_lang.get(lg)
            if not cases:
                continue
            hits = []
            for bi, block in enumerate(art.blocks(lg), 1):
                if "<!-- original -->" in block:
                    continue
                clean = _LINK_RE.sub(" ", block)
                for pat, hint in cases:
                    for m in pat.finditer(clean):
                        hits.append((bi, hint, _ctx(clean, m)))
            if not hits:
                continue
            parts = ["第%d块「…%s…」→ 应为 %s" % (b, x, h)
                     for b, h, x in hits[:3]]
            more = "；等共 %d 处" % len(hits) if len(hits) > 3 else ""
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "%s 把「菌落总数」写成细菌/微生物总数 %d 处 —— %s%s"
                 % (lg, len(hits), "；".join(parts), more))