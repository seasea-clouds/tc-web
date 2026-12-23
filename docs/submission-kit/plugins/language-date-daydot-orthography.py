# -*- coding: utf-8 -*-
"""P179：本语正字法日号点缺失 / 同篇混用（de da no cs sk sl hr sr）

REG431-fa 逐语审计实证（食品添加剂使用标准换版公告，48 语）：de/da/no 全篇写
`8 Februar 2024`（缺日号点），sk/sl/hr/sr 同篇内 `8. februara` 与 `8 februara`
并存。机检四轮全绿：P133 只抓点连写 `8.2.2024`，P107 只比同篇近形异写词形，
都不看「日号点有无」。

口径：①八语正字法要求正文日号后带点；②同篇内点形与无点形不得混用；
③落款日期块豁免（行首带点会被 Markdown 当有序列表，由
structure-tail-date-leading-dot 判）。存量不追溯立 warning，命中给正形示例。
"""
import re

from core.textutil import blocks as _blocks

RULE = "P179"
RULES = [RULE]
PHASE = 51
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

DOT_LANGS = ("de", "da", "no", "cs", "sk", "sl", "hr", "sr")
COVERAGE = {"langs": ["de", "da", "no", "cs", "sk", "sl", "hr", "sr"],
            "zones": ["body"]}

_MONTHS = {
    "de": "Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember",
    "da": "januar|februar|marts|april|maj|juni|juli|august|september|oktober|november|december",
    "no": "januar|februar|mars|april|mai|juni|juli|august|september|oktober|november|desember",
    "cs": "ledna|února|března|dubna|května|června|července|srpna|září|října|listopadu|prosince",
    "sk": "januára|februára|marca|apríla|mája|júna|júla|augusta|septembra|októbra|novembra|decembra",
    "sl": "januarja|februarja|marca|aprila|maja|junija|julija|avgusta|septembra|oktobra|novembra|decembra",
    "hr": "siječnja|veljače|ožujka|travnja|svibnja|lipnja|srpnja|kolovoza|rujna|listopada|studenoga|prosinca",
    "sr": "јануара|фебруара|марта|априла|маја|јуна|јула|августа|септембра|октобра|новембра|децембра",
}

RATIONALE = {
    RULE: "REG431-fa（2026-12-13 逐语审计）：公告正文 de `8 Februar 2024`、"
          "da/no `8 februar 2024` 缺日号点；sk/sl/hr/sr 同篇「8. februara」与"
          "「8 februara」并存。机检全绿，因 P133 只抓点连写、P107 只比词形。"
          "八语正字法要求正文日号后带点；落款块豁免（行首点会变 Markdown 列表）。"
          "存量不追溯立 warning。",
}


def _nodot(lg):
    return re.compile(r"(?<![\d.])(\d{1,2})[ \u00a0]+(%s)" % _MONTHS[lg])


def _dot(lg):
    return re.compile(r"(?<![\d.])(\d{1,2})\.[ \u00a0]+(%s)" % _MONTHS[lg])


def run(view, emit):
    for art in view.articles:
        for lg in sorted(art.parsed):
            if lg not in _MONTHS:
                continue
            bl = _blocks(art.body(lg) or "")
            if not bl:
                continue
            dotted = sum(len(_dot(lg).findall(b)) for b in bl[:-1])
            for i, block in enumerate(bl[:-1]):
                for m in _nodot(lg).finditer(block):
                    hint = "同篇另有带点形，两种形混用" if dotted else "本语正字法日号后应带点"
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "第%d块日期「%s」缺日号点——%s，正形如「%s.」"
                         % (i + 1, m.group(0), hint, m.group(1)))